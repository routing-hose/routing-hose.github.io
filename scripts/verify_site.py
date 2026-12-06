#!/usr/bin/env python3
"""Browser and local-link checks for the static research page. Requires Playwright.
Start a local HTTP server, then run: python scripts/verify_site.py --url http://localhost:8765
"""
import argparse,hashlib,json,re
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--url',default='http://localhost:8765');p.add_argument('--browser',default='/usr/bin/google-chrome');p.add_argument('--output',type=Path,default=Path('/tmp/rhdlo-site-check'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
class Links(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.links=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id' in d:self.ids.add(d['id'])
  for k in ['href','src','poster','data-src']:
   if k in d:self.links.append(d[k])
links=Links();links.feed((root/'index.html').read_text())
for link in links.links:
 u=urlsplit(link)
 if u.scheme or u.netloc:continue
 if not u.path:assert not u.fragment or u.fragment in links.ids,link
 else:assert (root/unquote(u.path)).is_file(),link
errors=[];failed=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],reduced_motion='reduce',accept_downloads=True)
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:failed.append(f'{r.status} {r.url}') if r.status>=400 else None)
 page.goto(a.url,wait_until='domcontentloaded');page.locator('#result-bars .result-row').first.wait_for()
 page.screenshot(path=str(a.output/'desktop.png'))
 assert page.locator('h1').count()==1
 assert not page.evaluate('document.documentElement.scrollWidth > innerWidth')
 # Compare all values in the explorer with the independent full Table III markup.
 table=page.locator('.mppi-table tbody tr');table_values={}
 for row in table.all():
  cells=row.locator('td').all_text_contents();table_values[cells[0].strip()]=cells[1:]
 for setting,goals in [('sim',['avg','G1','G2','G3','G4']),('real',['avg','G1','G5'])]:
  page.locator(f'[data-setting="{setting}"]').click()
  for goal in goals:
   page.select_option('#result-goal',goal)
   key=('Sim. ' if setting=='sim' else 'Real ')+('avg.' if goal=='avg' else goal)
   values=table_values[key]
   for n,idx in enumerate([5,4,2,3,1]+([0] if setting=='sim' else [])):
    expected=re.findall(r'[\d.]+',values[idx]);r=page.locator('#result-bars .result-row').nth(n)
    assert float(r.locator('.result-value').inner_text().strip('%'))==float(expected[0]),(key,idx)
    assert float(r.locator('.result-cost').inner_text())==float(expected[1]),(key,idx)
 # Short physical highlights must switch source and label together.
 page.locator('[data-highlight="thin"]').click()
 assert page.locator('#physical-highlight').get_attribute('src').endswith('thin-highlights.mp4')
 assert page.locator('#physical-highlight-caption').inner_text().startswith('Thin-hose')
 page.locator('[data-highlight="corrugated"]').click()
 # Chapter selection, before/after slider, and lazy interactive scenes.
 page.locator('#real-recordings > summary').click()
 page.locator('[data-real="g1"]').click();assert 'operator stopped' in page.locator('#real-caption').inner_text()
 page.locator('#real-range').fill('80');assert '20%' in page.locator('#real-top').get_attribute('style')
 page.locator('#dyn-three-host').scroll_into_view_if_needed();page.wait_for_function("document.querySelector('#dyn-case').options.length > 0",timeout=25000)
 page.locator('#mppi-three-host').scroll_into_view_if_needed();page.wait_for_function("document.querySelector('#mppi-info').textContent.length > 30",timeout=25000)
 page.locator('#mppi-next').click();assert page.locator('#mppi-step').input_value()=='1'
 page.locator('[data-mppi-phase="result"]').click()
 page.locator('#mppi-step').fill('13');page.wait_for_function("document.querySelector('#mppi-info').textContent.includes('Replay difference:')")
 assert 'not the outcome' in page.locator('#mppi-info').inner_text()
 page.locator('#mppi-step').fill('12');page.wait_for_function("!document.querySelector('#mppi-info').textContent.includes('Replay difference:')")
 page.locator('#copy-citation').click();page.wait_for_function("document.querySelector('#copy-status').textContent === 'Copied'",timeout=10000)
 page.locator('[data-collection=physical]').click();assert not page.locator('#overview-chapters').is_visible()
 assert page.locator('#video-clip option').count()==4
 page.locator('[data-collection=overview]').click();assert page.locator('#overview-chapters').is_visible()
 assert not page.locator('.video-picker').is_visible()
 page.locator('#overview-chapters > summary').click()
 page.locator('#overview-chapters button').filter(has_text='Probing').click()
 page.wait_for_function("document.querySelector('#supplemental-video').currentTime >= 15")
 page.locator('#supplemental-video').evaluate('(v)=>v.pause()')
 # Every imported supplemental clip must select its matching source and caption,
 # and deliver a decoded frame through the browser's video player.
 for clip in json.loads((root/'assets/data/supplemental.json').read_text())['clips']:
  page.locator(f'[data-collection={clip["collection"]}]').click()
  page.select_option('#video-clip',label=clip['label'])
  assert page.locator('#supplemental-video').get_attribute('src')==clip['src']
  assert page.locator('#supplemental-caption').inner_text()==clip['summary']
  assert page.locator('#clip-details').get_attribute('open') is None
  page.locator('#clip-details > summary').click()
  assert page.locator('#clip-provenance').inner_text()==clip['caption']
  if clip.get('high_resolution'):
   assert page.locator('#supplemental-download').is_visible()
   assert page.locator('#supplemental-download a').get_attribute('href')==clip['high_resolution']['src']
   assert (root/clip['high_resolution']['src']).stat().st_size==clip['high_resolution']['bytes']
   with page.expect_download(timeout=30000) as pending_download:
    page.locator('#supplemental-download a').click()
   downloaded=a.output/Path(clip['high_resolution']['src']).name
   pending_download.value.save_as(downloaded)
   assert hashlib.sha256(downloaded.read_bytes()).hexdigest()==clip['high_resolution']['sha256']
  else:
   assert not page.locator('#supplemental-download').is_visible()
  page.locator('#supplemental-video').evaluate('(v)=>{v.muted=true;v.load();}')
  page.wait_for_function("document.querySelector('#supplemental-video').readyState >= 1",timeout=30000)
  page.locator('#supplemental-video').evaluate('async(v)=>{v.currentTime=Math.min(v.duration*.5,12);await v.play();await new Promise(resolve=>v.requestVideoFrameCallback(resolve));v.pause();}')

 page.locator('#clip-details > summary').click()
 page.locator('#video').scroll_into_view_if_needed()
 page.screenshot(path=str(a.output/'video-desktop.png'))
 assert page.locator('#notes details[open]').count()==0
 for detail in page.locator('#notes details').all():
  detail.locator('summary').click();assert detail.locator('div').is_visible();detail.locator('summary').click()
 # Mobile navigation, goal selector, and overflow at several widths.
 for width in [390,768]:
  page.set_viewport_size({'width':width,'height':844});page.goto(a.url,wait_until='domcontentloaded');page.locator('#result-bars .result-row').first.wait_for()
  assert not page.evaluate('document.documentElement.scrollWidth > innerWidth'),width
  page.locator('.navbar-burger').click();assert page.locator('.navbar-burger').get_attribute('aria-expanded')=='true'
  page.locator('#mainNav a[href="#results"]').click();assert page.locator('.navbar-burger').get_attribute('aria-expanded')=='false'
  page.screenshot(path=str(a.output/f'results-{width}.png'))
  page.locator('[data-collection=planner]').click()
  page.select_option('#video-clip',label='AVBD · G7 · Routing episode')
  assert page.locator('#supplemental-download').is_visible()
  assert not page.evaluate('document.documentElement.scrollWidth > innerWidth'),width
  page.locator('#video').scroll_into_view_if_needed()
  page.screenshot(path=str(a.output/f'video-{width}.png'))
  page.locator('#notes').scroll_into_view_if_needed()
  page.screenshot(path=str(a.output/f'notes-{width}.png'))
 assert not errors,errors
 assert not failed,failed
 b.close()
report={'status':'passed','local_links':len(links.links),'result_views':8,'supplemental_clips':len(json.loads((root/'assets/data/supplemental.json').read_text())['clips']),'high_resolution_downloads':sum(bool(c.get('high_resolution')) for c in json.loads((root/'assets/data/supplemental.json').read_text())['clips']),'widths':[1440,768,390],'browser_errors':errors,'http_errors':failed}
(a.output/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
