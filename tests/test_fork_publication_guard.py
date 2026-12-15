"""A fork update must not publish the upstream maintainer's website."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OWNER_GUARD = "    if: github.repository == 'monzta1/ToneCommand'\n"


def test_website_publisher_is_gated_before_any_deployment_step():
    source = (ROOT / '.github/workflows/site.yml').read_text(encoding='utf-8')
    publisher = source.split('  publish:\n', 1)[1]
    assert publisher.startswith(OWNER_GUARD)
    assert source.count(OWNER_GUARD) == 1


def test_fork_still_runs_the_complete_ci_workflow():
    source = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
    assert OWNER_GUARD.strip() not in source
    assert 'pull_request:' in source and 'branches: [main]' in source
    assert '  tests:\n' in source


def test_mac_runner_is_explicit_without_dropping_either_mac_test_group():
    source = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
    assert '    name: cli (macos-26)\n    runs-on: macos-26\n' in source
    assert 'os: [ubuntu-latest, windows-latest, macos-26]' in source
    assert 'pytest tests/test_cli_stdin.py tests/test_planner_grok.py tests/test_describe.py tests/test_rig_image.py -q' in source
    assert 'pytest tests/test_midi_transport.py tests/test_transport_pass.py tests/test_cli_stdin.py -q' in source


def test_shared_gate_still_requires_both_mac_groups_to_pass():
    source = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
    assert 'needs: [suite, account, cli, py311, py314]' in source
    assert 'test "${{ needs.cli.result }}" = "success"' in source
    assert 'test "${{ needs.py314.result }}" = "success"' in source
    assert 'continue-on-error' not in source
