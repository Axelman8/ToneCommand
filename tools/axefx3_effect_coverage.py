"""Report effect expansion work without opening MIDI or loading a preset."""
import argparse
import json
from fm9.registry import Registry
from devices.axefx3.effect_coverage import report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--firmware', required=True)
    parser.add_argument('--chassis', choices=('mk1', 'mk2'), required=True)
    args = parser.parse_args(argv)
    print(json.dumps(report(args.firmware, args.chassis, candidates=Registry().params),
                     indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
