"""Shared read-only Gen-3 firmware metadata comparison, never write approval."""
from copy import deepcopy
from functools import lru_cache
import os
from pathlib import Path
import re

EDITORS = {'axefx3': 'Axe-Edit III', 'fm9': 'FM9-Edit', 'fm3': 'FM3-Edit'}
BASELINES = {'axefx3': '33.01', 'fm9': '12.00', 'fm3': None}


def compare(device, baseline, current, before, after, supported=None):
    """Same comparison for all products; addresses remain device-specific."""
    declared = supported is not None
    supported = set(supported or ())
    def records(metadata):
        return {(section['section'], p['parameter_id']): p
                for section in metadata['sections'] for p in section['parameters']}
    old, new = records(before), records(after)
    families = {s['section']: s.get('family') for s in after['sections']}
    changes = []
    for key in sorted(old.keys() | new.keys()):
        if old.get(key) == new.get(key):
            continue
        changes.append(dict(section=key[0], parameter_id=key[1], family=families.get(key[0]),
            change='added' if key not in old else 'removed' if key not in new else 'changed',
            tc_status='needs_review' if key in supported else 'not_enabled_by_this_comparison',
            before=old.get(key), after=new.get(key)))
    model_changes = []
    old_sections = {s['section']: s for s in before['sections']}
    for section in after['sections']:
        prior = old_sections.get(section['section'], {}).get('public_models')
        if prior != section.get('public_models'):
            model_changes.append(dict(section=section['section'], family=section.get('family'),
                tc_status='catalog_review_required'))
    return dict(device=device, baseline=baseline, current=current, status='compared',
        unchanged_controls=sum(old.get(k) == v for k, v in new.items()),
        tc_declared_controls=len(supported) if declared else None,
        tc_unchanged_controls=sum(k in supported and old.get(k)==v for k,v in new.items()) if declared else None,
        changes=changes, model_changes=model_changes,
        before_sha256=before['cache_sha256'], after_sha256=after['cache_sha256'],
        hardware_written=False, permissions_changed=False,
        notice='Editor metadata is evidence about available options, not SET encoding or physical write qualification. Unchanged metadata does not prove unchanged sound. New options are not automatically enabled.')


@lru_cache(maxsize=12)
def _inspect(path, size, modified):
    from devices.axefx3.metadata_inventory import inspect
    if not 46 < size <= 16*1024*1024:
        raise ValueError('Editor metadata size is outside the bounded range')
    return inspect(Path(path).read_bytes())


def _matching_path(device, version):
    match = re.match(r'^(\d{1,3})\.(\d{1,3})(?:\D|\.|$)', version or '')
    if not match or device not in EDITORS:
        return None
    folder = Path(os.environ.get('APPDATA', ''))/'Fractal Audio'/EDITORS[device]
    paths = list(folder.glob(f'effectDefinitions_*_{int(match[1])}p{int(match[2])}.cache'))
    if len(paths) != 1:
        return None
    return paths[0]


def _metadata(device, version):
    path=_matching_path(device,version)
    if path is None:return None
    stat = path.stat()
    return deepcopy(_inspect(str(path), stat.st_size, stat.st_mtime_ns))


def report(device, current, *, baseline=None, supported=None):
    baseline = baseline or BASELINES.get(device)
    result = dict(device=device, current=current, baseline=baseline, status='not_compared',
        changes=[], model_changes=[], hardware_written=False, permissions_changed=False,
        notice='A known TC baseline and both matching editor metadata files are required. Missing evidence is unknown, not proof of support or absence. No automatic write permission.')
    if not baseline or not current:
        return result
    try:
        before, after = _metadata(device, baseline), _metadata(device, current)
        if before is None or after is None:
            return result
        return compare(device, baseline, current, before, after, supported)
    except (OSError, ValueError, TypeError, KeyError):
        return result


def metadata_pair(device, current, *, baseline=None):
    """Sanitized matching facts for the central migration policy, not SET rights."""
    baseline=baseline or BASELINES.get(device)
    if not baseline or not current:return None,None
    result=[]
    for version in (baseline,current):
        try:result.append(_metadata(device,version))
        except (OSError,ValueError,TypeError,KeyError):result.append(None)
    return tuple(result)


def metadata_signature(device,current,*,baseline=None):
    """Private cache invalidation key; not firmware approval or API output."""
    result=[]
    try:
        for version in (baseline or BASELINES.get(device),current):
            path=_matching_path(device,version)
            if path is None:result.append(None)
            else:
                stat=path.stat();result.append((str(path),stat.st_size,stat.st_mtime_ns))
    except (OSError,ValueError,TypeError):return (None,None)
    return tuple(result)
