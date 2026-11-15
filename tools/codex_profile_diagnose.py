"""Offline-only configuration diagnosis. Never qualifies or enables production."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile

from fm9 import codex_boundary as boundary
from tools.codex_boundary_probe import probe


def variant(original, name):
    def build(*args):
        argv=original(*args)
        if name in ('nested-disabled','nested-strict'):
            index=argv.index('code_mode')
            assert argv[index-1]=='--disable'
            argv[index-1:index+1]=['-c','features.code_mode.enabled=false']
            argv[-1:-1]=['--disable','code_mode_only']
        if name=='nested-strict':argv[-1:-1]=['--strict-config']
        return argv
    return build


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--model',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not args.binary.is_absolute() or not args.binary.is_file():
        parser.error('Explicit existing native executable required')
    report=dict(started=datetime.now(timezone.utc).isoformat(),production_enabled=False,
        authenticated_calls=False,device_access=False,cases=[])
    original=boundary.command
    try:
        with tempfile.TemporaryDirectory(prefix='tc-profile-diagnosis-') as base:
            for name in ('baseline','nested-disabled','nested-strict'):
                folder=Path(base)/name;folder.mkdir()
                boundary.command=variant(original,name)
                outcome=probe(args.binary,'proposal',folder,args.model)
                outcome['profile_variant']=name;report['cases'].append(outcome)
                print(name,outcome['reason'],outcome['accepted'],outcome['synthetic_only_diagnostics'],flush=True)
    finally:
        boundary.command=original
        args.output.write_text(json.dumps(report,indent=2),encoding='utf-8')


if __name__=='__main__':main()
