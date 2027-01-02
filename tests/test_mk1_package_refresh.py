"""Package entrypoints and boundaries, no hardware or real account access."""
from pathlib import Path
import json
from tools import mk1_ai_trial, mk1_tester

ROOT=Path(__file__).resolve().parents[1]

def test_versions_are_explicit_and_matching():
    assert mk1_ai_trial.VERSION==mk1_tester.VERSION=='1.6.11-fx3.5-mk1-test.2'

def test_workspace_uses_package_launchers_not_generic_server():
    value=json.loads((ROOT/'MK1-Package.code-workspace').read_text(encoding='utf-8'))
    commands=[t['command'] for t in value['tasks']['tasks']]
    assert '.\\Start-MK1.cmd' in commands and '.\\Start-MK1-AI-Trial.cmd' in commands
    assert not any('-m server' in c for c in commands)

def test_guide_discloses_firmware_and_pending_features():
    guide=(ROOT/'docs/MK1-PACKAGE-20270102.md').read_text(encoding='utf-8')
    assert 'FW33 Beta2' in guide and 'NOT automatically admitted' in guide
    assert 'Dyna-Cab' in guide and 'No Store is issued' in guide
    assert 'f4077f4' in guide and 'completed Dyna-Cab C' in guide
    assert 'NOT enabled for MK1 writes' in guide


def test_refresh_does_not_replace_mk1_boundary_with_mk2_writer():
    from tools import mk1_ai_trial
    from devices.axefx3 import mk1_trial
    assert mk1_ai_trial.trial is mk1_trial
    assert 'Dyna-Cab' not in mk1_trial.CABS
    assert 'TONECOMMAND_AXEFX3_AI_DYNACAB_3302' not in (ROOT/'tools/mk1_ai_trial.py').read_text(encoding='utf-8')
