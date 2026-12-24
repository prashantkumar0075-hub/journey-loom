"""Minimal client for Meko's MCP endpoint (Streamable HTTP, stateless, JSON replies).

Every agent in the campaign team gets its own MekoAgent with an agent_id and an
allowlist of datapacks. A call that names a datapack outside the allowlist is
refused here, before it reaches Meko, so the copy agent can never read customer data.
"""
import json
import urllib.request


class MekoError(RuntimeError):
    pass


class Meko:
    def __init__(self, url, token):
        self.url, self.token, self._id = url, token, 0
        self.log = []  # every call: agent, tool, datapack, error code (no arguments, no text)

    def call(self, tool, agent_id=None, **args):
        self._id += 1
        if agent_id:
            args['agent_id'] = agent_id
        body = json.dumps({'jsonrpc': '2.0', 'id': self._id, 'method': 'tools/call',
                           'params': {'name': tool, 'arguments': args}}).encode()
        req = urllib.request.Request(self.url, body, {
            'Content-Type': 'application/json',
            'Accept': 'application/json, text/event-stream',
            'Authorization': 'Bearer ' + self.token})
        with urllib.request.urlopen(req, timeout=120) as r:
            reply = json.loads(r.read())
        if 'error' in reply:
            raise MekoError(f'{tool}: {reply["error"]}')
        res = reply['result']
        text = res['content'][0]['text'] if res.get('content') else ''
        try:
            data = json.loads(text)
        except ValueError:
            data = {'text': text}
        code = data.get('error') if isinstance(data, dict) else None
        self.log.append({'agent': agent_id, 'tool': tool, 'datapack': args.get('datapack_id'), 'error': code})
        if res.get('isError') or code:
            raise MekoError(f'{tool}: {code or text[:200]} {data.get("detail", "") if isinstance(data, dict) else ""}')
        return data


class MekoAgent:
    def __init__(self, meko, agent_id, datapacks):
        self.meko, self.agent_id, self.allowed = meko, agent_id, set(datapacks)

    def __call__(self, tool, datapack_id, **args):
        if datapack_id not in self.allowed:
            raise PermissionError(f'{self.agent_id} is not connected to datapack {datapack_id}')
        return self.meko.call(tool, agent_id=self.agent_id, datapack_id=datapack_id, **args)
