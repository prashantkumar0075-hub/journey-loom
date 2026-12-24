"""Render docs/meko-traces.md from a receipt written by meko_team.team."""
import json
import sys
from pathlib import Path

r = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else 'docs/meko-run.json').read_text())
c1, c2 = r['cycles']['1'], r['cycles']['2']
out = [f"# Journey Loom on Meko: run {r['run']}", '',
       'Read back from a real Meko server (open source, installed in CI). All shoppers are fictional.', '',
       '## Datapacks and who can reach them', '', '| Agent | Datapacks |', '| --- | --- |']
out += [f"| {a} | {', '.join(d)} |" for a, d in r['access'].items()]
out += ['', "The copy agent's request for customer data was refused before it reached Meko.", '',
        '## Cycle 1 decisions (analyst memory)', '']
out += [f"- {d['text']}" for d in c1['decisions']]
out += ['', f"Promoted to shared learnings: {len(c1['promoted']['inserted_ids'])} record (Welcome). The two 'keep testing' records stay private.", '',
        '## Cycle 2', '',
        f"- Planner recalled from shared learnings: {c2['recalled']} ({c2['retrieval']['shared_learning_hits']} shared hit, {c2['retrieval']['private_memory_hits_ignored']} private drafts ignored).",
        f"- DT-1002 Nikhil Ghosh: {c2['dt1002']}.",
        f"- Channels: {c2['channels']}. Messages that change because of the learning: {c2['messages_changed_vs_no_memory']}.",
        f"- Week-two plan artifact: {c2['artifact']['filename']}, sha256 {c2['artifact_sha256'][:12]}, read back byte for byte.", '',
        '## Decision traces (one per agent turn)', '']
for t in r['traces']:
    plan = t['plan'][0] if isinstance(t['plan'], list) else t['plan']
    out += [f"### {t['agent']} · {t['conversation']}", '', f"- **Task:** {t['input']}", f"- **Reasoning:** {t['reasoning']}",
            f"- **Plan:** {' → '.join((plan or '').splitlines())}", f"- **Output:** `{t['output']}`", '']
out += ['## Meko calls', '', ', '.join(f'{k} {v}' for k, v in r['calls'].items()) + f". Failed calls: {len(r['failed_calls'])}.", '']
Path('docs/meko-traces.md').write_text('\n'.join(out))
