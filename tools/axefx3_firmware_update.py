"""Print the central delta-only update plan; no ports, accounts or writes."""
import argparse
import json
from devices.axefx3.firmware_policy import report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--firmware',required=True)
    parser.add_argument('--chassis',required=True,choices=('mk1','mk2'))
    args=parser.parse_args(argv)
    print(json.dumps(report(args.firmware,args.chassis),indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
