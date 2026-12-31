"""The two explicit active contexts do not widen the existing batch callers."""
from devices.axefx3 import settings_map as mapping
from devices.axefx3.batch_profiles import REVERB,MULTIFAMILY


def test_combined_active_rows_keep_other_profiles_and_limits_unchanged():
    assert mapping.FIXTURES['CHORUS'].bypassed is None
    assert mapping.FIXTURES['FUZZ'].bypassed is None
    assert mapping.FIXTURES['COMP'].bypassed is True
    assert mapping.FIXTURES['GEQ'].bypassed is True
    assert len(mapping.PARAMS)==26 and len(mapping.FIXTURES)==8
    assert REVERB.limit==2 and MULTIFAMILY.limit==3
    for key in (('CHORUS',4),('CHORUS',10),('FUZZ',1),('FUZZ',2),('FUZZ',4)):
        assert key not in REVERB.targets and key not in MULTIFAMILY.targets
