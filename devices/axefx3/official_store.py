"""Separate same-slot qualified Store; never an AI action or automatic reload."""
from copy import deepcopy
import secrets
import time

import mido
from fm9.device import get_store_slots
from fm9.protocol import encode14
from fm9.safety import sysex_guard
from . import existing_state,firmware_identity,official33_build,profile,protocol

# Exact MK2 official33.01 native Store/reload of eight distinct scene maps,
# four threshold values and the parallel fixture, plus independent editor
# comparisons and exact original restoration. Other chassis remain separate.
RELEASED=True
# Exact MK2 native Store/reload and independent editor, 11 December2026.
# Normal application acceptance and final integration remain separate gates.
RELEASE3302=True


def qualified(firmware,variant):
    return (variant=='mk2' and (firmware==firmware_identity.RELEASE3301_KEY
        or RELEASE3302 is True and firmware==firmware_identity.RELEASE3302_KEY))


def supported(dev):
    return (RELEASED and official33_build.supported(dev)
        and qualified(dev.reg.firmware,getattr(dev.reg,'hardware_variant',None)))


def frame(slot):
    """Captured same-slot command shape, not permission to store a target."""
    if type(slot) is not int or slot not in range(1024):raise ValueError('Typed MK2 slot0-1023 required')
    return protocol.envelope(1,[0x26,0,0,0,0,0,*encode14(slot),0,0,0,0,0,0,0])


class Reviews:
    def __init__(self,clock=time.monotonic,pause=time.sleep):
        self.clock,self.pause=clock,pause
        self.pending=None
        self.guard=sysex_guard('Qualified same-slot Store',{1})

    def clear(self):self.pending=None

    def _eligible(self,dev,slot):
        if not supported(dev) or official33_build.uncertain(dev):
            raise ValueError('Store requires the independently qualified MK2 connection and current compatibility consent')
        profile.validate_preset(dev.reg,slot)
        if slot not in get_store_slots():raise ValueError('Store target is outside the existing preset allowlist')
        if getattr(dev,'_edit_target',None) is not None:raise ValueError('Another device edit is active')

    def _state(self,dev,slot):
        self._eligible(dev,slot)
        now=existing_state.snapshot(dev)
        if now['preset'][0]!=slot:raise ValueError('Only the currently selected preset may be stored')
        return now

    def _fresh(self,dev,pending):
        now=self._state(dev,pending['preset'])
        if (self.clock()>=pending['expires'] or now!=pending['state']
                or dev.slot_name(pending['preset'])!=pending['stored_before']):
            raise ValueError('Store target, complete state, destination or expiry changed; nothing stored')
        return now

    def prepare(self,dev,expected_preset):
        self.clear()
        with dev._lock:
            before=self._state(dev,expected_preset)
            stored=dev.slot_name(expected_preset)
            if stored is None or stored.number!=expected_preset:raise ValueError('Stored destination unreadable')
            if self._state(dev,expected_preset)!=before:raise ValueError('Full state changed while preparing Store')
            token=secrets.token_urlsafe(32)
            self.pending=dict(token=token,device=dev,preset=expected_preset,state=deepcopy(before),
                stored_before=stored,expires=self.clock()+600)
        return dict(token=token,preset=expected_preset,name=before['preset'][1],replaces=stored.name,
            permanent=True,readonly=True,expires_in=600,firmware=before['firmware'],
            verification_note='SEND STORE checks all eight scene maps under external mute, returns to the selected scene, and stores only this slot. No automatic reload.')

    def send(self,dev,token,external_audio_muted,confirm_permanent_write):
        if external_audio_muted is not True or confirm_permanent_write is not True:
            raise PermissionError('Confirm external audio mute and permanent storage separately')
        pending,self.pending=self.pending,None
        if (not pending or pending['device'] is not dev or type(token) is not str or not token.isascii()
                or not secrets.compare_digest(token,pending['token']) or self.clock()>=pending['expires']):
            raise ValueError('Store review expired, replaced or already consumed')
        started=False;success=False
        try:
            with dev._lock:
                before=self._fresh(dev,pending)
                # A failed preflight after even one recall must latch uncertainty.
                started=True
                maps=existing_state.survey(dev,pending['preset'],external_audio_muted=True,target_confirmed=True)
                if maps['state']!=before:raise ValueError('Scene survey did not preserve the prepared state')
                self._fresh(dev,pending)
                output=frame(pending['preset'])
                self.guard.check(output[5])
                # Recheck expiry and destination after all slow reads, directly
                # before the single physical Store. No SET retry or rollback.
                if self.clock()>=pending['expires']:raise ValueError('Store review expired before output')
                dev.outp.send(mido.Message('sysex',data=output[1:-1]))
                for _ in range(8):
                    self.pause(.15)
                    try:
                        after=self._state(dev,pending['preset'])
                        stored=dev.slot_name(pending['preset'])
                    except (ValueError,RuntimeError,OSError):
                        # Flash work can temporarily delay replies. Retry only
                        # reads, never the permanent Store that was just sent.
                        continue
                    if (after==before and stored is not None and stored.number==pending['preset']
                            and stored.name==before['preset'][1]):break
                else:raise ValueError('Store output is uncertain; no resend, reload or automatic restore')
                after_maps=existing_state.survey(dev,pending['preset'],external_audio_muted=True,target_confirmed=True)
                if after_maps!=maps or self._state(dev,pending['preset'])!=before:
                    raise ValueError('Store changed an unrequested value or scene map')
                result=dict(ok=True,stored=True,preset=pending['preset'],name=stored.name,
                    reloaded=False,audio_verified=False,scene_maps_verified=8)
                success=True
                return result
        finally:
            if started and not success:dev._official33_uncertain=True
