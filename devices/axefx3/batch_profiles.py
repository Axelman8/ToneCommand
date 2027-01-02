"""Finite caller scopes, not additional transport or generic write rights."""
from dataclasses import dataclass
from types import MappingProxyType
from fm9.device import ReadOnly
from .batch_settings import BatchSettingsWriter
from .settings_map import PARAMS


class MultiFamilySettingsWriter(BatchSettingsWriter):
    """Explicit host tag; all native safety logic is inherited unchanged."""


class GuitarSettingsWriter(BatchSettingsWriter):
    """Separate measured caller; no new transport or scalar write rights."""


class MeasuredEffectsSettingsWriter(BatchSettingsWriter):
    """All existing measured rows; the component itself is capped at three."""
    LIMIT = 3


@dataclass(frozen=True)
class BatchScope:
    name: str
    limit: int
    targets: frozenset
    description: str
    instruction: str


REVERB=BatchScope('reverb',2,frozenset({('REVERB',11),('REVERB',0)}),
    'one or two existing Small Room Reverb settings',
    'One or two set_param actions for existing Reverb1/A Small Room Time and Mix only.')
MULTIFAMILY=BatchScope('amp-delay-reverb',3,frozenset({('DISTORT',11),('DISTORT',13),
    ('DELAY',12),('DELAY',14),('DELAY',0),('REVERB',11),('REVERB',0)}),
    'up to three existing measured Amp, Delay or Reverb settings',
    'One to three set_param actions for existing qualified Amp1/A, Delay1/A or Reverb1/A settings only.')
GUITAR=BatchScope('guitar-settings',3,MULTIFAMILY.targets | frozenset({
    ('FUZZ',1),('FUZZ',2),('FUZZ',4),('CHORUS',4),('CHORUS',10)}),
    'up to three existing measured Amp, Drive, Chorus, Delay or Reverb settings',
    'One to three set_param actions for existing qualified Amp1/A, Drive1/A, '
    'Chorus1/A, Delay1/A or Reverb1/A settings only.')
MEASURED_EFFECTS=BatchScope('measured-effects',3,frozenset(PARAMS),
    'up to three existing settings from the eight measured effect families',
    'One to three set_param actions for existing qualified Amp1/A, Drive1/A, '
    'Chorus1/A, Phaser1/A, Delay1/A, Reverb1/A, Compressor1/A or GraphicEQ1/A. '
    'Use only the supplied measured rows and their exact current context; '
    'this is not all effects or a new preset build.')
SCOPES=MappingProxyType({scope.name:scope for scope in (REVERB,MULTIFAMILY,GUITAR,MEASURED_EFFECTS)})
BATCH_WRITER_TYPES=(BatchSettingsWriter,MultiFamilySettingsWriter,GuitarSettingsWriter,MeasuredEffectsSettingsWriter)


def scope_for(writer):
    if type(writer) is BatchSettingsWriter:return REVERB
    if type(writer) is MultiFamilySettingsWriter:return MULTIFAMILY
    if type(writer) is GuitarSettingsWriter:return GUITAR
    if type(writer) is MeasuredEffectsSettingsWriter:return MEASURED_EFFECTS
    raise ReadOnly('An exact explicitly selected batch writer is required')
