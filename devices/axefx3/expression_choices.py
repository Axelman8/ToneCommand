"""Target-specific user expression choices. No MIDI or global CC configuration."""
import json
import re
from .official33_ops import owner,curve
from .official33_plan import EFFECTS

ALIASES={'wah':r'\bwah(?:wah)?\b','volume':r'\b(?:volume|volumepedaal)\b',
         'pitch':r'\b(?:pitch|whammy|toonhoogte)\b'}


def existing(state):
    result={}
    for target in ALIASES:
        eid=EFFECTS[target];index=owner(state,eid)
        if index is None:continue
        words=state['modifiers'][index]
        if words[0] not in (12,13) or not curve(words,eid):continue
        result[target]=dict(source='External '+str(words[0]-11),
            auto_engage='Fast Pos' if words[10]==6 else 'Off')
    return result


def text_sources(text,target):
    result=set()
    for sentence in re.split(r'[.;!\n]',text):
        targets={key for key,pattern in ALIASES.items() if re.search(pattern,sentence,re.I)}
        clauses=[sentence] if targets=={target} else re.split(r',|\b(?:and|en)\b',sentence,flags=re.I)
        for clause in clauses:
            scoped={key for key,pattern in ALIASES.items() if re.search(pattern,clause,re.I)}
            if scoped=={target}:result.update('External '+v for v in re.findall(r'\bexternal\s*([12])\b',clause,re.I))
    return result


def answered_sources(history,target):
    result=set()
    for turn in history:
        questions={q['id']:q['text'] for q in turn.get('questions',[])}
        for answer in turn.get('answers',[]):
            question=questions.get(answer['id'],'')
            scoped={key for key,pattern in ALIASES.items() if re.search(pattern,question,re.I)}
            if scoped=={target}:
                result.update('External '+v for v in re.findall(r'\bexternal\s*([12])\b',answer['text'],re.I))
    return result


def validate(design,choices,text,state,wah_auto=None,history=()):
    old=existing(state);controllers={c['target']:c for c in design['controllers']}
    for target,source in choices.items():
        if source is None:continue
        controller=controllers.get(target)
        if controller is None or controller['source']!=source:
            raise ValueError('Use the user-selected '+target+' source '+source+' or ask a clarification; do not substitute or omit it')
        if target=='wah':
            mode=wah_auto if wah_auto is not None else old.get('wah',{}).get('auto_engage','Off')
            if controller['auto_engage']!=mode:
                raise ValueError('Respect the user-selected or preserved Wah Auto Engage mode or ask a clarification')
    for target,controller in controllers.items():
        if choices.get(target) is not None:continue
        if controller==dict(target=target,**old.get(target,{})):continue
        if controller['source'] not in text_sources(text,target)|answered_sources(history,target):
            raise ValueError('Ask which controller to use for '+target+'; do not guess or copy a source from another effect')


def context(choices,state):
    return ('\nExpression sources explicitly chosen by the user, per effect: '+json.dumps(choices)+
        '\nThese form choices are binding. Include each selected target in the design and use that exact source, '
        'or ask a clarification. A Wah choice does not authorize a Volume/Pitch assignment. '
        'An unselected target means preserve an existing binding, or ask before creating a new one. '
        'Never configure global pedal jacks or MIDI CC mapping. Existing bindings read from this preset: '+json.dumps(existing(state)))
