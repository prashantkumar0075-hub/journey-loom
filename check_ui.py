import os
from playwright.sync_api import sync_playwright
from pathlib import Path
from engine import replay
d=replay()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),args=['--no-sandbox'])
    for w in (375,1280):
        t=b.new_page(viewport={'width':w,'height':900})
        errors=[]
        t.on('pageerror',lambda e:errors.append(str(e)))
        t.goto(Path('index.html').resolve().as_uri())
        assert t.locator('option').count()==360
        for sel,key in [('off','control'),('on','second')]:
            t.click('#'+sel)
            actual=t.evaluate("""()=>Array.from(document.querySelectorAll('option'),o=>{o.selected=true;document.querySelector('select').dispatchEvent(new Event('change'));return document.querySelector('output').textContent})""")
            assert actual==[d[key][int(i)].get('message','No message scheduled') for i in t.locator('option').evaluate_all('opts=>opts.map(o=>o.value)')]
        assert not errors and t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(w,'passed')
    b.close()
