"""Offline test of the Meko campaign team against an in-memory stand-in for Meko's MCP tools.
The real run against Meko is in .github/workflows/meko.yml."""
import base64
import hashlib
import tempfile
import unittest
import uuid
from pathlib import Path

from meko_team import team
from meko_team.client import Meko


class FakeMeko(Meko):
    def __init__(self):
        super().__init__('fake', 'fake')
        self.dps, self.mem, self.kb, self.art, self.conv = {}, [], [], {}, {}

    def call(self, tool, agent_id=None, **a):
        dp = a.get('datapack_id')
        self.log.append({'agent': agent_id, 'tool': tool, 'datapack': dp, 'error': None})
        words = lambda q: set(q.lower().split())
        if tool == 'datapack_create':
            i = uuid.uuid4().hex
            self.dps[i] = a['name']
            return {'datapack_id': i}
        if tool == 'knowledgebase_upload_file':
            text = Path(a['path']).read_text()
            for chunk in [text[i:i + 2000] for i in range(0, len(text), 2000)]:
                self.kb.append((dp, chunk))
            return {'document_key': uuid.uuid4().hex, 'status': 'ready'}
        if tool == 'conversation_create':
            i = uuid.uuid4().hex
            self.conv[i] = (dp, agent_id, [])
            return {'id': i}
        if tool == 'conversation_add_message':
            self.conv[a['conversation_id']][2].append(a)
            return {'status': 'accepted', 'message_id': uuid.uuid4().hex}
        if tool == 'conversation_get':
            return {'messages': self.conv[a['conversation_id']][2]}
        if tool == 'memory_add':
            i = str(uuid.uuid4())
            self.mem.append(dict(id=i, dp=dp, memory=a['text'], promoted=False))
            return {'results': [{'id': i, 'memory': a['text'], 'event': 'ADD'}]}
        if tool == 'memory_promote':
            for m in self.mem:
                if m['id'] in a['memory_ids']:
                    m['promoted'] = True
                    self.kb.append((dp, m['memory']))
            return {'inserted_ids': a['memory_ids'], 'updated_ids': [], 'not_found_ids': []}
        if tool in ('knowledgebase_search', 'context_search', 'memory_search'):
            q = words(a['query'])
            kb = [{'chunk_text': c} for d, c in self.kb if d == dp and q & words(c)]
            mem = [{'id': m['id'], 'memory': m['memory']} for m in self.mem if m['dp'] == dp and q & words(m['memory'])]
            if tool == 'knowledgebase_search':
                return {'results': kb, 'count': len(kb)}
            if tool == 'memory_search':
                return {'results': mem}
            return {'results': {'knowledge_base': kb, 'memory': mem, 'conversation': {'hits': []}}, 'token_savings': {}}
        if tool == 'artifact_put':
            h = hashlib.sha256(base64.b64decode(a['content_base64'])).hexdigest()
            self.art[h] = a['content_base64']
            return {'content_hash': h, 'filename': a['filename'], 'size_bytes': len(base64.b64decode(a['content_base64']))}
        if tool == 'artifact_get':
            return {'content_base64': self.art[a['content_hash']]}
        if tool == 'datapack_describe':
            return {'memory_count': sum(m['dp'] == dp for m in self.mem)}
        if tool == 'datapack_metrics':
            return {}
        raise AssertionError('unexpected tool ' + tool)


class TeamTests(unittest.TestCase):
    def test_two_cycles(self):
        fake = FakeMeko()
        team.Meko = lambda url, token: fake
        team.TURNS.clear()
        with tempfile.TemporaryDirectory() as d:
            r = team.run('fake', 'fake', Path(d))
        c1, c2 = r['cycles']['1'], r['cycles']['2']
        self.assertEqual(c2['recalled'], {'Welcome': 'B', 'Repeat': 'TEST', 'Winback': 'TEST'})
        self.assertEqual(c2['dt1002'], 'Consent hold')
        self.assertEqual(c2['channels'], {'Email': 311, 'Push': 21, 'Held': 28})
        self.assertEqual(c2['messages_changed_vs_no_memory'], 55)
        self.assertGreaterEqual(len(r['traces']), 9)
        self.assertTrue(all(t['reasoning'] and t['plan'] for t in r['traces']))
        self.assertEqual(len(c1['promoted']['inserted_ids']), 1)
        self.assertIn('copy_agent is not connected', r['governance_refusal'])
        self.assertEqual(r['access']['copy_agent'], ['brand', 'learnings'])
        self.assertNotIn('customers', r['access']['planner_agent'])
        self.assertEqual(sorted(r['agents']), sorted(['research_agent', 'segmentation_agent', 'copy_agent', 'channel_agent', 'analyst_agent', 'planner_agent']))

    def test_no_learning_without_promotion(self):
        fake = FakeMeko()
        real_promote = fake.call

        def no_promote(tool, agent_id=None, **a):
            if tool == 'memory_promote':
                return {'inserted_ids': [], 'updated_ids': [], 'not_found_ids': a['memory_ids']}
            return real_promote(tool, agent_id, **a)
        fake.call = no_promote
        team.Meko = lambda url, token: fake
        with tempfile.TemporaryDirectory() as d, self.assertRaises(AssertionError):
            team.run('fake', 'fake', Path(d))


if __name__ == '__main__':
    unittest.main()
