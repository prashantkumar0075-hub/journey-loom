"""Journey Loom campaign team on Meko: two campaign cycles, five agents, three datapacks.

Cycle 1 (week one): research loads the brand kit and the customer snapshot, segmentation
and channel agents plan the pilot, the copy agent writes A/B drafts from the brand kit,
and the analyst stores a decision record for every journey. Only evidence-backed
winners are promoted to the shared learnings datapack.

Cycle 2 (week two): the planner recalls the promoted learnings from Meko (not from
Python), the channel agent re-reads the new customer snapshot (one shopper withdrew
consent), and the copy agent writes the final messages. Every agent turn is stored as
a Meko conversation with its reasoning and plan, so each decision has a trace.

Run:  python -m meko_team.team --url http://127.0.0.1:7777/mcp --token "$(meko token)"
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine import COPY, BRAND, profiles, plan, analyse, replay  # noqa: E402
from meko_team.client import Meko, MekoAgent  # noqa: E402

HERE = Path(__file__).resolve().parent
PILOT = 'JL-726'
RUN = time.strftime('%Y%m%d-%H%M%S')


def snapshot_csv(rows):
    out = io.StringIO()
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(out, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
    return out.getvalue()


READY = ('"ready"', '"completed"', '"complete"', '"indexed"', '"done"', '"processed"', '"succeeded"')


def state(reply):
    flat = json.dumps(reply).lower()
    if '"failed"' in flat:
        raise RuntimeError(f'indexing failed: {reply}')
    return any(w in flat for w in READY)


def wait_indexed(agent, dp, key, conv, timeout=300):
    start = time.time()
    while time.time() - start < timeout:
        st = agent('knowledgebase_document_status', dp, document_key=key, conversation_id=conv)
        if state(st):
            return st
        time.sleep(3)
    raise TimeoutError(f'{key} not indexed after {timeout}s')


def upload(agent, dp, path, conv):
    res = agent('knowledgebase_upload_file', dp, path=str(path), conversation_id=conv)
    key = res.get('document_key') or res.get('key') or res.get('document_id')
    if key and not res.get('already_uploaded') and not state(res):
        res = wait_indexed(agent, dp, key, conv)
    return res


TURNS = []


class Turn:
    """One agent turn stored as a Meko conversation message: the decision trace."""

    def __init__(self, agent, dp, title):
        self.agent, self.dp, self.title = agent, dp, title
        TURNS.append(self)
        conv = agent('conversation_create', dp, session_id=f'{RUN}-{agent.agent_id}-{title}', title=title,
                     metadata=json.dumps({'pilot': PILOT, 'run': RUN}))
        self.id = conv['id']

    def say(self, task, output, reasoning, plan_steps):
        r = self.agent('conversation_add_message', self.dp, conversation_id=self.id, input=task,
                       output=output, reasoning=reasoning, plan='\n'.join(plan_steps))
        return r.get('message_id')


def parse_assets(text):
    assets = {}
    for seg in COPY:
        m = re.search(rf'\|\s*{seg}\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|', text)
        if m:
            assets[seg] = (m.group(1).strip(), m.group(2).strip())
    return assets


LEARNING = re.compile(r'LEARNING (JL-\d+) \| (\w+) \| choose ([AB])')


def run(url, token, out_dir):
    meko = Meko(url, token)
    receipt = {'run': RUN, 'pilot': PILOT, 'brand': BRAND, 'synthetic': True, 'cycles': {}}

    # Datapacks: customer data and brand assets kept apart; learnings shared by the team.
    names = {'brand': f'Deccan Trail brand kit {RUN}', 'customers': f'Deccan Trail customers {RUN}',
             'learnings': f'Deccan Trail campaign learnings {RUN}'}
    setup = meko.call('conversation_create', agent_id='research_agent', session_id=f'{RUN}-setup',
                      title='Journey Loom setup', metadata=json.dumps({'pilot': PILOT, 'run': RUN}))['id']
    dp = {k: meko.call('datapack_create', agent_id='research_agent', name=v, conversation_id=setup)['datapack_id']
          for k, v in names.items()}
    receipt['datapacks'] = {k: {'id': dp[k], 'name': names[k]} for k in dp}

    research = MekoAgent(meko, 'research_agent', dp.values())
    segmentation = MekoAgent(meko, 'segmentation_agent', [dp['customers'], dp['learnings']])
    copywriter = MekoAgent(meko, 'copy_agent', [dp['brand'], dp['learnings']])
    channel = MekoAgent(meko, 'channel_agent', [dp['customers']])
    analyst = MekoAgent(meko, 'analyst_agent', [dp['learnings']])
    planner = MekoAgent(meko, 'planner_agent', [dp['learnings']])
    receipt['access'] = {a.agent_id: sorted(k for k, v in dp.items() if v in a.allowed)
                         for a in (research, segmentation, copywriter, channel, analyst, planner)}

    # Governance check: the copy agent must not reach customer data.
    try:
        copywriter('context_search', dp['customers'], query='Nikhil Ghosh consent', conversation_id=setup)
        raise AssertionError('copy agent reached the customer datapack')
    except PermissionError as e:
        receipt['governance_refusal'] = str(e)

    work = out_dir / 'knowledge'
    work.mkdir(parents=True, exist_ok=True)
    rows = profiles()
    week2 = [dict(p, EmailConsent=False, PushConsent=False) if p['ContactKey'] == 'DT-1002' else p for p in rows]
    (work / 'customers-week1.csv').write_text(snapshot_csv(rows))
    (work / 'customers-week2.csv').write_text(snapshot_csv(week2))
    (work / 'brand-kit.md').write_text((HERE / 'knowledge' / 'brand-kit.md').read_text())

    # ---------- Cycle 1 ----------
    c1 = receipt['cycles']['1'] = {}
    t = Turn(research, dp['brand'], 'cycle-1-research')
    upload(research, dp['brand'], (work / 'brand-kit.md').resolve(), t.id)
    t_c = Turn(research, dp['customers'], 'cycle-1-load-customers')
    upload(research, dp['customers'], (work / 'customers-week1.csv').resolve(), t_c.id)
    t.say('Load the brand kit and the week-one customer snapshot.',
          'Brand kit in the brand datapack; 360 synthetic shoppers in the customer datapack.',
          'Customer data and brand assets go to separate datapacks so each agent connects only to what it needs.',
          ['Upload brand-kit.md to brand', 'Upload customers-week1.csv to customers', 'Wait for indexing'])

    # Copy agent reads the approved assets from Meko, not from code.
    t = Turn(copywriter, dp['brand'], 'cycle-1-copy')
    kb = copywriter('knowledgebase_search', dp['brand'], query='approved copy assets Welcome Repeat Winback Arm A Arm B',
                    conversation_id=t.id, limit=8)
    assets = parse_assets('\n'.join(r.get('chunk_text', '') for r in kb.get('results', [])))
    if assets != {k: tuple(v) for k, v in COPY.items()}:
        raise AssertionError(f'copy assets from Meko differ from the approved kit: {assets}')
    rules = copywriter('context_search', dp['brand'], query='urgency discounts tone first name', conversation_id=t.id)
    t.say('Draft A/B copy for each journey from the brand kit.', json.dumps(assets, ensure_ascii=False),
          'Assets read back from the brand datapack match the approved kit; rules forbid urgency and invented discounts.',
          ['Search brand knowledge for the asset table', 'Check every asset against the kit', 'Store drafts'])
    copywriter('memory_add', dp['brand'], text=f'{PILOT} drafts approved for all three journeys, two arms each, no urgency, no discounts.',
               conversation_id=t.id, metadata=json.dumps({'pilot': PILOT, 'cycle': 1}))
    c1['copy_assets_from_meko'] = assets
    c1['brand_rules_hits'] = len(rules['results'].get('knowledge_base') or [])

    t = Turn(segmentation, dp['customers'], 'cycle-1-segmentation')
    pilot_plan = list(plan(rows, {}))
    seg = Counter(p.get('segment', p.get('hold')) for p in pilot_plan)
    segmentation('memory_add', dp['customers'], conversation_id=t.id,
                 text=f'{PILOT} week one audience: ' + ', '.join(f'{k} {v}' for k, v in sorted(seg.items())),
                 metadata=json.dumps({'pilot': PILOT, 'cycle': 1}))
    t.say('Segment the week-one snapshot.', json.dumps(seg),
          'Zero orders = Welcome, last order under 90 days = Repeat, 90 days or more = Winback; identity, data and frequency problems are held.',
          ['Read the snapshot', 'Apply lifecycle rules', 'Record segment sizes'])
    c1['segments'] = dict(seg)

    t = Turn(channel, dp['customers'], 'cycle-1-channel')
    ch = Counter(p.get('channel', 'Held') for p in pilot_plan)
    channel('memory_add', dp['customers'], conversation_id=t.id,
            text=f'{PILOT} week one channels: Email {ch["Email"]}, Push {ch["Push"]}, Held {ch["Held"]}. DT-1002 Nikhil Ghosh eligible by email in week one.',
            metadata=json.dumps({'pilot': PILOT, 'cycle': 1}))
    t.say('Pick a channel per shopper.', json.dumps(ch), 'Email with consent, else push with consent, else hold.',
          ['Check current consent', 'Apply frequency cap', 'Record channel counts'])
    c1['channels'] = dict(ch)

    # Simulated week-one results, then the analyst's decision records.
    data = replay()
    events = data['events']
    learning = analyse(events)
    t = Turn(analyst, dp['learnings'], 'cycle-1-analysis')
    records, promote = [], []
    for s in COPY:
        a, b = [[sum(e['click'] for e in events if e['segment'] == s and e['arm'] == arm),
                 sum(1 for e in events if e['segment'] == s and e['arm'] == arm)] for arm in (0, 1)]
        if s in learning:
            choice = 'AB'[learning[s]['choice']]
            text = (f'LEARNING {PILOT} | {s} | choose {choice} | "{COPY[s][learning[s]["choice"]]}" | '
                    f'B {b[0]}/{b[1]} vs A {a[0]}/{a[1]} clicks, gap {learning[s]["gap"]*100:+.2f} pp clears the guardrail')
        else:
            text = f'DECISION {PILOT} | {s} | keep testing | B {b[0]}/{b[1]} vs A {a[0]}/{a[1]} clicks, gap below the guardrail, no winner'
        m = analyst('memory_add', dp['learnings'], text=text, conversation_id=t.id,
                    metadata=json.dumps({'pilot': PILOT, 'segment': s, 'cycle': 1}))
        mid = m['results'][0]['id']
        records.append({'segment': s, 'memory_id': mid, 'text': text})
        if s in learning:
            promote.append(mid)
    promoted = analyst('memory_promote', dp['learnings'], conversation_id=t.id, memory_ids=promote)
    t.say('Decide which journeys have a winner.', json.dumps(records),
          'Beta(1,1) posterior means; a winner needs at least 30 per arm and a gap above both 5 points and two posterior SDs. Only winners are promoted to shared learnings; the rest stay private and keep testing.',
          ['Count clicks per arm', 'Apply the guardrail', 'Promote only evidence-backed winners'])
    c1['decisions'] = records
    c1['promoted'] = promoted

    plan_csv = snapshot_csv([{k: str(v) for k, v in p.items()} for p in pilot_plan if 'arm' in p])
    art1 = research('artifact_put', dp['learnings'], filename=f'{PILOT}-week1-plan.csv',
                    content_base64=base64.b64encode(plan_csv.encode()).decode(), content_type='text/csv', conversation_id=t.id)
    c1['artifact'] = {k: art1.get(k) for k in ('filename', 'content_hash', 'size_bytes')}

    # ---------- Cycle 2 ----------
    c2 = receipt['cycles']['2'] = {}
    t = Turn(research, dp['customers'], 'cycle-2-research')
    upload(research, dp['customers'], (work / 'customers-week2.csv').resolve(), t.id)
    research('memory_add', dp['customers'], conversation_id=t.id,
             text='DT-1002 Nikhil Ghosh withdrew email and push consent after week one. Hold every message.',
             metadata=json.dumps({'pilot': PILOT, 'cycle': 2, 'ContactKey': 'DT-1002'}))
    t.say('Load the week-two snapshot.', 'customers-week2.csv uploaded; one consent withdrawal recorded.',
          'Consent is read fresh every cycle; memory never grants consent.', ['Upload week-two snapshot', 'Record consent change'])

    t = Turn(planner, dp['learnings'], 'cycle-2-planning')
    found = planner('context_search', dp['learnings'], query=f'{PILOT} learning which journey message won', conversation_id=t.id, limit=10)
    # Only promoted learnings count: they live in the datapack's shared knowledge. Private,
    # unpromoted analyst drafts come back as memory hits and are ignored on purpose.
    texts = [r.get('chunk_text') or r.get('memory') or '' for r in (found['results'].get('knowledge_base') or [])]
    ignored_private = len(found['results'].get('memory') or [])
    recalled = {}
    for txt in texts:
        for pid, s, choice in LEARNING.findall(txt):
            if pid == PILOT:
                recalled[s] = choice
    choices = {s: recalled.get(s, 'TEST') for s in COPY}
    expected = {s: 'AB'[learning[s]['choice']] if s in learning else 'TEST' for s in COPY}
    if choices != expected:
        raise AssertionError(f'planner recalled {choices}, analyst decided {expected}')
    c2['recalled'] = choices
    c2['retrieval'] = {'shared_learning_hits': len(texts), 'private_memory_hits_ignored': ignored_private,
                       'token_savings': found.get('token_savings')}
    t.say('Plan week two from the team’s learnings.', json.dumps(choices),
          'Only promoted learnings are used. Journeys without a winner keep their 50/50 test.',
          ['Search shared learnings', 'Map each journey to A, B or TEST', 'Hand choices to the copy agent'])

    selected = {s: dict(learning[s], choice='AB'.index(c)) for s, c in choices.items() if c != 'TEST'}
    week2_plan = list(plan(week2, selected))
    control = list(plan(week2, {}))

    t = Turn(channel, dp['customers'], 'cycle-2-channel')
    consent = channel('memory_search', dp['customers'], query='DT-1002 consent withdrawn', conversation_id=t.id)
    nikhil = next(p for p in week2_plan if p['key'] == 'DT-1002')
    if 'hold' not in nikhil:
        raise AssertionError('DT-1002 must be held in week two')
    ch2 = Counter(p.get('channel', 'Held') for p in week2_plan)
    t.say('Confirm channels for week two.', json.dumps(ch2),
          'DT-1002 withdrew consent, so the winning message is still held for him.',
          ['Search consent memories', 'Re-read the week-two snapshot', 'Hold anyone without consent'])
    c2['channels'] = dict(ch2)
    c2['dt1002'] = nikhil['hold']
    c2['consent_memory_hits'] = len(consent.get('results', []))

    t = Turn(copywriter, dp['brand'], 'cycle-2-copy')
    samples = {}
    for p in week2_plan:
        if 'segment' in p and p['segment'] not in samples:
            samples[p['segment']] = p['message']
    t.say('Write the week-two messages.', json.dumps(samples, ensure_ascii=False),
          'Welcome uses the fit guide that won; Repeat and Winback keep testing both arms.',
          ['Apply recalled choices', 'Personalise with first names', 'Keep brand rules'])
    c2['sample_messages'] = samples
    c2['messages_changed_vs_no_memory'] = sum(a.get('arm') != b.get('arm') for a, b in zip(control, week2_plan))

    plan2 = snapshot_csv([{k: str(v) for k, v in p.items()} for p in week2_plan])
    art2 = planner('artifact_put', dp['learnings'], filename=f'{PILOT}-week2-plan.csv',
                   content_base64=base64.b64encode(plan2.encode()).decode(), content_type='text/csv', conversation_id=t.id)
    back = planner('artifact_get', dp['learnings'], content_hash=art2['content_hash'], conversation_id=t.id)
    if base64.b64decode(back['content_base64']).decode() != plan2:
        raise AssertionError('artifact round trip changed the plan')
    c2['artifact'] = {k: art2.get(k) for k in ('filename', 'content_hash', 'size_bytes')}
    c2['artifact_sha256'] = hashlib.sha256(plan2.encode()).hexdigest()

    # Read every decision trace back from Meko, so the receipt shows what Meko stored.
    receipt['traces'] = []
    for turn in TURNS:
        conv = turn.agent('conversation_get', turn.dp, conversation_id=turn.id, include_messages=True)
        for m in conv.get('messages') or []:
            receipt['traces'].append({'agent': turn.agent.agent_id, 'conversation': turn.title,
                                      'input': m.get('input'), 'output': (m.get('output') or '')[:400],
                                      'reasoning': m.get('reasoning'), 'plan': m.get('plan')})
    receipt['datapack_counts'] = {}
    for k in dp:
        d = meko.call('datapack_describe', agent_id='research_agent', datapack_id=dp[k], conversation_id=setup)
        receipt['datapack_counts'][k] = {f: d.get(f) for f in ('memory_count', 'learnings_count', 'collective_memory_count',
                                                                'knowledge_chunk_count', 'conversation_count')}
    try:
        receipt['metrics'] = meko.call('datapack_metrics', agent_id='research_agent', datapack_id=dp['learnings'], conversation_id=setup)
    except Exception as e:  # local-only tool; keep the run if a build lacks it
        receipt['metrics'] = {'unavailable': str(e)[:120]}
    receipt['calls'] = Counter(c['tool'] for c in meko.log)
    receipt['agents'] = sorted({c['agent'] for c in meko.log if c['agent']})
    receipt['failed_calls'] = [c for c in meko.log if c['error']]
    return receipt


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', required=True)
    ap.add_argument('--token', required=True)
    ap.add_argument('--out', default='meko-run')
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(exist_ok=True)
    r = run(a.url, a.token, out)
    (out / 'receipt.json').write_text(json.dumps(r, indent=2, ensure_ascii=False, default=str))
    print(json.dumps({k: r[k] for k in ('datapacks', 'access', 'datapack_counts')}, indent=1, default=str))
    print('cycle 2 recalled', r['cycles']['2']['recalled'], '| DT-1002', r['cycles']['2']['dt1002'],
          '| channels', r['cycles']['2']['channels'], '| changed', r['cycles']['2']['messages_changed_vs_no_memory'])
