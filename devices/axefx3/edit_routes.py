"""Opt-in one-edit host wiring, separate from the generic FM9 executor.

Default connections stay read-only. Only an explicitly selected measured writer
on the existing III connection can enter the reviewed bridge. No AI, model,
grid, Store, retry, rollback or automatic SEND.
"""
import os

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr

from fm9.device import ReadOnly
from fm9.paths import resource_path
from .amp_writer import AmpWriter, AmpReadbackError
from .beta5_amp_writer import Beta5AmpWriter
from .edit_workflow import EditWorkflow
from .phaser_writer import PhaserEdit, PhaserWriter, PhaserReadbackError
from .drive_writer import DriveEdit, DriveWriter, DriveReadbackError
from .chorus_writer import ChorusEdit, ChorusWriter, ChorusReadbackError
from .delay_writer import DelayEdit, DelayWriter, DelayReadbackError
from .reverb_writer import ReverbEdit, ReverbWriter, ReverbReadbackError
from .compressor_writer import CompressorEdit, CompressorWriter, CompressorReadbackError
from .geq_writer import GEQEdit, GEQWriter, GEQReadbackError


def enabled():
    return configured_writer() is not None


def _selections():
    return [writer for flag, writer in (
        ('TONECOMMAND_AXEFX3_REVIEWED_AMP', AmpWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_AMP_BETA5', Beta5AmpWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_PHASER_3302', PhaserWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_DRIVE_3302', DriveWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_CHORUS_3302', ChorusWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_DELAY_3302', DelayWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_REVERB_3302', ReverbWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_COMPRESSOR_3302', CompressorWriter),
        ('TONECOMMAND_AXEFX3_REVIEWED_GEQ_3302', GEQWriter))
        if os.environ.get(flag) == '1']


def configured_writer():
    selected = _selections()
    return selected[0] if len(selected) == 1 else None


def _phaser_metadata():
    return dict(block='phaser', label='Phaser 1/channel A', controls=[
        dict(param='PHASER_DEPTH', label='Depth', minimum=.1, maximum=9.9, step=.1),
        dict(param='PHASER_MIX', label='Mix (%)', minimum=1., maximum=99., step=.1)])


def _drive_metadata():
    return dict(block='drive', label='Drive 1/channel A', controls=[
        dict(param='FUZZ_DRIVE', label='Drive', minimum=0., maximum=10., step=.1),
        dict(param='FUZZ_TONE', label='Tone', minimum=0., maximum=10., step=.1),
        dict(param='FUZZ_MIX', label='Mix (%)', minimum=0., maximum=100., step=.1)])


def _chorus_metadata():
    return dict(block='chorus', label='Chorus 1/channel A', controls=[
        dict(param='CHORUS_DEPTH', label='Depth (%)', minimum=0., maximum=100., step=.1),
        dict(param='CHORUS_MIX', label='Mix (%)', minimum=0., maximum=50., step=.1)])


def _delay_metadata():
    return dict(block='delay', label='Delay 1/channel A', controls=[
        dict(param='DELAY_TIME', label='Time (ms)', minimum=1., maximum=2000., step=1.),
        dict(param='DELAY_FEED', label='Feedback (%)', minimum=0., maximum=35., step=.1),
        dict(param='DELAY_MIX', label='Mix (%)', minimum=0., maximum=50., step=.1)])


def _reverb_metadata():
    return dict(block='reverb', label='Reverb 1/channel A', controls=[
        dict(param='REVERB_TIME', label='Time (s)', minimum=.1, maximum=10., step=.1),
        dict(param='REVERB_MIX', label='Mix (%)', minimum=0., maximum=50., step=.1)])


def _compressor_metadata():
    return dict(block='compressor', label='Compressor 1/channel A', controls=[
        dict(param='COMP_THRESH', label='Threshold (dB)', minimum=-60., maximum=0., step=.1),
        dict(param='COMP_MIX', label='Mix (%)', minimum=0., maximum=100., step=.1)])


def _geq_metadata():
    labels=('31 Hz','63 Hz','125 Hz','250 Hz','500 Hz','1 kHz','2 kHz','4 kHz','8 kHz','16 kHz')
    return dict(block='geq', label='Graphic EQ 1/channel A', controls=[
        dict(param=f'GEQ_GAIN{i+1}', label=f'{label} gain (dB)', minimum=-12., maximum=12., step=.1)
        for i,label in enumerate(labels)])


def connect(chassis):
    """One constructor, no fallback or second MIDI connection."""
    if len(_selections()) > 1:
        raise ReadOnly('Select only one explicitly measured reviewed-edit experiment')
    if not enabled():
        from .adapter import AxeFxIII
        return AxeFxIII(chassis=chassis)
    if chassis != 'mk2':
        raise ReadOnly('The reviewed experiment requires declared MK2 hardware')
    if os.environ.get('TONECOMMAND_SIM') == '1':
        raise ReadOnly('The opt-in writer cannot open physical MIDI in simulator mode')
    return configured_writer()(chassis=chassis)


class Preparation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    actions: list[dict] = Field(min_length=1, max_length=1)
    expected_preset: StrictInt = Field(ge=0, le=1023)
    expected_scene: StrictInt = Field(ge=1, le=8)
    whole_rig: StrictBool = False


class Transition(Preparation):
    token: StrictStr = Field(min_length=1, max_length=128, pattern=r'^[A-Za-z0-9_-]+$')
    plan_digest: StrictStr = Field(min_length=1, max_length=128, pattern=r'^[A-Za-z0-9_-]+$')


class Confirmation(Transition):
    target_confirmed: StrictBool
    external_audio_muted: StrictBool


def register(app, host):
    def selected():
        ctx = host.device_context()
        dev = ctx.adapter
        return dev if (enabled() and ctx.kind == 'axefx3'
                       and type(dev) is configured_writer()) else None

    flow = EditWorkflow(selected=selected, host_lock=host._lock,
                        gig_locked=lambda: host._gig_mode['on'], fingerprint=host.plan_digest)

    def refused(message, status=409, uncertain=False):
        return JSONResponse(dict(error=str(message), stored=False, undo_available=False,
            uncertain=uncertain, retry_allowed=False), status_code=status)

    def origin_ok(request):
        origin = request.headers.get('origin')
        return origin is None or origin == f'{request.url.scheme}://{request.url.netloc}'

    def call(request, method, **payload):
        if not origin_ok(request):
            return refused('Cross-origin reviewed-edit requests are not allowed', 403)
        if selected() is None:
            flow.discard()
            return refused('This connection has no explicitly enabled reviewed writer')
        try:
            return getattr(flow, method)(**payload)
        except (AmpReadbackError, PhaserReadbackError, DriveReadbackError, ChorusReadbackError, DelayReadbackError, ReverbReadbackError, CompressorReadbackError, GEQReadbackError) as exc:
            return refused('A write may have happened. Keep external audio muted; no retry or Undo. '+str(exc), uncertain=True)
        except ReadOnly as exc:
            return refused(exc)
        except (TypeError, ValueError) as exc:
            return refused(exc, 400)
        except OSError:
            return refused('Device inspection failed. Keep external audio muted and inspect before continuing.', 503)

    @app.get('/axefx3-reviewed-edit.js')
    def script():
        return FileResponse(resource_path('ui', 'axefx3-reviewed-edit.js'), media_type='text/javascript')

    @app.get('/api/axefx3/edit/state')
    def state():
        with host._lock:
            dev = selected()
            if dev is None:
                return dict(configured=False, available=False)
            try:
                dev._identity()  # Exact measured identity, never just a version label.
                preset, scene, blocks = dev.current_preset(), dev.current_scene(), dev.status_dump()
                if not preset or not scene or blocks is None:
                    raise ReadOnly('Current target is unreadable')
                if type(dev) is GEQWriter:
                    geqs = [b for b in blocks if b.effect_id == 50]
                    words = dev.bulk_read(50) if len(geqs) == 1 else None
                    if (len(geqs) != 1 or geqs[0].channel != 0
                            or geqs[0].channels_supported != 4 or not geqs[0].bypassed
                            or words is None or len(words) != 80 or words[15] != 4):
                        raise ReadOnly('Existing bypassed 10 Band Variable Q Graphic EQ 1/channel A required')
                    metadata = _geq_metadata()
                    values = {}
                    for i,item in enumerate(metadata['controls']):
                        edit = GEQEdit(preset[0], f'band{i+1}', item['minimum'])
                        shown = dev._display(edit)
                        if (not 0 <= words[edit.pid] <= 65534 or type(shown) not in (int,float)
                                or not -12 <= shown <= 12
                                or abs(edit.from_word(words[edit.pid])-shown) > edit.tolerance):
                            raise ReadOnly('Independent Graphic EQ display and block disagree')
                        values[item['param']] = shown
                    if (dev.current_preset() != preset or dev.current_scene() != scene
                            or dev.status_dump() != blocks or dev.bulk_read(50) != words):
                        raise ReadOnly('Graphic EQ availability changed during inspection')
                    dev._identity()
                    return dict(configured=True, available=not host._gig_mode['on'],
                        preset=preset[0], scene=scene, values=values, **metadata,
                        gig_locked=host._gig_mode['on'], stored=False, leaves_bypassed=True)
                if type(dev) is CompressorWriter:
                    compressors = [b for b in blocks if b.effect_id == 46]
                    words = dev.bulk_read(46) if len(compressors) == 1 else None
                    if (len(compressors) != 1 or compressors[0].channel != 0
                            or compressors[0].channels_supported != 4 or not compressors[0].bypassed
                            or words is None or len(words) != 148 or words[12] != 0
                            or words[6] != 0 or words[16] != 0):
                        raise ReadOnly('Existing bypassed Modern VCA Compressor 1/channel A with automatic modes OFF required')
                    metadata = _compressor_metadata()
                    values = {}
                    for item, control in zip(metadata['controls'], ('threshold','mix')):
                        edit = CompressorEdit(preset[0], control, item['minimum'])
                        shown = dev._display(edit)
                        low, high = (-60,20) if control=='threshold' else (0,100)
                        if (not 0 <= words[edit.pid] <= 65534 or type(shown) not in (int,float)
                                or not low <= shown <= high
                                or abs(edit.from_word(words[edit.pid])-shown) > edit.tolerance):
                            raise ReadOnly('Independent Compressor display and block disagree')
                        values[item['param']] = shown
                    if (dev.current_preset() != preset or dev.current_scene() != scene
                            or dev.status_dump() != blocks or dev.bulk_read(46) != words):
                        raise ReadOnly('Compressor availability changed during inspection')
                    dev._identity()
                    return dict(configured=True, available=not host._gig_mode['on'],
                        preset=preset[0], scene=scene, values=values, **metadata,
                        gig_locked=host._gig_mode['on'], stored=False, leaves_bypassed=True)
                if type(dev) is ReverbWriter:
                    reverbs = [b for b in blocks if b.effect_id == 66]
                    words = dev.bulk_read(66) if len(reverbs) == 1 else None
                    if (len(reverbs) != 1 or reverbs[0].channel != 0
                            or reverbs[0].channels_supported != 4 or not reverbs[0].bypassed
                            or words is None or len(words) != 284 or words[0] != 0):
                        raise ReadOnly('Existing bypassed Room: Small Room Reverb 1/channel A required')
                    metadata = _reverb_metadata()
                    values = {}
                    for item, control in zip(metadata['controls'], ('time','mix')):
                        edit = ReverbEdit(preset[0], control, item['minimum'])
                        shown = dev._display(edit)
                        low, high = (.1,100) if control=='time' else (0,100)
                        if (not 0 <= words[edit.pid] <= 65534 or type(shown) not in (int,float)
                                or not low <= shown <= high
                                or abs(edit.from_word(words[edit.pid])-shown) > edit.tolerance):
                            raise ReadOnly('Independent Reverb display and block disagree')
                        values[item['param']] = shown
                    if (dev.current_preset() != preset or dev.current_scene() != scene
                            or dev.status_dump() != blocks or dev.bulk_read(66) != words):
                        raise ReadOnly('Reverb availability changed during inspection')
                    dev._identity()
                    return dict(configured=True, available=not host._gig_mode['on'],
                        preset=preset[0], scene=scene, values=values, **metadata,
                        gig_locked=host._gig_mode['on'], stored=False, leaves_bypassed=True)
                if type(dev) is DelayWriter:
                    delays = [b for b in blocks if b.effect_id == 70]
                    words = dev.bulk_read(70) if len(delays) == 1 else None
                    if (len(delays) != 1 or delays[0].channel != 0
                            or delays[0].channels_supported != 4 or not delays[0].bypassed
                            or words is None or len(words) != 356 or words[0:2] != [0,0]):
                        raise ReadOnly('Existing bypassed Digital Mono Delay 1/channel A required')
                    if words[9] != 0 or dev._text(9) != 'NONE':
                        raise ReadOnly('Existing independently verified Tempo NONE required')
                    metadata = _delay_metadata()
                    values = {}
                    for item, control in zip(metadata['controls'], ('time','feedback','mix')):
                        edit = DelayEdit(preset[0], control, item['minimum'])
                        shown = dev._display(edit)
                        low, high = (1,16000) if control=='time' else (-100,100) if control=='feedback' else (0,100)
                        if (not 0 <= words[edit.pid] <= 65534 or type(shown) not in (int,float)
                                or not low <= shown <= high
                                or abs(edit.from_word(words[edit.pid])-shown) > edit.tolerance):
                            raise ReadOnly('Independent Delay display and block disagree')
                        values[item['param']] = shown
                    if (dev.current_preset() != preset or dev.current_scene() != scene
                            or dev.status_dump() != blocks or dev.bulk_read(70) != words):
                        raise ReadOnly('Delay availability changed during inspection')
                    dev._identity()
                    return dict(configured=True, available=not host._gig_mode['on'],
                        preset=preset[0], scene=scene, values=values, **metadata,
                        gig_locked=host._gig_mode['on'], stored=False, leaves_bypassed=True)
                if type(dev) is ChorusWriter:
                    choruses = [b for b in blocks if b.effect_id == 78]
                    words = dev.bulk_read(78) if len(choruses) == 1 else None
                    if (len(choruses) != 1 or choruses[0].channel != 0
                            or choruses[0].channels_supported != 4 or not choruses[0].bypassed
                            or words is None or len(words) != 128 or words[0] != 3):
                        raise ReadOnly('Existing bypassed Analog Stereo Chorus 1/channel A required')
                    metadata = _chorus_metadata()
                    values = {}
                    for item, control in zip(metadata['controls'], ('depth','mix')):
                        edit = ChorusEdit(preset[0], control, item['minimum'])
                        shown = dev._display(edit)
                        if (type(shown) not in (int,float) or not 0 <= shown <= edit.scale
                                or abs(words[edit.pid]/65534*edit.scale-shown) > .051):
                            raise ReadOnly('Independent Chorus display and block disagree')
                        values[item['param']] = shown
                    if (dev.current_preset() != preset or dev.current_scene() != scene
                            or dev.status_dump() != blocks or dev.bulk_read(78) != words):
                        raise ReadOnly('Chorus availability changed during inspection')
                    dev._identity()
                    return dict(configured=True, available=not host._gig_mode['on'],
                        preset=preset[0], scene=scene, values=values, **metadata,
                        gig_locked=host._gig_mode['on'], stored=False, leaves_bypassed=True)
                if type(dev) is DriveWriter:
                    drives = [b for b in blocks if b.effect_id == 118]
                    words = dev.bulk_read(118) if len(drives) == 1 else None
                    if (len(drives) != 1 or drives[0].channel != 0
                            or drives[0].channels_supported != 4 or not drives[0].bypassed
                            or words is None or len(words) != 176 or words[0] != 8):
                        raise ReadOnly('Existing bypassed T808 Mod Drive 1/channel A required')
                    metadata = _drive_metadata()
                    values = {}
                    for item, control in zip(metadata['controls'], ('drive','tone','mix')):
                        edit = DriveEdit(preset[0], control, item['minimum'])
                        shown = dev._display(edit)
                        if (type(shown) not in (int,float) or not 0 <= shown <= edit.scale
                                or abs(words[edit.pid]/65534*edit.scale-shown) > .051):
                            raise ReadOnly('Independent Drive display and block disagree')
                        values[item['param']] = shown
                    if (dev.current_preset() != preset or dev.current_scene() != scene
                            or dev.status_dump() != blocks or dev.bulk_read(118) != words):
                        raise ReadOnly('Drive availability changed during inspection')
                    dev._identity()
                    return dict(configured=True, available=not host._gig_mode['on'],
                        preset=preset[0], scene=scene, values=values, **metadata,
                        gig_locked=host._gig_mode['on'], stored=False, leaves_bypassed=True)
                if type(dev) is PhaserWriter:
                    phasers = [b for b in blocks if b.effect_id == 90]
                    words = dev.bulk_read(90) if len(phasers) == 1 else None
                    if (len(phasers) != 1 or phasers[0].channel != 0
                            or phasers[0].channels_supported != 4 or words is None
                            or len(words) != 144 or words[0] != 0):
                        raise ReadOnly('Existing Digital Mono Phaser 1/channel A required')
                    metadata = _phaser_metadata()
                    controls = metadata['controls']
                    values = {}
                    for item, control in zip(controls, ('depth', 'mix')):
                        edit = PhaserEdit(preset[0], control, item['minimum'])
                        shown = dev._display(edit)
                        if (type(shown) not in (int, float) or not 0 <= shown <= edit.scale
                                or abs(words[edit.pid]/65534*edit.scale-shown) > .051):
                            raise ReadOnly('Independent Phaser display and block disagree')
                        values[item['param']] = shown
                    if (dev.current_preset() != preset or dev.current_scene() != scene
                            or dev.status_dump() != blocks or dev.bulk_read(90) != words):
                        raise ReadOnly('Phaser availability changed during inspection')
                    dev._identity()
                    return dict(configured=True, available=not host._gig_mode['on'],
                        preset=preset[0], scene=scene, values=values, **metadata,
                        gig_locked=host._gig_mode['on'], stored=False)
                amps = [b for b in blocks if b.effect_id == 58]
                if len(amps) != 1 or amps[0].channel != 0 or amps[0].channels_supported != 4:
                    raise ReadOnly('An existing four-channel Amp 1 on channel A is required')
                if type(dev) is Beta5AmpWriter:
                    words = dev._bulk(58)
                    if words is None or words[0] != 0:
                        raise ReadOnly('This Beta5 experiment requires existing 59 Bassguy Bright on Amp 1/A')
                values = {'DISTORT_DRIVE':dev._display(1), 'DISTORT_MID':dev._display(3)}
                if any(type(v) not in (int,float) or not 0 <= v <= 10 for v in values.values()):
                    raise ReadOnly('Independent Gain and Mid displays must be readable')
                return dict(configured=True, available=not host._gig_mode['on'],
                    preset=preset[0], scene=scene, values=values, gig_locked=host._gig_mode['on'], stored=False)
            except (ReadOnly, ValueError, OSError) as exc:
                metadata = (_geq_metadata() if type(dev) is GEQWriter else
                    _compressor_metadata() if type(dev) is CompressorWriter else
                    _reverb_metadata() if type(dev) is ReverbWriter else
                    _delay_metadata() if type(dev) is DelayWriter else
                    _chorus_metadata() if type(dev) is ChorusWriter else
                    _drive_metadata() if type(dev) is DriveWriter else
                    _phaser_metadata() if type(dev) is PhaserWriter else {})
                return dict(configured=True, available=False, reason=str(exc), **metadata)

    @app.post('/api/axefx3/edit/prepare')
    def prepare(body: Preparation, request: Request):
        # This is manual bounded editing, not permission to enter the III AI
        # planner or to bypass a pending plan for another device.
        if host._plan_revisions:
            flow.discard()
            return refused('Finish or discard the pending plan before preparing an experimental edit')
        result = call(request, 'prepare', **body.model_dump())
        if isinstance(result, JSONResponse):
            return result
        result['afx3_edit'] = True
        block = {'phaser':'Phaser', 'drive':'Drive', 'fuzz':'Drive', 'chorus':'Chorus', 'delay':'Delay', 'reverb':'Reverb', 'compressor':'Compressor', 'geq':'Graphic EQ'}.get(
            (result['actions'][0]['block'] or '').lower(), 'Amp')
        result['summary'] = f'One reviewed {block} 1/A edit. Other scenes sharing A may change. No Store or automatic Undo.'
        result['device'] = dict(preset=dict(number=result['expected_preset'], name=''),
                                scene=dict(number=result['expected_scene']))
        result['values'] = {result['actions'][0]['param']:result['change']['before']}
        return result

    @app.post('/api/axefx3/edit/review')
    def review(body: Transition, request: Request):
        return call(request, 'review', **body.model_dump())

    @app.post('/api/axefx3/edit/confirm')
    def confirm(body: Confirmation, request: Request):
        return call(request, 'confirm', **body.model_dump())

    @app.post('/api/axefx3/edit/send')
    def send(body: Confirmation, request: Request):
        return call(request, 'send', **body.model_dump())

    @app.post('/api/axefx3/edit/discard')
    def discard(request: Request):
        if not origin_ok(request):
            return refused('Cross-origin reviewed-edit requests are not allowed', 403)
        return flow.discard()  # Invalidation only, even after disconnect.

    return flow
