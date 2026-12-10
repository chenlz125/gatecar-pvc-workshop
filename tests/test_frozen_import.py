import os
from pathlib import Path
import subprocess
import sys


def test_plugin_enables_with_frozen_host_module_names():
    probe=Path(__file__).with_name('frozen_import_probe.py')
    result=subprocess.run([sys.executable,str(probe)],capture_output=True,text=True,
                          encoding='utf-8',env=dict(os.environ,PYTHONUTF8='1'),timeout=40)
    assert result.returncode==0,result.stdout+'\n'+result.stderr
    assert 'PASS: installed plugin enabled' in result.stdout
