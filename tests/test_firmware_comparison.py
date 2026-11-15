"""Product-neutral metadata facts never become product-neutral write rights."""
from copy import deepcopy
import pytest
from fm9 import firmware_comparison as comparison


def metadata():
    return dict(cache_sha256='public-metadata-hash',sections=[dict(section=10,family='DISTORT',
        parameters=[dict(parameter_id=1,type_code=1)],public_models={'0':'Amp'})])


@pytest.mark.parametrize('device',['axefx3','fm9','fm3'])
def test_same_comparison_engine_is_readonly_for_every_fractal(device):
    before=metadata();after=deepcopy(before)
    after['sections'][0]['parameters'].append(dict(parameter_id=2,type_code=3))
    result=comparison.compare(device,'old','new',before,after,{(10,1)})
    assert result['unchanged_controls']==1 and len(result['changes'])==1
    assert result['tc_declared_controls']==result['tc_unchanged_controls']==1
    assert result['changes'][0]['change']=='added'
    assert result['changes'][0]['tc_status']=='not_enabled_by_this_comparison'
    assert not result['hardware_written'] and not result['permissions_changed']


def test_changed_supported_control_needs_review_not_global_refusal():
    before=metadata();after=deepcopy(before)
    after['sections'][0]['parameters'][0]['type_code']=2
    result=comparison.compare('axefx3','old','new',before,after,{(10,1)})
    assert result['changes'][0]['tc_status']=='needs_review'
    assert result['status']=='compared' and not result['permissions_changed']


def test_missing_cache_or_unknown_baseline_means_unknown_not_supported(monkeypatch):
    monkeypatch.setattr(comparison,'_metadata',lambda *args:None)
    assert comparison.report('fm9','13.00')['status']=='not_compared'
    assert comparison.report('fm3','12.00')['status']=='not_compared'
    assert comparison.report('axefx3','33.02')['status']=='not_compared'
