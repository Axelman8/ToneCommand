"""Exact-build qualification and explicit per-connection compatibility consent."""
import weakref
from . import firmware_identity as identity
from . import protocol

# Enabled only after native, independent editor and normal TC acceptance.
RELEASE3302 = False
# Exact MK2 modifier allocation/source/mode/scope boundary, 11 December 2026.
# No global CC mapping, other chassis, targets, sources or custom curves.
CONTROLLERS3302 = True
_consents = weakref.WeakKeyDictionary()


def readable(firmware):
    return firmware in (identity.RELEASE3301_KEY, identity.RELEASE3302_KEY)


def buildable(firmware, variant):
    return (variant in ('mk1', 'mk2') and firmware == identity.RELEASE3301_KEY
            or RELEASE3302 and variant == 'mk2' and firmware == identity.RELEASE3302_KEY)


def controllers(firmware, variant=None):
    return (firmware == identity.RELEASE3301_KEY
            or CONTROLLERS3302 is True and variant == 'mk2'
            and firmware == identity.RELEASE3302_KEY)


def eligible(dev):
    return (dev.reg.firmware == identity.RELEASE3302_KEY
            and getattr(dev.reg, 'hardware_variant', None) in ('mk1','mk2'))


def consented(dev):
    if not eligible(dev):return False
    try:return _consents.get(dev) == (dev.reg.firmware, dev.reg.hardware_variant)
    except TypeError:return False


def supported(dev):
    return buildable(dev.reg.firmware, getattr(dev.reg, 'hardware_variant', None)) or consented(dev)


def existing_edits(dev):
    """Existing scalar preservation is separate from controller binding writes.

    Keep the accepted 33.01 path. The current exact MK2 33.02 profile requires
    its own connection-scoped consent; it does not promote extended controls,
    new models, modifiers, Store, NAM or other chassis.
    """
    if dev.reg.firmware == identity.RELEASE3301_KEY:
        return True
    return (eligible(dev) and getattr(dev.reg, 'hardware_variant', None) == 'mk2'
            and consented(dev))


def describe(dev):
    from . import official_store
    from . import dynacab_build
    controller=controllers(dev.reg.firmware,getattr(dev.reg,'hardware_variant',None))
    store=official_store.RELEASED and official_store.qualified(dev.reg.firmware,getattr(dev.reg,'hardware_variant',None))
    return dict(available=eligible(dev), acknowledged=consented(dev),
        firmware=dev.reg.firmware, baseline=identity.RELEASE3301_KEY,
        variant=getattr(dev.reg, 'hardware_variant', None),
        scope=('Bounded AMP/CAB route, up to eight scenes and existing measured effect controls. '
               + ('Qualified External1/2 controller choices. ' if controller else 'No new controller bindings. ')
               + ('Same-slot Store requires separate permanent confirmation. ' if store else 'No Store. ')
               + ('Measured Dyna-Cab1/A/IR1 shared by all scenes. No NAM.' if dynacab_build.supported(dev.reg) else 'No NAM or Dyna-Cabs.')),
        warning='Firmware differs from the qualified baseline. Compatibility is not full firmware qualification. Each write must pass independent readback and preservation checks; any mismatch stops execution. External audio mute and normal SEND confirmation remain required.')


def comparison(reg):
    from fm9.firmware_comparison import report
    from .official33_controls import CONTROLS
    from .official33_ops import INSERT
    return report('axefx3',reg.firmware,supported={(INSERT[eid],pid) for eid,pid in CONTROLS})


def confirm(dev, firmware, variant, acknowledged):
    if (acknowledged is not True or not eligible(dev) or firmware != dev.reg.firmware
            or variant != dev.reg.hardware_variant):
        raise ValueError('Explicit confirmation of the current firmware/chassis is required')
    reply = dev._request(protocol.envelope(8, []), identity.parse_response)
    if identity.identify(reply) != firmware:
        raise ValueError('Firmware changed or its complete identity is unknown; nothing enabled')
    _consents[dev] = (firmware, variant)
    return dict(**describe(dev), hardware_written=False)
