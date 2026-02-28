"""Add a saved live comparison to demo.json (without its vote)."""
import argparse
import json
from pathlib import Path
from experiments import DEMO_FILE, demos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('comparison', type=Path)
    parser.add_argument('--title', required=True)
    args = parser.parse_args()
    record = json.loads(args.comparison.read_text(encoding='utf-8'))
    if record.get('mode') != 'live' or len(record.get('responses', [])) != 2:
        parser.error('Use a single exported live comparison, not a demo or a history export.')
    if not all(r.get('text') and r.get('model') and r.get('seconds') is not None for r in record['responses']):
        parser.error('The live comparison does not contain two complete responses.')
    entry = {'title': args.title, 'category': record['category'], 'prompt': record['prompt'],
             'source': f"Saved live comparison {record['id']} · {record['created_at']}",
             'responses': record['responses'], 'settings': record.get('settings')}
    cases = demos()
    if any(c['title'] == args.title for c in cases):
        parser.error('Choose a unique demo title.')
    cases.append(entry)
    DEMO_FILE.write_text(json.dumps(cases, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('Demo added. Review data/demo.json before publishing.')

if __name__ == '__main__':
    main()
