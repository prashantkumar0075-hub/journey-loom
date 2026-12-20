from playwright.sync_api import sync_playwright
from pathlib import Path
import os,subprocess
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    t=b.new_page(viewport={'width':1366,'height':1100})
    t.goto(Path('index.html').resolve().as_uri())
    t.add_style_tag(content='footer{font-size:14px} body{padding-bottom:100px} #caption{position:fixed;bottom:0;left:0;width:100%;background:#103f39;color:white;text-align:center;padding:20px;font-size:22px}')
    t.evaluate("document.body.insertAdjacentHTML('beforeend','<div id=caption></div>')")
    first=t.locator('#person').input_value()
    for i,(key,mode,msg) in enumerate([
      (first,'off','Three lifecycle journeys. Which messages should change next week?'),
      (first,'off','Without shared learning, this new shopper sees a generic product message.'),
      (first,'on','The fit guide earned 15 clicks from 56 shoppers. The original earned 6 from 55.'),
      (first,'on','Meko recalled the corrected record. Python verifies the choices.'),
      ('1','on','One shopper withdrew consent. Even a winning message stays on hold.'),
      (first,'on','Compare the same 360 profiles with memory on and off. No messages leave the lab.')]):
        t.select_option('#person',key); t.click('#'+mode)
        t.locator('#caption').evaluate('(e,msg)=>e.textContent=msg',msg)
        assert t.locator('aside').bounding_box()['y']+t.locator('aside').bounding_box()['height']<1020
        if i==3: t.locator('summary').click()
        if i==4: t.locator('summary').click()
        t.screenshot(path=f'frame{i}.png')
    b.close()
subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','1/6','-i','frame%d.png','-r','24','-pix_fmt','yuv420p','-movflags','+faststart','walkthrough.mp4'],check=True)
