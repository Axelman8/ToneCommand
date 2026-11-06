"""Target-bound scan confirmations in the maintained FX3 GUI."""
from pathlib import Path
import os,shutil,subprocess
import pytest

def test_shipped_target_bound_survey_consent():
    binary=shutil.which('node')
    if not binary:
        if os.environ.get('CI'):pytest.fail('Node required for shipped consent regression')
        pytest.skip('Node not installed')
    script=Path(__file__).with_name('axefx3_existing_consent.cjs')
    result=subprocess.run([binary,str(script)],capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
