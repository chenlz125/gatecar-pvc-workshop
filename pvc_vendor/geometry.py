"""Extracted verbatim functions from PVC-Simulator editor_course.py; see NOTICE.md."""
import math
import numpy as np
from .editor_fixtures import checked_fixtures, fixture_geometry, primitive_length, primitive_pose
WIDTH=.45
MAX_LENGTH=300.

def _number(n, limit=1050):
    if type(n) not in (int, float) or not math.isfinite(n) or abs(n) > limit:
        raise ValueError('赛道包含无效或超出范围的尺寸')
    return float(n)

def _pair(xy):
    if not isinstance(xy, list) or len(xy) != 2:
        raise ValueError('赛道坐标需要两个米制数值')
    return [_number(v) for v in xy]

def _text(value, limit):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit or any(ord(c) < 32 for c in value):
        raise ValueError('赛道名称或元件名称无效')
    return value.strip()

def checked_primitives(raw, *, preview=False):
    if not isinstance(raw, list) or len(raw)>800 or (not raw and not preview):
        raise ValueError('需要有效的直线或圆弧列表，最多 800 段')
    rows, poses, total = [], [], 0.
    for p in raw:
        if not isinstance(p, dict):
            raise ValueError('无效赛道段')
        row = {'element': _text(p.get('element'), 32), 'kind': p.get('kind')}
        if row['kind'] == 'line':
            a, b = _pair(p.get('a')), _pair(p.get('b'))
            row.update(a=a, b=b)
            length = math.dist(a, b)
            h0 = h1 = math.atan2(b[1]-a[1], b[0]-a[0])
        elif row['kind'] == 'arc':
            c = _pair(p.get('centre'))
            r = _number(p.get('radius'), 8.)
            u, v = [_number(p.get(k), 1e5) for k in ('start_deg', 'end_deg')]
            if r < .5 or not 0 < abs(u-v) <= 360.000001:
                raise ValueError('圆弧半径应为 0.5–8 m，转角不能超过一整圈')
            row.update(centre=c, radius=r, start_deg=u, end_deg=v)
            u, v = math.radians(u), math.radians(v)
            a, b = ([c[0]+r*math.cos(t), c[1]+r*math.sin(t)] for t in (u, v))
            normal = math.copysign(math.pi/2, v-u)
            h0, h1, length = u+normal, v+normal, abs(v-u)*r
        else:
            raise ValueError('只支持直线和圆弧赛道段')
        total += length
        if length < .001 or (not preview and total > MAX_LENGTH+1e-7):
            raise ValueError('赛道段过短或路线总长超过 300 m')
        poses.append((a, b, h0, h1))
        rows.append(row)

    return rows, poses

def zebra_launch(rows, objects, choice=None):
    if choice == {'mode':'road'}:
        return None
    if choice is None:
        first = min(((obj['primitive'], obj['along']) for obj in objects if obj['kind'] == 'zebra'), default=None)
        if first is None:
            return None
        index, along = first
        along -= .40  # Existing maps start on the approach side.
    else:
        if not isinstance(choice, dict) or set(choice) != {'mode','object'} or choice['mode'] != 'zebra':
            raise ValueError('发车方式无效')
        ref = choice['object']
        if type(ref) is not int or not 0 <= ref < len(objects) or objects[ref]['kind'] != 'zebra':
            raise ValueError('选定的发车斑马线不存在')
        index, along = objects[ref]['primitive'], objects[ref]['along']
    while along < 0:
        index = (index - 1) % len(rows)
        along += primitive_length(rows[index])
    x, y, yaw = primitive_pose(rows[index], along)
    return index, along, [x, y, math.remainder(yaw, 2*math.pi)]

def checked_course(data, *, for_storage=False):
    """Independently verify the actual exported lines/arcs, never trust client 'checks'."""
    if not isinstance(data, dict) or data.get('road_width') != WIDTH:
        raise ValueError('拼装赛道的路宽应为 0.45 m')
    name = _text(data.get('name'), 80)
    rows, poses = checked_primitives(data.get('primitives'))
    def heading_error(one, two):
        return abs(math.remainder(one-two, 2*math.pi))

    for previous, following in zip(poses, poses[1:]+poses[:1]):
        if math.dist(previous[1], following[0]) > .000011:
            raise ValueError('元件端点没有闭合，请回编辑器连接后再试跑')
        if heading_error(previous[3], following[2]) > math.radians(.051):
            raise ValueError('元件接头方向不连续，请对齐接口后再试跑')
    start = data.get('start')
    if not isinstance(start, list) or len(start) != 3:
        raise ValueError('缺少发车位置和方向')
    x, y, yaw = _pair(start[:2]) + [_number(start[2], 2*math.pi+1e-5)]
    objects = checked_fixtures(data.get('objects', []), rows, WIDTH)
    choice = data.get('launch')
    launch = zebra_launch(rows, objects, choice)
    at_origin = math.dist((x, y), poses[0][0]) <= .000011 and heading_error(yaw, poses[0][2]) <= math.radians(.051)
    at_zebra = launch is not None and math.dist((x, y), launch[2][:2]) <= .000011 and heading_error(yaw, launch[2][2]) <= math.radians(.051)
    if not (at_zebra or (at_origin and (choice is None or launch is None))):
        raise ValueError('发车点或方向与赛道的起点不一致')
    spec = dict(name=name, road_width=WIDTH, start=[x, y, yaw], primitives=rows)
    if launch:
        if choice is not None or not for_storage:
            spec['start'] = launch[2]
        elif not at_origin:
            # The private shelf hashes route geometry. A derived launch pose is not a new layout.
            spec['start'] = [*poses[0][0], math.remainder(poses[0][2], 2*math.pi)]
    if objects:  # Keep legacy no-fixture track hashes stable.
        spec['objects'] = objects
    if choice is not None:
        spec['launch'] = {'mode':'zebra','object':choice['object']} if launch else {'mode':'road'}
    return spec

def sample_primitive(p):
    if p['kind'] == 'line':
        a, b = p['a'], p['b']
        return np.linspace(a, b, 1+math.ceil(math.dist(a,b)/.016))
    u, v = map(math.radians, (p['start_deg'], p['end_deg']))
    t = np.linspace(u, v, 1+math.ceil(abs(v-u)*p['radius']/.016))
    return p['centre'] + p['radius']*np.column_stack((np.cos(t), np.sin(t)))
