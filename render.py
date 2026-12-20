import json,sys
from pathlib import Path
from engine import replay
data=json.loads(Path('live.json').read_text()) if '--live' in sys.argv else __import__('workbench').consume(Path('planner.txt').read_text())
if 'decision' not in data: raise ValueError('Run python workbench.py then python render.py --live') 
Path('index.html').write_text(Path('screen.html').read_text().replace('DATA_HERE',json.dumps(data).replace('<','\\u003c')))
