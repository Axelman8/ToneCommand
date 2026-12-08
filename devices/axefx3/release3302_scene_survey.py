"""Exact 33.02 scene-survey qualification, not an inherited version alias.

No app registration, Amp editing, bypass assignment, parameter write or Store.
Scene recalls are mutations; full preservation and explicit mute/target remain
required. Physical MK1 and other identities are not qualified by this profile.
"""
import hashlib

from fm9.device import ReadOnly
from .scene_observation import SceneSurvey, _SceneOutput


IDENTITY_SHA256 = '7f6b964ac95cdab2512926d6f735a32328e133d76475b1aea7e443cd637ee0e5'


class _SurveyOnlyOutput(_SceneOutput):
    def _once(self, edit):
        raise ReadOnly('The scene-only connection cannot arm an Amp scalar')


class Release3302SceneSurvey(SceneSurvey):
    """Reuse settling/preservation, not the earlier profile's write approval."""
    @staticmethod
    def _output(port, chassis):
        return _SurveyOnlyOutput(port, chassis)

    def _identity(self):
        if self._closed or self._uncertain or self.chassis != 'mk2':
            raise ReadOnly('Exact measured MK2 connection required; reconnect after uncertainty')
        if hashlib.sha256(bytes(self._identity_reply())).hexdigest() != IDENTITY_SHA256:
            raise ReadOnly('Exact 33.02 scene identity differs; no inherited write approval')

    def review_amp(self, *args, **kwargs):
        raise ReadOnly('No Amp editing on the scene-survey connection')

    def apply_amp(self, *args, **kwargs):
        raise ReadOnly('No Amp editing on the scene-survey connection')
