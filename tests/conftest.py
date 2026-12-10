import os
from pathlib import Path
import sys

HOST = Path(os.environ['PVC_HOST_ROOT']).resolve()
sys.path[:0] = [str(HOST), str(HOST/'threewheel'), str(Path(__file__).resolve().parents[1])]
