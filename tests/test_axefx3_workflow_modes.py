"""Current-sound metadata must not invoke legacy builder/storage policies."""
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient

import server
from devices.axefx3 import tone_ui,official_store,official33_scope,firmware_policy
from devices.axefx3.readonly_adapter import AxeFxIII,ReadOnlyRegistry
from devices.axefx3.settings_planning import WRITER_TYPES
from tests.test_axefx3_settings_writer import SettingsPorts


@pytest.mark.parametrize('adapter_type',[AxeFxIII,*WRITER_TYPES])
def test_shared_connection_gets_metadata_without_full_workspace_or_store(adapter_type,monkeypatch):
    monkeypatch.setattr('fm9.midi_transport.open_ports',lambda *a,**k:pytest.fail('No real MIDI'))
    def forbidden(*args,**kwargs):pytest.fail('Shared reader must not enter full-builder firmware/storage policy')
    for module,name in ((official_store,'supported'),(official33_scope,'describe'),
        (official33_scope,'comparison'),(firmware_policy,'report')):
        monkeypatch.setattr(module,name,forbidden)
    ports=SettingsPorts()
    dev=adapter_type((ports.inp,ports.outp),chassis='mk2')
    monkeypatch.setattr(server,'device_context',lambda:SimpleNamespace(
        kind='axefx3',adapter=dev,registry=ReadOnlyRegistry()))
    try:
        with TestClient(server.app) as client:
            response=client.get('/api/axefx3/state')
        assert response.status_code==200,response.text
        data=response.json()
        assert data['connected'] is False and data['official_store_supported'] is False
        assert data['compatibility'] is data['firmware_comparison'] is data['firmware_inheritance'] is None
        assert data['workspace']['contract']=='fx3-workspace-20261012'
        assert isinstance(data['current_sound_profile'],str) and not ports.writes
    finally:dev.close()
