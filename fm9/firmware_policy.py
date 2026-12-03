"""Shared delta-only firmware migration policy, separate from physical I/O.

An approved parent scope is reused, not re-tested or expanded. Only changed
dependencies and new features enter the development/hardware-test queue.
Unknown protocol or storage evidence is not an unchanged dependency.
"""
from copy import deepcopy
from dataclasses import dataclass,replace
import hashlib
import json
import re


def record_signature(record):
    """Stable public-schema fingerprint; snapshots contain no raw editor data."""
    if 'signature' in record:
        value=record['signature']
        if set(record)!={'parameter_id','signature'} or type(value) is not str or not re.fullmatch('[0-9a-f]{64}',value):
            raise ValueError('Invalid approved record signature')
        return value
    return hashlib.sha256(json.dumps(record,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Feature:
    name: str
    approved: bool
    records: tuple[tuple[int, int], ...] = ()
    models: tuple[int, ...] = ()
    model_entries: tuple[tuple[int, int], ...] = ()
    contracts: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()


def carry_forward(features,result,*,qualified_changes=()):
    """Use the last approved child as the next parent, without resetting scope.

    An adapter supplies newly qualified delta names from its evidence ledger.
    Unknown contracts cannot be declared qualified by this shortcut.
    """
    features=tuple(features);names={f.name for f in features}
    rows={r['feature']:r['status'] for r in result['features']}
    qualified=set(qualified_changes)
    if len(names)!=len(features) or names!=rows.keys() or any(type(n) is not str for n in qualified):
        raise ValueError('Matching exact parent features required')
    eligible={n for n,s in rows.items() if s in ('needs_change_tests','not_previously_approved')}
    if not qualified<=eligible:raise ValueError('Only recorded change qualifications can be added')
    return tuple(replace(f,approved=rows[f.name]=='inherited' or f.name in qualified) for f in features)


def advance(device, baseline, current, before, after, features, *, contracts=None):
    """Produce inherited scopes and a delta test plan without any device write.

    Contracts are reviewed by the owning adapter, not asserted by the AI or
    inferred from a version number. True means unchanged, False means changed;
    an omitted contract is unknown. Physical chassis/instance/model ranges
    remain those of the approved parent, outside this product-neutral engine.
    """
    if device not in ('axefx3', 'fm9', 'fm3') or any(type(v) is not str or not v for v in (baseline, current)):
        raise ValueError('Explicit Fractal device and firmware labels required')
    features=tuple(features)
    if any(type(f) is not Feature or type(f.name) is not str or not f.name
           or type(f.approved) is not bool for f in features):
        raise ValueError('Typed parent approvals required')
    names={f.name:f for f in features}
    if len(names)!=len(features):raise ValueError('Duplicate firmware feature')
    contracts=dict(contracts or {})
    if any(type(k) is not str or type(v) is not bool for k,v in contracts.items()):
        raise ValueError('Contract declarations must be explicit booleans')
    for f in features:
        if (any(type(pair) is not tuple or len(pair)!=2 or any(type(n) is not int or n<0 for n in pair) for pair in f.records)
                or any(type(n) is not int or n<0 for n in f.models)
                or any(type(pair) is not tuple or len(pair)!=2 or any(type(n) is not int or n<0 for n in pair) for pair in f.model_entries)
                or any(type(n) is not str or not n for n in (*f.contracts,*f.requires))
                or set(f.requires)-names.keys()):
            raise ValueError('Complete typed feature dependencies required')

    def index(metadata):
        if metadata is None:return None,None
        if type(metadata) is not dict or type(metadata.get('sections')) is not list:
            raise ValueError('Complete parsed firmware metadata required')
        records={};models={};sections=set()
        for section in metadata['sections']:
            tag=section['section']
            if type(tag) is not int or tag<0 or tag in sections:raise ValueError('Duplicate or invalid section')
            sections.add(tag);models[tag]=section.get('public_models')
            for record in section['parameters']:
                pid=record['parameter_id'];key=(tag,pid)
                if type(pid) is not int or pid<0 or key in records:raise ValueError('Duplicate or invalid parameter')
                records[key]=record_signature(record)
        return records,models
    old,old_models=index(before);new,new_models=index(after)
    memo={};visiting=set()
    def resolve(name):
        if name in memo:return memo[name]
        if name in visiting:raise ValueError('Cyclic firmware dependencies')
        visiting.add(name);f=names[name];changed=[];unknown=[]
        for tag,pid in f.records:
            key=(tag,pid)
            if old is None or new is None or key not in old:unknown.append(f'parameter:{tag}/{pid}')
            elif key not in new or old[key]!=new[key]:changed.append(f'parameter:{tag}/{pid}')
        for tag in f.models:
            if old_models is None or new_models is None or old_models.get(tag) is None:
                unknown.append(f'models:{tag}')
            elif old_models[tag]!=new_models.get(tag):changed.append(f'models:{tag}')
        for tag,ordinal in f.model_entries:
            key=str(ordinal)
            if old_models is None or new_models is None or not old_models.get(tag) or key not in old_models[tag]:
                unknown.append(f'model:{tag}/{ordinal}')
            elif old_models[tag][key]!=(new_models.get(tag) or {}).get(key):changed.append(f'model:{tag}/{ordinal}')
        for contract in f.contracts:
            if contract not in contracts:unknown.append('contract:'+contract)
            elif contracts[contract] is False:changed.append('contract:'+contract)
        for dependency in f.requires:
            status=resolve(dependency)['status']
            if status=='needs_change_tests':changed.append('feature:'+dependency)
            elif status!='inherited':unknown.append('feature:'+dependency)
        if not (f.records or f.models or f.model_entries or f.contracts or f.requires):unknown.append('no_dependencies_declared')
        status=('not_previously_approved' if not f.approved else 'needs_change_tests' if changed
                else 'needs_information' if unknown else 'inherited')
        row=dict(feature=name,status=status,reuse_parent_approval=status=='inherited',
            repeat_hardware_tests=status=='needs_change_tests',changed=changed,unknown=unknown)
        memo[name]=row;visiting.remove(name);return row
    rows=[resolve(f.name) for f in features]
    deltas=[]
    if old is not None and new is not None:
        deltas=[dict(section=key[0],parameter_id=key[1],
            change='added' if key not in old else 'removed' if key not in new else 'changed')
            for key in sorted(old.keys()|new.keys()) if old.get(key)!=new.get(key)
            and (key in old or before.get('complete_source',True))]
    return deepcopy(dict(policy='inherit-approved-test-deltas-v1',device=device,baseline=baseline,current=current,
        features=rows,inherited=[r['feature'] for r in rows if r['status']=='inherited'],
        test_required=[r['feature'] for r in rows if r['status']=='needs_change_tests'],
        information_required=[r['feature'] for r in rows if r['status']=='needs_information'],
        implementation_required=[r['feature'] for r in rows if r['status']=='not_previously_approved'],
        delta_test_targets=deltas,new_options=[r for r in deltas if r['change']=='added'],
        delta_coverage='complete_metadata' if before and before.get('complete_source',True) and after else 'approved_scope_only',
        changed_model_sections=sorted(tag for tag in old_models.keys()|new_models.keys()
            if old_models.get(tag)!=new_models.get(tag)) if old_models is not None and new_models is not None else [],
        hardware_written=False,permissions_changed=False,
        notice='Reuse approved parent scope for unchanged dependencies. Test changed dependencies only. Keep normal SEND/readback checks. Unknown is not unchanged; this plan does not grant raw writes.'))
