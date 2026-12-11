"""Bind shared delta inheritance to exact FX3 identities and parent scopes.

Never relabel a connected firmware as its parent. Boundary receipts preserve
the measured product, transport and bulk layout; they are not per-knob tests.
Only the approved scope of a released parent feature is eligible for reuse.
"""
from copy import deepcopy
from functools import lru_cache
import hashlib
from importlib.resources import files
import json
from fm9.firmware_policy import Feature,advance,record_signature
from fm9.firmware_comparison import metadata_pair,metadata_signature
from . import firmware_identity as identity

# The full33.01/33.02 metadata pair and current complete-state/display boundary
# are recorded in the local acceptance documents. A future adapter adds one
# boundary receipt, not a copied collection of feature release flags.
_PARENT=identity.RELEASE3301_KEY
_BASE_SHA='a1dfe40b9775862df168e785b5fcc2824da10b93ae2cb63db9fba2810362bbf0'
_SNAPSHOT_SHA='1d6650ae652318df93b1e7486e6b390b36bcdab7b127dcce8fb3b34664986220'
_EDGES={identity.RELEASE3302_KEY:dict(parent=_PARENT,
    metadata_version=[33,2],
    unchanged_snapshot=_SNAPSHOT_SHA,
    source_sha='2484edb4f6d90643e06aaa69e276e9edf9f98ae7b2520b3f63b0914616d91971',
    contracts={'preset_transport':True,'amp_bulk_layout':True,'amp_display_codec':True,
        'modifier_layout':True,'preset_storage':True})}


def report(firmware,chassis):
    flags=_flags()
    return deepcopy(_cached_report(firmware,chassis,
        metadata_signature('axefx3',firmware,baseline=_PARENT),flags))


@lru_cache(maxsize=32)
def _cached_report(firmware,chassis,signature,flags):
    from . import existing_controls,official33_controls,official33_ops
    edge=_EDGES.get(firmware)
    before,after=metadata_pair('axefx3',firmware,baseline=_PARENT)
    approved=_approved_snapshot()
    if not _matches_approved(before,approved):before=approved
    source='matching_editor_metadata'
    if after is None and approved and edge and edge.get('unchanged_snapshot')==_SNAPSHOT_SHA:
        after=deepcopy(approved);after['metadata_version']=edge['metadata_version']
        after['cache_sha256']=edge['source_sha'];source='approved_scope_snapshot'
    # Private slot names can change the raw cache hash without changing a
    # function. Trust the exact identity boundary and compare record/model
    # dependencies individually, not a whole-cache equality shortcut.
    trusted=bool(edge and edge['parent']==_PARENT and before and after
        and after.get('metadata_version')==edge['metadata_version'])
    features=[Feature('amp:'+str(pid),extension.RELEASED and chassis=='mk2' and bool(extension.QUALIFIED_CONTEXTS.get(pid)),
        records=((10,pid),),model_entries=tuple((10,m) for m in sorted({m for m,ch in extension.QUALIFIED_CONTEXTS.get(pid,())})),
        contracts=('preset_transport','amp_bulk_layout','amp_display_codec'))
        for extension in existing_controls.AMP_EXTENSIONS for pid in extension.CANDIDATES]
    features.extend(Feature('numeric:'+ctrl.name,official33_controls.RELEASED,
        records=((official33_ops.INSERT[eid],pid),),contracts=('preset_transport',))
        for (eid,pid),ctrl in official33_controls.CONTROLS.items())
    if firmware==_PARENT:
        return dict(policy='inherit-approved-test-deltas-v1',baseline=_PARENT,current=firmware,
            chassis=chassis,baseline_approved=sum(f.approved for f in features) if chassis=='mk2' else 0,
            inherited=[],test_required=[],information_required=[],implementation_required=[],
            delta_test_targets=[],new_options=[],changed_model_sections=[],features=[],
            boundary_receipt_available=False,baseline_scope_preserved=True,
            hardware_written=False,permissions_changed=False,changes_only_policy=True)
    # These are separate contracts, not implicitly approved by Amp metadata.
    features.extend(Feature(name,True,contracts=(contract,)) for name,contract in (
        ('controller_bindings','modifier_layout'),('free_grid','grid_protocol'),
        ('nam_installation','nam_memory'),('preset_store','preset_storage')))
    contracts=(dict(edge['contracts']) if chassis=='mk2' else {'preset_transport':True}) if trusted and chassis in ('mk1','mk2') else {}
    from . import official33_scope,official_store
    if not official33_scope.controllers(firmware,chassis):contracts.pop('modifier_layout',None)
    if not official_store.RELEASED or not official_store.qualified(firmware,chassis):contracts.pop('preset_storage',None)
    result=advance('axefx3',_PARENT,firmware,before,after,features,contracts=contracts)
    result.update(chassis=chassis,baseline_scope_preserved=True,
        boundary_receipt_available=trusted and chassis in ('mk1','mk2'),metadata_source=source,
        changes_only_policy=True,independently_retested_on_current=False)
    return result


def _flags():
    from . import existing_controls,official33_controls,official33_scope,official_store
    return (official33_controls.RELEASED,*(e.RELEASED for e in existing_controls.AMP_EXTENSIONS),
        official33_scope.CONTROLLERS3302 is True,official_store.RELEASED is True,official_store.RELEASE3302 is True)


def _approved_snapshot():
    """Keep parent approvals if an editor update removes the old cache."""
    from . import amp_catalog
    try:
        text=files('devices.axefx3').joinpath('data','firmware_baseline_3301.json').read_text(encoding='utf-8')
        if len(text)>32768:return None
        data=json.loads(text)
        if hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=_SNAPSHOT_SHA:return None
        if data['source_cache_sha256']!=_BASE_SHA or data['firmware']!=_PARENT or data['device']!='axefx3':return None
        models={str(k):v for k,v in amp_catalog.roster(amp_catalog.FIRMWARE).items()}
        if hashlib.sha256(json.dumps(models,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=data['amp_models_sha256']:return None
        sections={}
        for key,digest in data['record_signatures'].items():
            section,pid=map(int,key.split('/'))
            sections.setdefault(section,[]).append(dict(parameter_id=pid,signature=digest))
        return dict(cache_sha256=_BASE_SHA,metadata_version=[33,1],complete_source=False,sections=[dict(section=tag,
            parameters=records,public_models=models if tag==10 else None) for tag,records in sections.items()])
    except (OSError,ValueError,TypeError,KeyError):return None


def _matches_approved(metadata,approved):
    if not metadata or not approved or metadata.get('metadata_version')!=[33,1]:return False
    def records(value):
        return {(s['section'],r['parameter_id']):record_signature(r)
            for s in value['sections'] for r in s['parameters']}
    prior,current=records(approved),records(metadata)
    if any(current.get(key)!=digest for key,digest in prior.items()):return False
    return next((s.get('public_models') for s in metadata['sections'] if s['section']==10),None)==next(
        s['public_models'] for s in approved['sections'] if s['section']==10)


def amp_parent(firmware,chassis,param_id=None):
    """Reuse a parent parameter approval; never expand model/channel coverage."""
    if firmware==_PARENT:return _PARENT
    if firmware not in _EDGES or type(param_id) is not int:return None
    result=_cached_report(firmware,chassis,
        metadata_signature('axefx3',firmware,baseline=_PARENT),
        _flags())
    return _PARENT if result['boundary_receipt_available'] and 'amp:'+str(param_id) in result['inherited'] else None


def numeric_allowed(firmware,chassis,eid,pid):
    """Existing scalar writes use the same per-control delta decision as plans."""
    from . import official33_controls
    if firmware==_PARENT:return True
    if firmware not in _EDGES:return False
    ctrl=official33_controls.CONTROLS.get((eid,pid))
    if ctrl is None and eid==67 and pid in (1,14):
        # Reverb2 has its own existing-only parent approval. It shares the
        # Reverb metadata codec, not Reverb1's physical address or model scope.
        from . import existing_controls
        if existing_controls.REVERB2_MODEL10_RELEASED:ctrl=existing_controls.reverb_candidate(pid)
    if ctrl is None:return False
    result=_cached_report(firmware,chassis,metadata_signature('axefx3',firmware,baseline=_PARENT),_flags())
    return 'numeric:'+ctrl.name in result['inherited']


def check_numeric_plan(state,operations):
    """Reject an affected build before staging or any partial hardware write."""
    from . import official33_controls
    firmware=state.get('firmware')
    if firmware not in _EDGES:return
    inherited=set(_cached_report(firmware,state.get('variant'),
        metadata_signature('axefx3',firmware,baseline=_PARENT),_flags())['inherited'])
    requested={(op.eid,op.pid) for op in operations if op.kind=='param'}
    if any((eid,pid) not in official33_controls.CONTROLS or
           'numeric:'+official33_controls.CONTROLS[eid,pid].name not in inherited for eid,pid in requested):
        raise ValueError('This build depends on a changed or unknown scalar; delta qualification required before sending')
