"""Run the actual pure GUI formatter without opening a browser."""
import shutil
import subprocess
from pathlib import Path
import pytest


def test_existing_review_value_formatter():
    node=shutil.which('node')
    if not node:pytest.skip('Node is not installed')
    root=Path(__file__).resolve().parents[1]
    result=subprocess.run([node,str(root/'tests/axefx3_existing_values.cjs')],cwd=root,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
    assert 'no browser' in result.stdout


def test_existing_scene_scope_widgets():
    node=shutil.which('node')
    if not node:pytest.skip('Node is not installed')
    root=Path(__file__).resolve().parents[1]
    result=subprocess.run([node,str(root/'tests/axefx3_existing_scope.cjs')],cwd=root,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stdout+result.stderr
    assert 'no browser' in result.stdout
