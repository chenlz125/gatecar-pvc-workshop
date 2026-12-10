"""Adapt PVC geometry to declared GateCar services; all state is bounded and revocable."""
from collections import OrderedDict
import hashlib
import json
import math
from threading import Event, RLock
import time

import numpy as np
from shapely.geometry import GeometryCollection, LineString
from shapely.ops import unary_union
# Native GateCar engines load this historical top-level name in both source
# and frozen builds; the threewheel.track alias is absent from packaged APPs.
from track import Track

from .geometry import checked_course, checked_primitives, sample_primitive
from .editor_fixtures import checked_fixtures, fixture_geometry, primitive_length
from .ramp_profile import RoundedRamp


def bounded_json(data):
    if len(json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf-8')) > 2*1024*1024:
        raise ValueError('工程不能超过 2 MB')


def geometry(spec, *, closed):
    rows, _ = checked_primitives(spec.get('primitives'), preview=not closed)
    if sum(map(primitive_length, rows)) > 300.000001:
        raise ValueError('中心线总长不能超过 300 m')
    objects = checked_fixtures(spec.get('objects', []), rows, .45)
    parts = [sample_primitive(row) for row in rows]
    # Buffer each disconnected primitive separately: never draw a connector
    # between unjoined draft pieces or reorder a crossing's driving route.
    road = unary_union([LineString(p).buffer(.225, quad_segs=32) for p in parts]) if parts else GeometryCollection()
    polygons = ([road] if road.geom_type == 'Polygon' else list(road.geoms)) if not road.is_empty else []
    rings = [[list(p.exterior.coords), *[list(h.coords) for h in p.interiors]] for p in polygons]
    features, native = [], []
    for item in objects:
        f, _ = fixture_geometry(rows[item['primitive']], item, .45)
        if f['kind'] == 'ramp':
            f['section'] = RoundedRamp(f).section()
        features.append(f)
        n = dict(f, heading_rad=f['heading'], length_m=f['length'], width_m=f['width'])
        if 'height' in f:
            n['height_m'] = f['height']
        if f['kind'] == 'zebra':
            # Host spreads bars along heading; PVC spreads them across the road.
            n.update(heading_rad=f['heading']+math.pi/2, count=f['stripe_count'],
                     strip_width_m=f['stripe_width'], strip_length_m=f['length'], gap_m=f['gap'])
        native.append(n)
    bounds = road.bounds if not road.is_empty else (-2., -2., 2., 2.)
    x0,y0,x1,y1 = bounds
    scene = dict(road_polygons=rings, features=features, source={
        'floor_color':'#374373', 'board_m':[x1-x0+1.1,y1-y0+1.1],
        'board_centre_m':[(x0+x1)/2,(y0+y1)/2]})
    data = dict(title=spec.get('name','PVC 草稿'),units='m',road_width_m=.45,
                route={'points':np.concatenate(parts).tolist() if parts else [], 'closed':closed},
                road={'polygons':[dict(exterior=r[0],holes=r[1:]) for r in rings]},
                features=native, start=spec.get('start',[0.,0.,0.]), background_color='#374373',
                room={'vertices':[[x0-.55,y0-.55],[x1+.55,y0-.55],[x1+.55,y1+.55],[x0-.55,y1+.55]]})
    return scene, data, road


class PreviewSurface:
    """The real host camera also works with a disconnected/empty draft surface."""
    surface = Track.surface
    camera = Track.camera

    def __init__(self, road, features):
        self.road, self.features = road, features


class Backend:
    def __init__(self, store, session, workbench):
        self.store, self.session, self.workbench = store, session, workbench
        self.lock = RLock()
        self.closed = Event()
        self.previews = OrderedDict()

    def close(self):
        # Disposal may hold the kernel lock: never wait on a route calling session.
        # Accepted requests may complete, but new routes are revoked by ctx.cleanup.
        self.closed.set()
        self.previews.clear()

    def check(self):
        if self.closed.is_set():
            raise RuntimeError('PVC 赛道工作室已停用')

    def draft(self, data):
        bounded_json(data)
        with self.lock:
            self.check()
            state = self.store.get('pvc-workshop-draft', {'revision':0,'draft':None,'copies':{}})
            if data.get('op') == 'open':
                return dict(draft=state['draft'], revision=state['revision'], path='GateCar / PVC 草稿')
            if data.get('op') != 'save':
                raise ValueError('不支持的草稿操作')
            draft = data.get('draft')
            if not isinstance(draft, dict) or draft.get('format') != 'gatecar-piece-project' or draft.get('version') != 1 or not isinstance(draft.get('pieces'), list) or len(draft['pieces']) > 200:
                raise ValueError('无效的拼装工程，最多 200 个元件')
            branch = data.get('branch','')
            conflict = branch or data.get('revision') != state['revision']
            if conflict:
                tab = data.get('tab')
                if not isinstance(tab,str) or len(tab)>64:
                    raise ValueError('无效草稿窗口')
                branch = tab
                state['copies'][branch] = draft
                while len(state['copies']) > 24:
                    del state['copies'][next(iter(state['copies']))]
            else:
                state['draft'] = draft
                state['revision'] += 1
            # Bound the entire persistent document, including conflicting copies.
            bounded_json(state)
            self.store.put('pvc-workshop-draft', state)
            return dict(revision=state['revision'], branch=branch,
                        path='GateCar / PVC 草稿'+(' / 副本 '+branch if branch else ''))

    def courses(self, _):
        self.check()
        shelf = self.store.get('pvc-workshop-courses', {})
        return {'courses':[dict(id=k,name=v['name'],source='editor') for k,v in shelf.items()]}

    def course(self, key):
        shelf = self.store.get('pvc-workshop-courses', {})
        if not isinstance(key,str) or key not in shelf:
            raise ValueError('试跑赛道不存在，请重新应用工程')
        return shelf[key]

    def preview(self, data):
        bounded_json(data)
        key = data.get('preview_id')
        if not isinstance(key,str) or len(key)>64:
            raise ValueError('无效预览会话')
        with self.lock:
            self.check()
            now = time.monotonic()
            for old, item in list(self.previews.items()):
                if now-item['time']>300:
                    self.previews.pop(old,None)
            if data.get('close') is True:
                self.previews.pop(key,None)
                return {'closed':True}
            initial = 'map' in data or 'course_id' in data
            if initial:
                if 'course_id' in data:
                    spec = self.course(data['course_id'])
                    scene, native, road = geometry(spec,closed=True)
                else:
                    spec = data['map']
                    if not isinstance(spec,dict):
                        raise ValueError('无效的预览地图')
                    scene, native, road = geometry(spec,closed=False)
                start = spec.get('start',[0.,0.,0.])
                item = dict(scene=scene,surface=PreviewSurface(road,native['features']),
                            home=[start[0],start[1],math.degrees(start[2])],time=now)
                self.previews[key] = item
                while len(self.previews)>16:
                    self.previews.popitem(last=False)
            elif key not in self.previews:
                raise ValueError('预览已过期，请关闭后重新打开')
            item = self.previews[key]
            item['time'] = now
            self.previews.move_to_end(key)
        pose = data.get('pose',item['home'])
        if not isinstance(pose,list) or len(pose)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1050 for v in pose):
            raise ValueError('预览位置或朝向无效')
        settings = data.get('settings',{})
        if not isinstance(settings,dict):
            raise ValueError('无效镜头参数')
        lens = {}
        for k,lo,hi,default in [('camera_h',.03,1.,.2),('camera_pitch_deg',5.,85.,30.),('camera_hfov_deg',20.,120.,70.)]:
            v = settings.get(k,default)
            if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi:
                raise ValueError('镜头参数超出范围：'+k)
            lens[k] = v
        pixels, valid, error = item['surface'].camera(pose[0],pose[1],math.radians(pose[2]),0.,np.random.default_rng(0),
            height_m=lens['camera_h'],pitch_deg=lens['camera_pitch_deg'],hfov_deg=lens['camera_hfov_deg'])
        result = dict(camera=pixels.tolist(),camera_width=80,camera_height=60,valid=bool(valid),error=float(error),
                      terrain_visual_height=0.,terrain_visual_pitch_deg=0.,home=item['home'])
        if initial:
            result['scene'] = item['scene']
        return result

    def apply(self, data):
        bounded_json(data)
        self.check()
        spec = checked_course(self.course(data['course_id']) if 'course_id' in data else data.get('track'))
        _, native, _ = geometry(spec,closed=True)
        Track.from_data(native)  # Validate independently before mutating a running session.
        key = 'pvc_'+hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:16]
        self.workbench.pause()
        if self.session.state != 'paused':
            raise RuntimeError('请先暂停仿真')
        selection = {k:v for k,v in self.session.selection.items() if k not in ('scene','controller')}
        self.session.reconfigure(scene={'id':key,'data':native},selection=selection,
            config=dict(mode='demo',python_source=None,workspace_files=None,controller_import=None))
        # Native demo uses route geometry. The user can then select a real vision
        # controller in GateCar; no USTB code or private binaries are bundled here.
        with self.lock:
            shelf = self.store.get('pvc-workshop-courses', {})
            shelf.pop(key,None)
            shelf[key] = spec
            while len(shelf)>12:
                del shelf[next(iter(shelf))]
            self.store.put('pvc-workshop-courses',shelf)
        return dict(applied=True,id=key,name=spec['name'],mode='demo',terrain='flat')
