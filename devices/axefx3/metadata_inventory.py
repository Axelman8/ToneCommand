"""Read-only Gen-3 metadata inventory, not a writer or a parameter registry.

Reuse amp_cache's strict record grammar and attribution. Private IR/NAM names
and special tables are consumed but never returned. Firmware identity and
physical addressing are NOT established by a cache filename or header.
"""
import hashlib
import struct

from .amp_cache import Reader, CacheError, amp_names


# Only already identified public model selectors, never IR or NAM slot names.
PUBLIC_SELECTORS = {7:12, 8:15, 10:0, 12:0, 13:0, 16:0, 20:0, 23:0, 25:0, 40:2}
SECTIONS = {7:'COMP', 8:'GEQ', 9:'PEQ', 10:'DISTORT', 11:'CABINET',
            12:'REVERB', 13:'DELAY', 16:'CHORUS', 17:'FLANGER', 20:'WAH',
            23:'PITCH', 24:'FILTER', 25:'FUZZ', 26:'ENHANCER', 40:'VOLUME',
            41:'INPUT', 46:'OUTPUT', 60:'NAM'}


def inspect(data):
    """Return factual records only after the complete immutable input validates."""
    if type(data) is not bytes:
        raise CacheError('Immutable cache bytes required')
    # Validation to EOF includes header, duplicates, sizes, numeric fields,
    # private table padding and the exact optional NAM scratchpad exception.
    amp_names(data)
    reader=Reader(data);sections=[]
    while reader.pos<len(data):
        tag,count=reader.take('II');records=[];models=None
        for _ in range(count):
            pid,code,pad,low,high,extra,step=reader.take('HHHffff')
            tail=reader.pos
            scratchpad=(tag,pid,code,low,high,extra,step)==(60,0,16,0.,256.,1.,0.)
            try:
                labels=reader.labels(empty_scratchpad=scratchpad)
            except CacheError:
                reader.pos=tail
                first,flags,padding=reader.take('IIH')
                kind='numeric';enum_count=None
            else:
                if 0xfff0<=pid<0xffff:
                    reader.take('H');size=reader.take('I')
                    for _ in range(size):reader.take('I')
                    continue  # No private slot names or special tables escape.
                flags,padding=reader.take('IH')
                kind='enum';enum_count=len(labels)
                if PUBLIC_SELECTORS.get(tag)==pid:
                    models={str(n):name for n,name in enumerate(labels)}
            records.append(dict(parameter_id=pid,type_code=code,kind=kind,
                metadata_minimum=low,metadata_maximum=high,step=step,enum_count=enum_count))
        sections.append(dict(section=tag,family=SECTIONS.get(tag),
            parameters=records,public_models=models))
    return dict(schema_version=1,cache_sha256=hashlib.sha256(data).hexdigest(),
        metadata_version=list(struct.unpack_from('<II',data)),
        firmware_identified=False,hardware_written=False,permissions_changed=False,
        sections=sections,parameter_records=sum(len(s['parameters']) for s in sections),
        unmapped_sections=[s['section'] for s in sections if s['family'] is None],
        note='Metadata only. No SET encoding, physical instance or firmware write approval.')
