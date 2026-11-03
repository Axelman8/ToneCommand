"""Print the support backlog without MIDI, editor automation or write promotion.

Run: python -m tools.axefx3_support_inventory --firmware 33.01.20261031
     --chassis mk2 [--cache path-to-the-matching-editor-cache]
Cache contents, private IR/NAM labels, credentials and machine paths are not
published. The report contains factual metadata and existing implementation scope.
"""
import argparse
import json
from pathlib import Path
from fm9.paths import resource_path
from devices.axefx3 import metadata_inventory, support_inventory
from devices.axefx3.amp_cache import MAX_BYTES


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--firmware',required=True)
    parser.add_argument('--chassis',required=True,choices=('mk1','mk2'))
    parser.add_argument('--cache',type=Path)
    args=parser.parse_args(argv);metadata=None
    if args.cache:
        if args.cache.is_symlink() or not args.cache.is_file():
            parser.error('Explicit regular cache file required')
        with args.cache.open(mode='rb') as stream:data=stream.read(MAX_BYTES+1)
        metadata=metadata_inventory.inspect(data)
    catalog=json.loads(resource_path('config','fm9_catalog.json').read_text(encoding='utf-8'))
    result=support_inventory.report(args.firmware,args.chassis,metadata=metadata,
        fm9_parameters=catalog['data']['FM9_PARAMS'])
    # Public labels in this report describe choices, not owner slot content.
    if metadata:result['metadata']={key:value for key,value in metadata.items() if key!='sections'}
    print(json.dumps(result,ensure_ascii=True,indent=2,allow_nan=False))


if __name__=='__main__':main()
