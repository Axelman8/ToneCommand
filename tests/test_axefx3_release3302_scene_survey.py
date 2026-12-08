"""Independent injected survey traffic, not physical hardware evidence."""
import mido
import pytest

from devices.axefx3 import protocol as p
from devices.axefx3.amp_writer import AmpEdit
from devices.axefx3.release3302_scene_survey import Release3302SceneSurvey
from fm9.device import ReadOnly
from tests.axefx3_3302_identity import RELEASE3302
from tests.test_axefx3_scene_observation import ScenePorts


@pytest.fixture
def device(monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    monkeypatch.setattr('devices.axefx3.scene_observation.time.sleep',lambda _:None)
    ports=ScenePorts(); ports.identity=RELEASE3302
    dev=Release3302SceneSurvey((ports.inp,ports.outp))
    yield dev,ports
    dev.close()


def test_current_full_identity_survey_and_original_scene_preservation(device):
    dev,ports=device
    before=dev.capture().data()
    out=dev.survey(323,external_audio_muted=True,target_confirmed=True)
    assert out['state']==before and dev.capture().data()==before
    assert [row['scene'] for row in out['maps']]==list(range(1,9))
    assert out['original_scene_returned'] and out['parameter_writes']==0
    assert len(ports.recalls)==9 and not ports.writes
    assert not dev.capabilities().verifies_writes and not dev.capabilities().stores_presets


@pytest.mark.parametrize('fault',['ignore','raise','system','amp','modifier','grid','preset','identity'])
def test_unknown_recall_latches_without_retry_or_automatic_restore(device,fault):
    dev,ports=device; ports.scene_fault=fault
    with pytest.raises((ReadOnly,ValueError,OSError)):
        dev.survey(323,external_audio_muted=True,target_confirmed=True)
    assert dev._uncertain and len(ports.recalls)==1 and not ports.writes
    with pytest.raises(ReadOnly): dev.survey(323,external_audio_muted=True,target_confirmed=True)
    assert len(ports.recalls)==1


def test_same_version_label_without_full_identity_is_not_permission(device):
    dev,ports=device; ports.identity=tuple(p.envelope(8,[33,2])[1:-1])
    with pytest.raises(ReadOnly): dev.survey(323,external_audio_muted=True,target_confirmed=True)
    assert not ports.recalls and not ports.writes


def test_no_scalar_surface_is_inherited_from_the_older_survey_base(device):
    dev,ports=device; edit=AmpEdit(323,'gain',3.3)
    with pytest.raises(ReadOnly): dev.review_amp(edit)
    with pytest.raises(ReadOnly): dev.apply_amp(None,external_audio_muted=True)
    with pytest.raises(ReadOnly):
        with dev.outp._once(edit): pytest.fail('A scalar permit was armed')
    with pytest.raises(ReadOnly): dev.outp.send(mido.Message('sysex',data=edit.frame()[1:-1]))
    with pytest.raises(ReadOnly): dev.outp.send(mido.Message('program_change',program=1))
    assert not ports.writes and not ports.recalls
