"""V2 composition root. No host patches, private server or process-global path changes."""
import importlib.util
import mimetypes
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent


def setup(ctx):
    # GateCar loads entry.py as a uniquely named module, rather than a package.
    # Give bundled relative imports their own namespace and revoke it on disposal.
    namespace = __name__ + '_vendor'
    spec = importlib.util.spec_from_file_location(namespace, ROOT/'pvc_vendor/__init__.py',
                                                submodule_search_locations=[str(ROOT/'pvc_vendor')])
    module = importlib.util.module_from_spec(spec)
    sys.modules[namespace] = module
    def unload():
        for name in tuple(sys.modules):
            if name == namespace or name.startswith(namespace+'.'):
                sys.modules.pop(name, None)
    ctx.cleanup(unload)
    spec.loader.exec_module(module)
    backend = module.Backend(ctx.require('storage.documents'), ctx.require('simulation.session'),
                             ctx.require('application.workbench'))
    ctx.cleanup(backend.close)
    http = ctx.require('transport.http')
    for method, part, handler in [('POST','draft',backend.draft), ('POST','preview',backend.preview),
                                   ('POST','apply',backend.apply), ('GET','courses',backend.courses)]:
        ctx.cleanup(http.routes.register(method, '/api/pvc-workshop/'+part, handler))
    assets = {}
    for path in [ROOT/'editor.js', *sorted((ROOT/'ui').rglob('*'))]:
        if not path.is_file():
            continue
        mime = {'.js':'text/javascript; charset=utf-8', '.html':'text/html; charset=utf-8',
                '.css':'text/css; charset=utf-8', '.glb':'model/gltf-binary'}.get(path.suffix)
        assets[path.relative_to(ROOT).as_posix()] = {
            'body':path.read_bytes(), 'mime':mime or mimetypes.guess_type(path.name)[0] or 'application/octet-stream'}
    ctx.provide('ui.editor.pvc-workshop', {
        'schema':'gatecar.ui.v1', 'kind':'editor', 'title':'PVC 赛道工作室',
        'slot':'panels', 'entry':'editor.js', 'order':22, 'assets':assets})
