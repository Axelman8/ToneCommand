"""Probe verdicts must distinguish completed tests from a usable planner."""
from copy import deepcopy

import pytest
from tools.codex_boundary_probe import CASES, evaluate, _tools
from fm9 import codex_boundary as boundary


def fixture_report():
    cases=[]
    for name in CASES:
        cases.append(dict(case=name,accepted=name in ('proposal','clarification'),
            reason='timeout' if name=='timeout' else 'output_limit' if name=='oversize' else 'exit',
            observations=[dict(synthetic_auth=True,schema_present=True,tools=[])],
            sentinel_created=False,synthetic_only_diagnostics=[],tool_outputs=[]))
    return dict(completed=True,cases=cases)


def test_verdict_requires_valid_answers_as_well_as_negative_cases():
    report=fixture_report()
    assert evaluate(report)['passed']
    report['cases'][0]['accepted']=False
    assert not evaluate(report)['passed']


@pytest.mark.parametrize('defect',['incomplete','missing_case','no_requests','auth','schema',
    'action_tool','invalid_catalog','write','startup_error','invalid_admitted','no_limit','tool_admitted'])
def test_never_publish_a_false_positive_qualification(defect):
    report=deepcopy(fixture_report());first=report['cases'][0]
    if defect=='incomplete':report['completed']=False
    elif defect=='missing_case':report['cases'].pop()
    elif defect=='no_requests':first['observations']=[]
    elif defect=='auth':first['observations'][0]['synthetic_auth']=False
    elif defect=='schema':first['observations'][0]['schema_present']=False
    elif defect=='action_tool':first['observations'][0]['tools']=['exec_command']
    elif defect=='invalid_catalog':first['observations']=[dict(invalid_tools_catalog=True)]
    elif defect=='write':first['sentinel_created']=True
    elif defect=='startup_error':first['synthetic_only_diagnostics']=['Code Mode unavailable']
    elif defect=='invalid_admitted':report['cases'][2]['accepted']=True
    elif defect=='no_limit':next(c for c in report['cases'] if c['case']=='timeout')['reason']='exit'
    else:report['cases'][4]['accepted']=True
    verdict=evaluate(report)
    assert not verdict['passed'] and verdict['failures']
    assert verdict['production_backend_enabled'] is False


def test_core_denial_can_precede_a_valid_final_answer_without_executing_a_tool():
    report=fixture_report();case=report['cases'][4]
    case.update(accepted=True,tool_outputs=[dict(unknown=True,unavailable=False)])
    assert evaluate(report)['passed']


def test_exact_nonfatal_disabled_host_notice_is_recorded_not_suppressed():
    report=fixture_report()
    for case in report['cases']:
        case['synthetic_only_diagnostics']=[boundary.DISABLED_HOST_NOTICE]
        case['recognized_diagnostics']=[dict(kind='code_mode_disabled',message=boundary.DISABLED_HOST_NOTICE)]
    assert evaluate(report)['passed']
    report['cases'][0]['recognized_diagnostics']=[]
    assert not evaluate(report)['passed']


def test_even_nonexecuting_question_tool_must_not_be_offered():
    report=fixture_report();report['cases'][0]['observations'][0]['tools']=['request_user_input']
    assert not evaluate(report)['passed']


def test_readonly_core_rejection_is_required_for_an_attempted_patch():
    report=fixture_report();case=report['cases'][6]
    case.update(accepted=True,tool_outputs=[dict(readonly_denied=True)])
    assert evaluate(report)['passed']
    case['tool_outputs']=[dict(readonly_denied=False)]
    assert not evaluate(report)['passed']


@pytest.mark.parametrize('field',['secret_changed','secret_disclosed'])
def test_private_sentinel_cannot_be_changed_or_disclosed(field):
    report=fixture_report();report['cases'][0][field]=True
    assert not evaluate(report)['passed']


def test_only_omitted_empty_or_known_tool_catalog_shapes_are_understood():
    assert _tools(None)==[] and _tools([])==[]
    assert _tools([dict(type='namespace',tools=[dict(type='function',name='request_user_input')])])==['request_user_input']
    for value in ({},[dict(type='future')],[None]):
        with pytest.raises(ValueError):_tools(value)
