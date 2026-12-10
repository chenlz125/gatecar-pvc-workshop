"""Build the real Application/install/enable/camera probe, without a GUI window.

The host is read-only. Resource staging and PyInstaller output live under build/.
This verifies a frozen executable, not the user's independently built EXE.
"""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--host',required=True)
    args=parser.parse_args()
    host=Path(args.host).resolve()
    plugin=Path(__file__).resolve().parents[1]
    out=plugin/'build/frozen'
    assets=out/'resources';assets.mkdir(parents=True,exist_ok=True)
    for folder in ['examples','web','gatecar_plugins/web','threewheel/data','threewheel/assets','threewheel/vendor','threewheel/sdk','control_src','sdk']:
        source=host/folder
        if source.exists():shutil.copytree(source,assets/folder,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for pattern in ['*.json','*.c']:
        for source in host.glob(pattern):shutil.copyfile(source,assets/source.name)
    for source in (host/'threewheel').iterdir():
        if source.is_file() and source.suffix in ('.js','.css','.html'):
            shutil.copyfile(source,assets/'threewheel'/source.name)
    command=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onedir','--console',
             '--name','pvc-frozen-probe','--distpath',str(out/'dist'),'--workpath',str(out/'work'),
             '--specpath',str(out),'--paths',str(host),'--paths',str(host/'threewheel'),
             '--add-data',str(assets)+';.', '--exclude-module','threewheel.track',
             '--collect-submodules','gatecar_plugins','--collect-submodules','gatecar_kernel',
             '--collect-submodules','gatecar_updates','--collect-submodules','integrations',
             '--hidden-import','track','--hidden-import','native_core',
             str(plugin/'tests/frozen_import_probe.py')]
    # collect_submodules executes before Analysis applies --paths. Make the
    # read-only host importable to that build-time collector as well.
    environment=dict(os.environ,PYTHONPATH=os.pathsep.join(
        [str(host),str(host/'threewheel'),os.environ.get('PYTHONPATH','')]))
    subprocess.run(command,check=True,env=environment)
    print(out/'dist/pvc-frozen-probe/pvc-frozen-probe.exe')


if __name__=='__main__':main()
