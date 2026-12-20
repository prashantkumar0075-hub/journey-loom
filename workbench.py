"""Validate exported Workbench decisions before rendering the week-two snapshot."""
import json,sys
from pathlib import Path
from engine import replay,COPY

def unique(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError('Duplicate field')
        out[k]=v
    return out

def consume(text):
    if text.count('Assistant:\n')!=1: raise ValueError('Expected one fresh planner chat')
    result=json.loads(text.split('Assistant:\n')[1],object_pairs_hook=unique)
    pilot=replay()['learning']
    expected={s:'AB'[pilot[s]['choice']] if s in pilot else 'TEST' for s in COPY}
    if result!={'record':'LOOM-CEDAR-82','pilot':'JL-726','DT-1002':'Hold',**expected}:
        raise ValueError('Stop: unapproved record, unsupported choice or consent conflict')
    selected={s:dict(pilot[s],choice='AB'.index(result[s])) for s in COPY if result[s]!='TEST'}
    return dict(replay(selected),source='Meko WorkbenchLM replay',decision=result)

if __name__=='__main__':
    data=consume(Path(sys.argv[1] if len(sys.argv)>1 else 'planner.txt').read_text())
    Path('live.json').write_text(json.dumps(data))
