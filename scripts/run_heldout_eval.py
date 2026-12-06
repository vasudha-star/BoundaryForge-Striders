"""Run post-hoc held-out evaluation on frozen task packages."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from boundaryforge.heldout_eval import aggregate_heldout


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('runs', nargs='+', type=Path, help='Completed run directories containing accepted tasks')
    p.add_argument('--out', type=Path, required=True, help='Output JSON path')
    p.add_argument('--workers', type=int, default=2)
    args = p.parse_args()
    report = aggregate_heldout(args.runs, args.out, workers=args.workers)
    print(json.dumps({
        'tasks_evaluated': report['tasks_evaluated'],
        'total_candidates': report['total_candidates'],
        'methods': report['methods'],
        'by_family': report['by_family'],
    }, indent=2))


if __name__ == '__main__':
    main()

