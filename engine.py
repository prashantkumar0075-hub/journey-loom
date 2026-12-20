"""Journey Loom | synthetic SFMC-style dry run. No send connector."""
from collections import Counter, defaultdict
from itertools import product
from random import Random
import json
from pathlib import Path

BRAND = "Deccan Trail Co."
COPY = {
 'Welcome': ('See our walking essentials.', 'Start with the three-minute boot fit guide.'),
 'Repeat': ('Explore the new walking collection.', 'Find care tips for your trail shoes.'),
 'Winback': ('See what’s new on the trail.', 'Explore our weekend walking routes.')}
def profiles():
    names=list(product('Aditi Riya Vihaan Kavya Ananya Rohan Arjun Ishita Dev Neha Yash Nisha Aarav Nikhil Sneha Tara Kunal Naina Varun Priya'.split(),'Rao Mehta Singh Patel Iyer Verma Shah Das Kulkarni Nair Malhotra Kapoor Bhat Joshi Gupta Sharma Menon Jain Ghosh Mishra'.split()))
    rng=Random(64)
    rng.shuffle(names)
    return [dict(ContactKey=f'DT-{i+1001}',FirstName=f,LastName=l,Orders=i%3,DaysSinceOrder=[None,42,137][i%3],EmailConsent=i%13!=0,PushConsent=i%5!=0,Touches7d=int(i%17==0)*2) for i,(f,l) in enumerate(names[:360])]

def audience(rows):
    counts=Counter(p.get('ContactKey') for p in rows)
    for p in rows:
        key=p.get('ContactKey')
        n,d,t=(p.get(k) for k in ('Orders','DaysSinceOrder','Touches7d'))
        if not isinstance(key,str) or not key.strip() or counts[key]!=1: yield key,'Identity hold',None
        elif type(t)!=int or t<0 or type(n)!=int or n<0 or (n and (type(d)!=int or d<0)) or (not n and d!=None): yield key,'Data hold',None
        elif t>=2: yield key,'Frequency hold',None
        else:
            channel=next((c for c in ('Email','Push') if p.get(c+'Consent') is True),None)
            yield key,('Welcome' if not n else 'Winback' if d>=90 else 'Repeat') if channel else 'Consent hold',channel

def plan(rows,memory):
    people={p.get('ContactKey'):p for p in rows}
    for key,segment,channel in audience(rows):
        if not channel:
            yield dict(key=key,hold=segment)
            continue
        first=people[key].get('FirstName') or 'there'
        prior=memory.get(segment)
        arm=prior['choice'] if prior else int(key.split('-')[-1])%2 if key.split('-')[-1].isascii() and key.split('-')[-1].isdigit() and len(key.split('-')[-1])<16 else sum(key.encode())%2
        yield dict(key=key,segment=segment,channel=channel,arm=arm,message=f'Hi {first}, {COPY[segment][arm]} — {BRAND}',basis=prior or 'balanced A/B pilot')

def analyse(events):
    groups=defaultdict(lambda:[[0,0],[0,0]])
    seen=set()
    for e in events:
        if e['key'] in seen or type(e['click'])!=bool: raise ValueError('Invalid or repeated outcome')
        seen.add(e['key'])
        pair=groups[e['segment']][e['arm']]
        pair[0]+=int(e['click'])
        pair[1]+=1
    result={}
    for s,(a,b) in groups.items():
        if min(a[1],b[1])<30: continue
        # Beta(1,1) posterior means. Five-point guardrail, not a significance test.
        gap=(b[0]+1)/(b[1]+2)-(a[0]+1)/(a[1]+2)
        from math import sqrt
        def variance(x):
            k,n=x
            return (k+1)*(n-k+1)/((n+2)**2*(n+3))
        if abs(gap)>=max(.05,2*sqrt(variance(a)+variance(b))): result[s]=dict(choice=int(gap>0),pilot=[a,b],gap=round(gap,4))
    return result

def replay(recalled=None):
    rows=profiles()
    pilot=list(plan(rows,{}))
    rng=Random(77)
    events=[dict(e,click=rng.random()<{'Welcome':[.08,.29],'Repeat':[.30,.09],'Winback':[.12,.12]}[e['segment']][e['arm']]) for e in pilot if 'arm' in e]
    memory=analyse(events)
    # Next weekly snapshot. Simulate a withdrawal after the pilot.
    next_rows=[dict(p,EmailConsent=False,PushConsent=False) if p['ContactKey']=='DT-1002' else p for p in rows]
    return dict(synthetic=True,brand=BRAND,customers=rows,pilot=pilot,events=events,learning=memory,control=list(plan(next_rows,{})),second=list(plan(next_rows,memory if recalled is None else recalled)))
if __name__=='__main__':
    data=replay()
    Path('replay.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print(data['learning'],sum(a.get('arm')!=b.get('arm') for a,b in zip(data['control'],data['second'])))
