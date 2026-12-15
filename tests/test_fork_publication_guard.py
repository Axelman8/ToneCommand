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
