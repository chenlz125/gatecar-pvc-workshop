import importlib.util
import json
import os
from pathlib import Path
import subprocess
import zipfile

import numpy as np
import pytest

from gatecar_plugins.assembly import Application
from gatecar_plugins.scenario_plugins import normalize_import
from gatecar_plugins.services import MemoryStore
from pvc_vendor.backend import Backend, geometry
from pvc_vendor.geometry import checked_course
from threewheel.track import Track

HOST = Path(os.environ['PVC_HOST_ROOT']).resolve()
PLUGIN = Path(__file__).resolve().parents[1]


def example(which='oval'):
    code = "const M=require('./ui/pieces.js');const pieces=M.example("+json.dumps(which)+");console.log(JSON.stringify({pieces,track:M.exportTrack(pieces,'验收赛道')}));"
    return json.loads(subprocess.check_output(['node','-e',code],cwd=PLUGIN,encoding='utf-8'))


def config(tmp_path, engine='differential'):
    c = json.loads((HOST/'examples/browser.json').read_text(encoding='utf-8'))
    if engine == 'front_steer':
        c['engine'] = 'engine.steering'
    for service in ('storage.file','distribution.local','legacy.host','updates.github','storage.replays'):
        folder = 'installed' if service in ('distribution.local','legacy.host') else service
        c.setdefault('parameters',{}).setdefault(service,{})['root'] = str(tmp_path/folder)
    return c


def install(app, tmp_path):
    package = tmp_path/'pvc-workshop.zip'
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in PLUGIN.rglob('*'):
            if path.is_file() and not {'.git','__pycache__','.pytest_cache','build','dist'}.intersection(path.relative_to(PLUGIN).parts):
                archive.write(path,path.relative_to(PLUGIN).as_posix())
    runtime = app.kernel.root.get('application.workbench').plugins
    runtime.plugins.install(normalize_import(package))
    runtime.plugin_host.rescan()
    assert runtime.plugin_host.enable('pvc-workshop'), runtime.plugin_host.list()
    return runtime


@pytest.mark.parametrize('which',['oval','club','cross'])
def test_preserves_upstream_geometry_and_start(which):
    spec = checked_course(example(which)['track'])
    scene, data, road = geometry(spec,closed=True)
    track = Track.from_data(data)
    assert track.length > 5 and road.is_valid and scene['road_polygons']
    assert track.start['x_m'] == spec['start'][0]
    assert track.start['yaw_deg'] == pytest.approx(np.degrees(spec['start'][2]))
    assert track.width == .45


def test_draft_conflict_and_disconnected_camera():
    store = MemoryStore()
    backend = Backend(store,None,None)
    doc = dict(format='gatecar-piece-project',version=1,name='草稿',pieces=example()['pieces'])
    saved = backend.draft(dict(op='save',draft=doc,revision=0,tab='one'))
    assert saved['revision'] == 1
    other = {**doc,'name':'副本'}
    conflict = backend.draft(dict(op='save',draft=other,revision=0,tab='two'))
    assert conflict['branch']=='two'
    assert backend.draft(dict(op='open'))['draft']['name']=='草稿'
    assert store.get('pvc-workshop-draft')['copies']['two']['name']=='副本'
    primitives = [dict(element='直道',kind='line',a=[0,0],b=[1,0]),dict(element='直道',kind='line',a=[8,0],b=[9,0])]
    frame = backend.preview(dict(preview_id='a',map={'primitives':primitives},pose=[.3,0,0]))
    assert len(frame['camera'])==60 and len(frame['camera'][0])==80
    surface = backend.previews['a']['surface']
    assert surface.surface(np.array([.3,4.,8.3]),np.array([0.,0.,0.])).tolist()==[238.,26.,238.]
    moved = backend.preview(dict(preview_id='a',pose=[.3,2,0]))
    assert frame['camera'] != moved['camera']
    assert backend.preview(dict(preview_id='a',close=True))['closed']
    assert not backend.previews
    backend.close()
    with pytest.raises(RuntimeError):backend.courses({})


@pytest.mark.parametrize('engine',['differential','front_steer'])
def test_real_v2_install_apply_run_and_disable(tmp_path,engine):
    with Application(config(tmp_path,engine),HOST/'examples') as app:
        runtime = install(app,tmp_path)
        endpoint = app.kernel.root.get('transport.http').endpoint
        import urllib.request
        def post(part,data):
            req=urllib.request.Request(endpoint+'/api/pvc-workshop/'+part,json.dumps(data).encode(),{'Content-Type':'application/json'})
            return json.load(urllib.request.urlopen(req))
        result = post('apply',{'track':example('cross')['track']})
        assert result['applied']
        session = app.kernel.root.get('simulation.session')
        assert session.snapshot()['engine']['config']['mode']=='demo'
        assert session.scene['id']==result['id']
        for _ in range(20):session.step()
        state = session.snapshot()
        assert state['tick']==20 and not state['error']
        with pytest.raises(Exception):post('apply',{'track':{'road_width':.45,'name':'坏地图','primitives':[]}})
        assert session.snapshot()['tick']==20
        assert runtime.plugin_host.disable('pvc-workshop')
        with pytest.raises(Exception):post('apply',{'track':example()['track']})
        assert not session.snapshot()['error']
        assert runtime.plugin_host.enable('pvc-workshop')
        from urllib.error import HTTPError
        with pytest.raises(HTTPError) as stale:
            post('apply',{'course_id':result['id'],'_ui':{'service':'ui.editor.pvc-workshop','generation':-1}})
        assert stale.value.code==409
        assert json.load(stale.value)['code']=='UI_STALE_REGISTRATION'
        assert post('apply',{'course_id':result['id']})['applied']
