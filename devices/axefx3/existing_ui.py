"""Existing-preset scene survey and selected-AI scalar proposal endpoints."""
import json
from fastapi import HTTPException
from pydantic import BaseModel,ConfigDict,Field,StrictInt,StrictBool
from fm9 import ai_settings,planner
from . import existing_state,existing_plan,existing_review,official33_quality
from . import design_dialogue,official33_build as build
from . import reference_audio


class Scan(BaseModel):
    model_config=ConfigDict(extra='forbid')
    expected_preset:StrictInt=Field(ge=0,le=1023)
    external_audio_muted:StrictBool=False
    target_confirmed:StrictBool=False


class Propose(BaseModel):
    model_config=ConfigDict(extra='forbid')
    expected_preset:StrictInt=Field(ge=0,le=1023)
    scan_token:str=Field(min_length=16,max_length=100)
    prompt:str=Field(min_length=3,max_length=12000)
    dialogue_token:str|None=Field(default=None,min_length=16,max_length=100)
    answers:list[design_dialogue.Answer]=Field(default_factory=list,max_length=3)
    target_scenes:list[StrictInt]=Field(default_factory=lambda:list(range(1,9)),min_length=1,max_length=8)


def register(app,host,selected,editable,clear,planning_lock,reviews):
    conversations=design_dialogue.Sessions()

    @app.post('/api/axefx3/existing/scan')
    def scan(body:Scan):
        if not planning_lock.acquire(blocking=False):raise HTTPException(409,'A planning request is active')
        try:
            with host._lock:
                editable();clear();dev=selected()
                return reviews.scan(dev,**body.model_dump())
        except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:raise HTTPException(409,str(exc)) from exc
        finally:planning_lock.release()

    @app.post('/api/axefx3/existing/plan')
    def propose(body:Propose):
        if not planning_lock.acquire(blocking=False):raise HTTPException(409,'A planning request is active')
        acquired=False
        try:
            with host._lock:
                editable();dev=selected();cap=reviews.current(dev,body.scan_token)
                if cap['state']['preset'][0]!=body.expected_preset:raise ValueError('Existing target changed')
                targets=existing_plan.selected_scenes(body.target_scenes)
                if reference_audio.links(body.prompt):
                    raise ValueError('Existing-preset editing currently uses text feedback, not an unanalysed audio link. Describe the desired change; no listening claim.')
                facts,rules=official33_quality.rules()
                turn=conversations.begin(body.dialogue_token,body.answers,
                    dict(prompt=body.prompt,preset=body.expected_preset,scan=body.scan_token,stamp=cap['stamp'],target_scenes=targets),
                    dev,'amp','existing-edit',cap['stamp'])
                reviews.pending=None
                rows=existing_plan.editable_parameters(cap,targets)
                reference=dict(editable_parameters=rows,existing_scenes=cap['maps'],
                    preset=cap['state']['preset'],current_scene=cap['state']['scene'],
                    block_inventory=[dict(effect_id=b['effect_id'],channel='ABCD'[b['channel']],bypassed=b['bypassed'],
                        family=(dev.reg.family_of_effect_id(b['effect_id']) or ('UNKNOWN',0))[0],
                        instance=(dev.reg.family_of_effect_id(b['effect_id']) or ('UNKNOWN',0))[1])
                        for b in cap['state']['status'] if b['effect_id'] not in (200,201)],
                    shared_musical_rules=facts,models_routing_modifiers_preserved=True,
                    protected_levels=['Input','Output','Amp Level'],routing=cap['state']['grid'],
                    no_block_insertion=True,scene_count=len(targets),target_scenes=targets,
                    scene_maps_verified=8,unselected_channel_settings_preserved=True,
                    shared_outside_selection='Excluded, including bypassed ownership. Ask before including additional scenes.')
            acquired=host._settings_lock.acquire(blocking=False)
            if not acquired:raise HTTPException(423,'AI settings are in use')
            ai_settings.apply_to_env()
            if not planner._env('PLANNER_BACKEND').strip() or len(planner.candidates())!=1:
                raise ValueError('Choose one explicit AI backend; no automatic or paid fallback')
            failures=[]
            def validate(raw):
                proposal,question=design_dialogue.unwrap(raw)
                if question:return dict(ai_question=question)
                try:existing_plan.compile_design(proposal,cap,targets)
                except ValueError as exc:failures.append(str(exc));raise
                return dict(design=proposal)
            shape=design_dialogue.schema(existing_plan.Design.model_json_schema())
            prompt=body.prompt+design_dialogue.context(turn)
            arguments=dict(system=rules+'\n'+existing_plan.SYSTEM+'\n'+design_dialogue.SYSTEM,
                schema=shape,shape=json.dumps(shape),validate=validate)
            try:result=planner.plan(prompt,'Edit existing preset without replacing it',json.dumps(reference),**arguments)
            except (ValueError,RuntimeError):
                if not failures:raise
                result=planner.plan(design_dialogue.repair_prompt(prompt,failures[-1]),'Same existing preset',json.dumps(reference),**arguments)
            with host._lock:
                editable();reviews.current(dev,body.scan_token)
                if selected() is not dev or facts!=official33_quality.rules()[0]:raise ValueError('Device or musical rules changed')
                if result.get('ai_question'):
                    return design_dialogue.response(dict(ready=True,scenes=len(targets),questions=[]),result['ai_question'],conversations.finish(turn,result['ai_question']))
                prepared=reviews.prepare(dev,body.scan_token,result['design'],target_scenes=targets)
                prepared.update(conversations.finish(turn));prepared.update({k:result[k] for k in ('backend','model') if k in result})
                return prepared
        except (ValueError,RuntimeError,OSError,KeyError,TypeError) as exc:raise HTTPException(409,str(exc)) from exc
        finally:
            if acquired:host._settings_lock.release()
            planning_lock.release()
