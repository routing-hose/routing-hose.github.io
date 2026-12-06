#!/usr/bin/env python3
"""Check the concise research page, six demo videos, and accessible controls."""
import argparse,csv,hashlib,json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--url',default='http://localhost:8765');p.add_argument('--browser',default='/usr/bin/google-chrome');p.add_argument('--output',type=Path,default=Path('/tmp/rhdlo-site-check'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
class Links(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.links=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id' in d:
   assert d['id'] not in self.ids,('duplicate ID',d['id']);self.ids.add(d['id'])
  for k in ['href','src','poster','data-src']:
   if k in d:self.links.append(d[k])
links=Links();links.feed((root/'index.html').read_text())
for link in links.links:
 u=urlsplit(link)
 if u.scheme or u.netloc:continue
 if not u.path:assert not u.fragment or u.fragment in links.ids,link
 else:assert (root/unquote(u.path)).is_file(),link
manifest=json.loads((root/'assets/data/selected-media.json').read_text())
for clip in manifest['clips']:
 path=root/clip.get('output',clip.get('source',''))
 assert hashlib.sha256(path.read_bytes()).hexdigest()==clip.get('sha256',clip.get('source_sha256')),path
errors=[];failed=[];decoded=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],reduced_motion='reduce')
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:failed.append(f'{r.status} {r.url}') if r.status>=400 else None)
 page.goto(a.url,wait_until='networkidle')
 assert page.locator('h1').count()==1
 assert page.locator('#real video').count()==2
 assert page.locator('#simulation video').count()==4
 assert page.locator('video').count()==7 # Six demonstrations plus the decorative montage.
 assert page.locator('#hero-film').get_attribute('src') is None
 assert page.locator('#hero-film').evaluate('(v)=>v.paused')
 assert page.locator('details[open]').count()==0
 assert '81.3' in page.locator('.key-results').inner_text()
 assert '62.5' in page.locator('.key-results').inner_text()
 assert '1.07' in page.locator('.key-results').inner_text()
 page.screenshot(path=str(a.output/'desktop.png'))
 # Exercise the background's explicit play/pause even with reduced motion.
 page.locator('#hero-toggle').click();page.wait_for_function("!document.querySelector('#hero-film').paused")
 page.locator('#hero-toggle').click();assert page.locator('#hero-film').evaluate('(v)=>v.paused')
 for video in page.locator('.demo-video').all():
  video.scroll_into_view_if_needed()
  page.wait_for_function('(id)=>!!document.getElementById(id).getAttribute("src")',arg=video.get_attribute('id'))
  video.evaluate('(v)=>v.load()')
  page.wait_for_function('(id)=>document.getElementById(id).readyState>=1',arg=video.get_attribute('id'),timeout=30000)
  # Decode the beginning and outcome, not just metadata or a poster.
  for fraction in [.02,.95]:
   video.evaluate('async(v,f)=>{v.currentTime=v.duration*f;await v.play();await new Promise(resolve=>v.requestVideoFrameCallback(resolve));v.pause();}',fraction)
  assert video.evaluate('(v)=>v.videoWidth>0 && v.videoHeight>0')
  decoded.append(video.get_attribute('id'))
 # Only one demonstration plays at a time; off-screen videos stop.
 first=page.locator('#sim-g1');second=page.locator('#sim-g2')
 first.scroll_into_view_if_needed();first.evaluate('(v)=>v.play()');second.evaluate('(v)=>v.play()')
 assert first.evaluate('(v)=>v.paused')
 page.locator('#resources').scroll_into_view_if_needed()
 page.wait_for_function("document.querySelector('#sim-g2').paused")
 page.locator('.research-details summary').focus();page.keyboard.press('Enter');assert page.locator('#physical-source-note').is_visible()
 page.locator('.research-details summary').click()
 page.locator('.citation summary').click();page.locator('#copy-citation').click();page.wait_for_function("document.querySelector('#copy-status').textContent==='Copied'")
 assert 'Routing Hoses and Tubing' in page.evaluate('navigator.clipboard.readText()')
 page.locator('.citation summary').click()
 for width in [1440,768,390,320]:
  page.set_viewport_size({'width':width,'height':1000 if width==1440 else 844})
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),width
  for section in ['top','real','simulation','method']:
   page.locator('#'+section).evaluate('(e)=>window.scrollTo(0,e.offsetTop)')
   page.screenshot(path=str(a.output/f'{section}-{width}.png'))
  page.locator('a.wordmark').evaluate('(e)=>e.click()')
 assert not errors,errors
 assert not failed,failed
 # Normal-motion mode starts the hero; a manual pause survives scrolling away/back.
 page.emulate_media(reduced_motion='no-preference');page.goto(a.url,wait_until='domcontentloaded')
 page.wait_for_function("!document.querySelector('#hero-film').paused",timeout=30000)
 page.locator('#hero-toggle').click();page.locator('#real').scroll_into_view_if_needed();page.locator('#top').scroll_into_view_if_needed()
 assert page.locator('#hero-film').evaluate('(v)=>v.paused')
 b.close()
report={'status':'passed','url':a.url,'local_links':len(links.links),'demo_videos_decoded':decoded,'manifest_checksums':len(manifest['clips']),'widths':[1440,768,390,320],'keyboard_disclosures':'passed','clipboard':'passed','reduced_motion':'passed','visibility_pause':'passed','browser_errors':errors,'http_errors':failed}
(a.output/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
