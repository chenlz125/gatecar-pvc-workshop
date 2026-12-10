"""Exercise installed plugin startup with the module layout of the frozen APP."""
import importlib.abc
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib.request import Request,urlopen

HOST=Path(sys._MEIPASS) if getattr(sys,'frozen',False) else Path(os.environ['PVC_HOST_ROOT']).resolve()
PLUGIN=Path(os.environ.get('PVC_PLUGIN_ROOT',str(Path(__file__).resolve().parents[1]))).resolve()
sys.path[:0]=[str(HOST),str(HOST/'threewheel')]
from gatecar_plugins.assembly import Application
from gatecar_plugins.scenario_plugins import normalize_import


class FrozenNamespace(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname=='threewheel.track':
            raise ModuleNotFoundError("No module named 'threewheel.track'",name=fullname)


def main():
    config=json.loads((HOST/'examples/browser.json').read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory(prefix='pvc-frozen-import-') as folder:
        for service in ('storage.file','distribution.local','legacy.host','updates.github','storage.replays'):
            name='installed' if service in ('distribution.local','legacy.host') else service
            config.setdefault('parameters',{}).setdefault(service,{})['root']=str(Path(folder)/name)
        with Application(config,HOST/'examples') as app:
            # Native engines bundle/import the top-level track module. The package
            # spelling is deliberately unavailable, as in the user's frozen APP.
            assert 'track' in sys.modules
            if getattr(sys,'frozen',False):
                assert Path(sys.modules['track'].__file__).is_relative_to(HOST)
            sys.modules.pop('threewheel.track',None)
            sys.meta_path.insert(0,FrozenNamespace())
            runtime=app.kernel.root.get('application.workbench').plugins
            runtime.plugins.install(normalize_import(PLUGIN))
            runtime.plugin_host.rescan()
            enabled=runtime.plugin_host.enable('pvc-workshop')
            assert enabled, json.dumps(runtime.plugin_host.list(),ensure_ascii=False)
            endpoint=app.kernel.root.get('transport.http').endpoint
            payload={'preview_id':'frozen-probe','map':{'primitives':[{
                'element':'直道','kind':'line','a':[0,0],'b':[3,0]}]},'pose':[.2,0,0]}
            request=Request(endpoint+'/api/pvc-workshop/preview',json.dumps(payload).encode(),{'Content-Type':'application/json'})
            with urlopen(request,timeout=10) as response:frame=json.load(response)
            assert frame['camera_width']==80 and frame['camera_height']==60
            assert max(v for row in frame['camera'] for v in row)>200
            assert runtime.plugin_host.disable('pvc-workshop')
            print('PASS: installed plugin enabled and camera rendered with threewheel.track unavailable; frozen='+str(getattr(sys,'frozen',False)))


if __name__=='__main__':main()
