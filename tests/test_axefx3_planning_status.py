"""The dedicated FX3 workspace explains a selected-provider hold up front."""
from pathlib import Path
import os
import shutil
import subprocess
import pytest

def test_shipped_fx3_planner_status():
    binary=shutil.which('node')
    if not binary:
        if os.environ.get('CI'):pytest.fail('Node required for shipped planner status regression')
        pytest.skip('Node not installed')
    result=subprocess.run([binary,str(Path(__file__).with_name('axefx3_planning_status.cjs'))],
        capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
