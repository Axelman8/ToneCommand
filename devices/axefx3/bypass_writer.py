"""Explicit current-scene bypass acceptance component, not app registration.

No scalar, model, channel assignment, topology, controller, Store or NAM write.
Scene recalls for complete eight-map verification require external audio mute.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
import json
import threading
import time

import mido

from fm9.device import ReadOnly
from fm9.protocol import decode14, encode14
from . import protocol
from .release3302_scene_survey import Release3302SceneSurvey, _SurveyOnlyOutput


# Current measured channel-A fixtures, not a catalog of arbitrary effect models.
FIXTURES = {46: ('Compressor 1', 148, None), 66: ('Reverb 1', 284, 0),
            70: ('Delay 1', 356, 0), 78: ('Chorus 1', 128, 3),
            118: ('Drive 1', 176, 8)}


@dataclass(frozen=True)
class BypassEdit:
    preset: int
    scene: int
    effect_id: int
    bypassed: bool

    def __post_init__(self):
        if type(self.preset) is not int or self.preset not in range(1024):
            raise ValueError('Pin the current MK2 wire preset, 0..1023')
        if type(self.scene) is not int or self.scene not in range(1, 9):
            raise ValueError('Pin the current scene, 1..8')
        if type(self.effect_id) is not int or self.effect_id not in FIXTURES:
            raise ValueError('Only the five explicitly measured effect-1 fixtures are supported')
        if type(self.bypassed) is not bool:
            raise ValueError('Bypass state must be an explicit boolean')

    def frame(self):
        return protocol.envelope(10, [*encode14(self.effect_id), int(self.bypassed)])


class BypassReadbackError(RuntimeError):
    """A change may have happened. Inspect, never retry or auto-restore."""


class _BypassOutput(_SurveyOnlyOutput):
    def __init__(self, port, chassis):
        super().__init__(port, chassis)
        self._bypass_permit = None

    @contextmanager
    def _bypass_once(self, edit):
        if (type(edit) is not BypassEdit or self._bypass_permit is not None
                or self._scene_permit is not None or self._permit is not None):
            raise ReadOnly('One exact bypass edit requires an idle output boundary')
        checked = BypassEdit(edit.preset, edit.scene, edit.effect_id, edit.bypassed)
        self._bypass_permit = (threading.get_ident(), tuple(checked.frame()))
        try:
            yield
        finally:
            self._bypass_permit = None

    @contextmanager
    def _scene_once(self, recall):
        if self._bypass_permit is not None:
            raise ReadOnly('A bypass permit cannot overlap a scene permit')
        with super()._scene_once(recall):
            yield

    def send(self, message):
        frame = tuple(message.bytes()) if message.type == 'sysex' else ()
        if self._bypass_permit == (threading.get_ident(), frame):
            self.guard.check(10)
            self._bypass_permit = None  # Consume before transport, even on failure.
            return self._port.send(mido.Message('sysex', data=frame[1:-1]))
        return super().send(message)


@dataclass(frozen=True)
class BypassReview:
    edit: BypassEdit
    baseline: str
    expires: float

    def preview(self):
        state = json.loads(self.baseline)['state']
        block = next(b for b in state['status'] if b['effect_id'] == self.edit.effect_id)
        return dict(preset=self.edit.preset, scene=self.edit.scene,
            block=FIXTURES[self.edit.effect_id][0], channel='A',
            before=block['bypassed'], after=self.edit.bypassed,
            other_scenes_preserved=True, stored=False, executable=False,
            warning='External mute is required for verification scene recalls. No physical limiter or automatic undo.')


def _bypass_only(before, after, edit):
    wanted = deepcopy(before)
    block = next(b for b in wanted['status'] if b['effect_id'] == edit.effect_id)
    block['bypassed'] = edit.bypassed
    return wanted == after


class BypassWriter(Release3302SceneSurvey):
    """Preserve complete observed state and all seven unrelated scene maps."""
    @staticmethod
    def _output(port, chassis):
        return _BypassOutput(port, chassis)

    def _bypass_get(self, effect_id):
        def parse(data):
            if (len(data) == 9 and protocol.valid_reply(data) and data[4] == 10
                    and decode14(*data[5:7]) == effect_id and data[7] in (0, 1)):
                return bool(data[7])
            return None
        return self._request(10, [*encode14(effect_id), 127], parse)

    def _context(self, edit):
        self._identity()
        state = self.capture().data()
        blocks = [b for b in state['status'] if b['effect_id'] == edit.effect_id]
        _, count, model = FIXTURES[edit.effect_id]
        words = state['bulk'].get(str(edit.effect_id))
        if (state['preset'][0] != edit.preset or state['scene'] != edit.scene
                or len(blocks) != 1 or blocks[0]['channel'] != 0
                or blocks[0]['channels_supported'] != 4 or words is None
                or len(words) != count or (model is not None and words[0] != model)):
            raise ReadOnly('Current target, scene and measured existing channel-A fixture required')
        if any(words[8] == edit.effect_id for words in state['modifiers']):
            raise ReadOnly('A modifier targets this effect; bypass ownership is not proven')
        if self._bypass_get(edit.effect_id) is not blocks[0]['bypassed']:
            raise ReadOnly('Strict bypass query and independent status do not agree')
        if self.capture().data() != state:
            raise ReadOnly('Complete state changed during bypass inspection')
        return state

    def _survey_for(self, edit, *, external_audio_muted, target_confirmed):
        before = self._context(edit)
        result = self.survey(edit.preset, external_audio_muted=external_audio_muted,
                             target_confirmed=target_confirmed)
        if result['state'] != before:
            raise ReadOnly('Survey did not return the exact pinned original scene')
        return dict(state=before, maps=result['maps'])

    def review_bypass(self, edit, *, external_audio_muted=False, target_confirmed=False):
        if type(edit) is not BypassEdit:
            raise ValueError('An explicit BypassEdit is required')
        if external_audio_muted is not True or target_confirmed is not True:
            raise ReadOnly('Confirm current target and external mute before verification scene recalls')
        with self._lock:
            self._review = None
            before = self._survey_for(edit, external_audio_muted=True, target_confirmed=True)
            self._review = BypassReview(edit, json.dumps(before, sort_keys=True), time.monotonic()+120)
            return self._review

    def apply_bypass(self, review, *, external_audio_muted=False):
        if external_audio_muted is not True:
            raise ReadOnly('Confirm muted external monitoring, not just device level')
        with self._lock:
            if (type(review) is not BypassReview or review is not self._review
                    or time.monotonic() >= review.expires):
                raise ReadOnly('Review is stale, foreign, consumed or expired')
            self._review = None
            edit = review.edit
            before = self._survey_for(edit, external_audio_muted=True, target_confirmed=True)
            if json.dumps(before, sort_keys=True) != review.baseline:
                raise ReadOnly('Complete state or any scene assignment changed since review')
            if time.monotonic() >= review.expires:
                raise ReadOnly('Review expired during preflight')
            block = next(b for b in before['state']['status'] if b['effect_id'] == edit.effect_id)
            if block['bypassed'] is edit.bypassed:
                return dict(verified=True, sent=False, stored=False, all_scene_maps_preserved=True)
            success = False
            try:
                with self.outp._bypass_once(edit):
                    self._send(edit.frame())
                for _ in range(4):
                    time.sleep(.15)
                    after = self._context(edit)
                    if _bypass_only(before['state'], after, edit):
                        break
                    unchanged = deepcopy(after)
                    next(b for b in unchanged['status'] if b['effect_id'] == edit.effect_id)['bypassed'] = block['bypassed']
                    if unchanged != before['state']:
                        raise BypassReadbackError('An unrequested observed surface changed')
                else:
                    raise BypassReadbackError('Bypass did not settle; no SET retry')
                result = self._survey_for(edit, external_audio_muted=True, target_confirmed=True)
                expected = deepcopy(before)
                next(b for b in expected['state']['status'] if b['effect_id'] == edit.effect_id)['bypassed'] = edit.bypassed
                wanted_map = expected['maps'][edit.scene-1]['status']
                next(b for b in wanted_map if b['effect_id'] == edit.effect_id)['bypassed'] = edit.bypassed
                if result != expected:
                    raise BypassReadbackError('Another scene or observed state changed')
                success = True
                return dict(verified=True, sent=True, stored=False, all_scene_maps_preserved=True)
            finally:
                if not success:
                    self._uncertain = True
