import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_check_protocol_passes():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/check_protocol.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]
