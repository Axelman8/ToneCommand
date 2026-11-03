"""One-use scalar delta reviews, with opaque data and all scenes preserved."""
from copy import deepcopy
import secrets
import time
import re
import mido
from fm9.safety import sysex_guard
from . import existing_state as state,existing_controls as controls,existing_plan as plans
from . import official33_build as build,official33_quality
from . import amp_gain_color,amp_preamp,amp_power
from .official33_ops import Operation

# Exact official MK2 scalar/scene preservation and independent Axe-Edit
# changed/restored qualification, 2026-11-01. Opaque blocks remain unwritable.
RELEASED=True


def scalar_expected(before,after,row):
    ctrl=controls.control(row['effect_id'],row['param_id']);ch='ABCD'.index(row['channel'])
    block=next(b for b in before['status'] if b['effect_id']==ctrl.eid)
    if block['channel']!=ch or not controls.model_supported(before,ctrl.eid,ch,param_id=ctrl.pid):
        raise ValueError('Observed target channel/model differs')
    offset=ch*controls.stride(ctrl.eid)+ctrl.pid;actual=after['bulk'][str(ctrl.eid)][offset]
    if abs(actual-ctrl.raw(row['value']))>ctrl.raw_tolerance:raise ValueError('Written scalar differs from complete broadcast')
    wanted=deepcopy(before);wanted['bulk'][str(ctrl.eid)][offset]=actual
    if not build.same(wanted,after):raise ValueError('An unrequested parameter, scene, model, route or modifier changed')


def verify_display(dev,row):
    ctrl=controls.control(row['effect_id'],row['param_id'])
    extension=controls.amp_extension(ctrl.eid,ctrl.pid)
    if extension in (amp_gain_color,amp_preamp,amp_power):
        if not extension.display_matches(ctrl.pid,dev.read_display_text(ctrl.eid,ctrl.pid),row['value']):
            raise ValueError('Written extended Amp value differs from independent display')
        return
    if ctrl.name in ('COMP_AUTO_MAKEUP','COMP_AUTO_ATT_REL'):
        text=dev.read_display_text(ctrl.eid,ctrl.pid)
        if not isinstance(text,str) or text.strip().upper()!='OFF':raise ValueError('Expected independent OFF display')
        return
    text=dev.read_display_text(ctrl.eid,ctrl.pid);match=re.match(r'(-?\d+(?:\.\d+)?)',text or '')
    if not match or abs(float(match[1])-row['value'])>max(ctrl.tolerance,.011):
        raise ValueError('Written scalar differs from independent display')


class Reviews:
    def __init__(self,clock=time.monotonic,pause=time.sleep):
        self.clock,self.pause=clock,pause;self.capture=None;self.pending=None
        self.guard=sysex_guard('Existing official33 scalar edit',{1})
    def clear(self):self.capture=None;self.pending=None
    def owns(self,token):
        return bool(self.pending and type(token) is str and token.isascii() and secrets.compare_digest(token,self.pending['token']))
    def scan(self,dev,**request):
        self.clear()
        if not RELEASED:raise ValueError('Existing-preset editor is not qualified')
        if request.get('external_audio_muted') is not True or request.get('target_confirmed') is not True:
            raise ValueError('Scene survey requires target confirmation and external audio mute')
        success=False
        try:
            capture=state.survey(dev,**request,pause=self.pause)
            self.capture=dict(**capture,device=dev,expires=self.clock()+900,token=secrets.token_urlsafe(32))
            result=dict(token=self.capture['token'],preset=capture['state']['preset'],scene=capture['state']['scene'],
                scenes=capture['maps'],editable_parameters=controls.available(capture['state'],capture['maps']),
                stored=False,parameter_writes=0,scene_survey_verified=True,expires_in=900)
            success=True
            return result
        finally:
            if not success:
                dev._official33_uncertain=True;self.clear()
    def current(self,dev,token):
        cap=self.capture
        if (not RELEASED or not cap or cap['device'] is not dev or type(token) is not str or not token.isascii()
                or not secrets.compare_digest(token,cap['token']) or self.clock()>=cap['expires'] or build.uncertain(dev)):
            raise ValueError('Scan all existing scenes again before proposing an edit')
        if not build.same(state.snapshot(dev),cap['state']):
            self.clear();raise ValueError('Preset changed since the scene survey; scan again')
        return cap
    def prepare(self,dev,token,raw,*,target_scenes=None):
        cap=self.current(dev,token);plan=plans.compile_design(raw,cap,target_scenes)
        cap['expires']=self.clock()+600
        self.pending=dict(token=secrets.token_urlsafe(32),plan=plan,device=dev,
            capture=cap,expires=self.clock()+600,rules=official33_quality.rules()[0])
        return dict(**plan,token=self.pending['token'],stored=False,expires_in=600,
            actions=[dict(kind='existing_param',**row) for row in plan['changes']])
    def send(self,dev,token,external_audio_muted,target_confirmed):
        ticket=self.pending;self.pending=None
        if (not RELEASED or not ticket or ticket['device'] is not dev or type(token) is not str or not token.isascii()
                or not secrets.compare_digest(token,ticket['token']) or self.clock()>=ticket['expires']
                or external_audio_muted is not True or target_confirmed is not True or build.uncertain(dev)):
            raise ValueError('Fresh existing-preset review, target and external mute required')
        cap=self.current(dev,ticket['capture']['token']);plan=ticket['plan'];sent=0;results=[]
        if plans.compile_design(plan['design'],cap,plan['target_scenes'])!=plan or ticket['rules']!=official33_quality.rules()[0]:
            raise ValueError('Controls or musical rules changed; prepare a fresh proposal')
        with dev._lock:
            current=state.snapshot(dev)
            if not build.same(current,cap['state']):raise ValueError('State changed before SEND')
            try:
                for row in plan['changes']:
                    if self.clock()>=ticket['expires']:raise ValueError('Existing review expired before next change')
                    eid=row['effect_id'];ch='ABCD'.index(row['channel'])
                    # Recall an ORIGINAL scene that already uses this channel.
                    # No channel assignment or bypass write is ever required.
                    number=next(m['scene'] for m in cap['maps'] if any(b['effect_id']==eid and b['channel']==ch for b in m['status']))
                    current=state.transition(dev,Operation('scene',value=number),current,pause=self.pause)
                    expected_map=cap['maps'][number-1]['status']
                    if build.stable({**current,'status':expected_map})!=build.stable(current):raise ValueError('Existing scene map changed')
                    before=state.snapshot(dev)
                    if not build.same(current,before):raise ValueError('Concurrent existing preset change')
                    ctrl=controls.control(eid,row['param_id'])
                    if not controls.model_supported(before,eid,ch,param_id=ctrl.pid):
                        raise ValueError('Parameter-specific model/channel qualification changed before SET')
                    frame=ctrl.frame(row['value']);self.guard.check(frame[5])
                    message=mido.Message('sysex',data=frame[1:-1])
                    if self.clock()>=ticket['expires']:raise ValueError('Existing review expired after preflights; no SET')
                    dev.outp.send(message);sent+=1
                    for _ in range(5):
                        self.pause(.15);after=state.snapshot(dev)
                        try:scalar_expected(before,after,row);verify_display(dev,row)
                        except ValueError:continue
                        break
                    else:raise ValueError('Scalar not independently verified; no write retry')
                    current=after;results.append(dict(ok=True,detail=f'{eid}/{row["channel"]}/{ctrl.name} verified'))
                # Every persisted scene is recalled again and checked, not just
                # the scene that happened to be displayed while writing.
                for original in cap['maps']:
                    current=state.transition(dev,Operation('scene',value=original['scene']),current,pause=self.pause)
                    if build.stable({**current,'status':original['status']})!=build.stable(current):raise ValueError('A persisted scene map changed')
                current=state.transition(dev,Operation('scene',value=cap['state']['scene']),current,pause=self.pause)
                plans.expected_final(cap['state'],current,plan)
                plans.expected_final(cap['state'],state.snapshot(dev),plan)
                self.clear()
                return dict(ok=True,stored=False,sent=sent,results=results,skipped=0,scene_maps_verified=8,
                    detail='Requested scalar delta and all eight original scene maps verified. Routing, models, modifiers and unrequested values preserved. No Store or listening test; audition later at low physical volume.')
            except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:
                dev._official33_uncertain=True;self.clear()
                return dict(ok=False,stored=False,sent=sent,results=results,skipped=len(plan['changes'])-len(results),
                    detail=str(exc)+'. Keep external audio muted; inspect/reconnect. No retry, rollback, automatic reload or Store.')
