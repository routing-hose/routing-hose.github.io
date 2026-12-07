#!/usr/bin/env python3
"""Check the concise research page, paper results, six rollout choices, and accessible controls."""
import argparse,csv,hashlib,json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--url',default='http://localhost:8766');p.add_argument('--browser',default='/usr/bin/google-chrome');p.add_argument('--output',type=Path,default=Path('/tmp/rhdlo-site-check'));a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[1]
class Links(HTMLParser):
 def __init__(self):super().__init__();self.ids=set();self.links=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if 'id' in d:
   assert d['id'] not in self.ids,('duplicate ID',d['id']);self.ids.add(d['id'])
  for k in ['href','src','poster','data-src','data-mobile-src','data-mobile-poster','data-desktop-poster']:
   if k in d:self.links.append(d[k])
links=Links();links.feed((root/'index.html').read_text())
for link in links.links:
 u=urlsplit(link)
 if u.scheme or u.netloc:continue
 if not u.path:assert not u.fragment or u.fragment in links.ids,link
 else:assert (root/unquote(u.path)).is_file(),link
paper=json.loads((root/'assets/data/paper-provenance.json').read_text())
assert hashlib.sha256((root/paper['published_path']).read_bytes()).hexdigest()==paper['sha256']
manifest=json.loads((root/'assets/data/selected-media.json').read_text())
for clip in manifest['clips']:
 path=root/clip.get('output',clip.get('source',''))
 assert hashlib.sha256(path.read_bytes()).hexdigest()==clip.get('sha256',clip.get('source_sha256')),path
 if clip.get('mobile'):
   path=root/clip['mobile']['output'];assert hashlib.sha256(path.read_bytes()).hexdigest()==clip['mobile']['sha256']
clips=json.loads((root/'assets/data/rollout-choices.json').read_text())
for clip in clips:
 for key in ['src','poster','mobile_src','mobile_poster']:
  if key in clip:assert (root/clip[key]).is_file(),clip[key]
story=json.loads((root/'assets/data/story-media.json').read_text())
for clip in story['clips']:
 assert hashlib.sha256((root/clip['asset']).read_bytes()).hexdigest()==clip['sha256']
 assert (root/clip['poster']).is_file()
 if clip.get('mobile'):
  assert hashlib.sha256((root/clip['mobile']['asset']).read_bytes()).hexdigest()==clip['mobile']['sha256']
  assert (root/clip['mobile']['poster']).is_file()
simulators=json.loads((root/'assets/data/simulator-media.json').read_text())
for clip in simulators['clips']:
 assert hashlib.sha256((root/clip['asset']).read_bytes()).hexdigest()==clip['sha256']
 assert hashlib.sha256((root/clip['trajectory']).read_bytes()).hexdigest()==clip['trajectory_sha256']
 assert (root/clip['poster']).is_file()
 assert hashlib.sha256((root/clip['yam_tracks']).read_bytes()).hexdigest()==clip['yam_sha256']
slide=json.loads((root/'assets/data/thin-highlights-slides.json').read_text())
assert hashlib.sha256((root/slide['asset']).read_bytes()).hexdigest()==slide['sha256']
results=json.loads((root/'assets/data/paper-results.json').read_text())
routing=list(csv.DictReader((root/'assets/data/routing-results.csv').open()))
lookup={(r['setting'],r['goal'],r['method']):r for r in routing}
errors=[];failed=[];decoded=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=a.browser,headless=True,args=['--no-sandbox'])
 ctx=b.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],reduced_motion='reduce')
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:failed.append(f'{r.status} {r.url}') if r.status>=400 else None)
 page.goto(a.url,wait_until='networkidle')
 assert page.locator('h1').count()==1
 assert page.locator('#real [data-demo]').count()==2
 assert page.locator('#simulation [data-demo]').count()==4
 assert page.locator('video').count()==9 # Hero, four simulator examples, three method clips, and rollout player.
 assert page.locator('#method').evaluate('(e)=>Boolean(e.compareDocumentPosition(document.querySelector("#results")) & Node.DOCUMENT_POSITION_FOLLOWING)')
 assert page.locator('.affiliation-logos img').count()==3
 page.locator('.affiliation-logos').scroll_into_view_if_needed()
 for logo in page.locator('.affiliation-logos img').all():
  logo.evaluate('(i)=>i.decode()');assert logo.evaluate('(i)=>i.naturalWidth>0')
 page.locator('#top').scroll_into_view_if_needed()
 assert page.locator('#hero-film').get_attribute('src') is None
 assert page.locator('#hero-film').evaluate('(v)=>v.paused')
 assert page.locator('details[open]').count()==0
 assert '81.3' in page.locator('#abstract').inner_text()
 assert '62.5' in page.locator('#abstract').inner_text()
 assert '1.07' in page.locator('#abstract').inner_text()
 page.screenshot(path=str(a.output/'desktop.png'))
 # Exercise the background's explicit play/pause even with reduced motion.
 page.locator('#hero-toggle').click();page.wait_for_function("!document.querySelector('#hero-film').paused")
 page.locator('#hero-toggle').click();assert page.locator('#hero-film').evaluate('(v)=>v.paused')
 # Compare every chart/table cell to the manuscript transcriptions.
 for setting in ['simulation','physical']:
  for row in page.locator(f'.success-chart[data-setting="{setting}"] .chart-row').all():
   expected=lookup[(setting,'average',row.get_attribute('data-method'))]
   assert float(row.get_attribute('data-value'))==float(expected['success_percent'])
   assert row.locator('strong').inner_text()==f"{float(expected['success_percent']):.1f}%"
 methods=['R-HDLO multi-physics','FEM learned','PhysX learned','XPBD learned','AVBD learned','Direct AVBD reference']
 for row in page.locator('#routing-table tbody tr').all():
  label=row.locator('th').text_content().split();setting='simulation' if label[0]=='Sim.' else 'physical';goal='average' if label[1]=='avg.' else label[1]
  for method,cell in zip(methods,row.locator('td').all()):
   expected=lookup.get((setting,goal,method))
   assert cell.text_content()==(f"{float(expected['success_percent']):.1f}% / {expected['mean_final_normalized_routing_cost']}" if expected else 'N/A')
 for expected,row in zip(results['prediction'],page.locator('#prediction-table tbody tr').all()):
  assert row.locator('th').text_content()==expected[0]
  assert row.locator('td').all_text_contents()==[f'{expected[i]:.3f} ± {expected[i+1]:.3f}' for i in [1,3,5]]
 for expected,row in zip(results['physical_adaptation'],page.locator('#adaptation-table tbody tr').all()):
  assert row.locator('th').inner_text()==expected[0]
  assert float(row.locator('td').inner_text())==expected[1]
 for detail in page.locator('.result-details').all():
  detail.locator('summary').focus();page.keyboard.press('Enter');assert detail.locator('table').is_visible();detail.locator('summary').click()
 # Native simulator panel: shared play/pause/seek and visibility pause.
 page.locator('#simulators').scroll_into_view_if_needed()
 page.wait_for_function("[...document.querySelectorAll('.simulation-example')].every(v=>v.readyState>=1)")
 assert page.locator('.simulation-example').count()==4
 assert page.locator('.simulation-example').evaluate_all('(videos)=>videos.every(v=>v.videoWidth===1920 && v.videoHeight===1440 && Math.abs(v.duration-9)<.05 && v.paused)')
 page.locator('#simulator-toggle').click()
 page.wait_for_function("[...document.querySelectorAll('.simulation-example')].every(v=>!v.paused && v.currentTime>.5)")
 times=page.locator('.simulation-example').evaluate_all('(videos)=>videos.map(v=>v.currentTime)')
 assert max(times)-min(times)<.3,times
 page.locator('#simulator-toggle').click()
 assert page.locator('.simulation-example').evaluate_all('(videos)=>videos.every(v=>v.paused)')
 page.locator('#simulator-seek').evaluate('(s)=>{s.value=4.5;s.dispatchEvent(new Event("input",{bubbles:true}));}')
 page.wait_for_function("[...document.querySelectorAll('.simulation-example')].every(v=>!v.seeking && v.readyState>=2 && Math.abs(v.currentTime-4.5)<.1)")
 page.locator('#simulators').screenshot(path=str(a.output/'simulators-desktop.png'))
 page.locator('#simulator-toggle').click()
 page.locator('#resources').scroll_into_view_if_needed()
 page.wait_for_function("[...document.querySelectorAll('.simulation-example')].every(v=>v.paused)")
 # Each method clip must decode and seek, with only the selected clip playing.
 method_decoded=[]
 for method in page.locator('.story-video').all():
  method.scroll_into_view_if_needed();page.wait_for_function('(id)=>document.getElementById(id).readyState>=1',arg=method.get_attribute('id'))
  method.evaluate('async(v)=>{v.currentTime=v.duration*.5;await v.play();await new Promise(r=>v.requestVideoFrameCallback(r));v.pause();}')
  assert method.evaluate('(v)=>v.videoWidth>0 && Math.abs(v.currentTime-v.duration*.5)<1')
  method_decoded.append(method.get_attribute('id'))
 video=page.locator('#rollout-video')
 for clip in clips:
  page.locator(f'[data-demo="{clip["id"]}"]').click()
  assert video.get_attribute('src')==clip['src']
  assert page.locator('[data-demo][aria-pressed=true]').count()==1
  assert page.locator('#rollout-title').inner_text()==clip['title']
  assert page.locator('#rollout-caption').inner_text()==clip['caption']
  assert page.locator('#paired-headings').is_visible()==(clip['kind']=='physical')
  assert page.locator('#forecast-legend').is_visible()==(clip['kind']=='physical')
  assert page.locator('#rollout-download').get_attribute('href')==clip['src']
  video.scroll_into_view_if_needed()
  page.wait_for_function("document.querySelector('#rollout-video').readyState>=1",timeout=30000)
  for fraction in [.05,.95]:
   video.evaluate('async(v,f)=>{v.currentTime=v.duration*f;await v.play();await new Promise(resolve=>v.requestVideoFrameCallback(resolve));v.pause();}',fraction)
  ratio=video.evaluate('(v)=>v.videoWidth/v.videoHeight')
  assert abs(ratio-(32/9 if clip['kind']=='physical' else 16/9))<.01
  assert video.evaluate('(v)=>Math.abs(v.currentTime-v.duration*.95)<1'),clip['id']
  decoded.append(clip['id'])
  assert page.locator('#rollout-modes').is_visible()==(clip['kind']=='physical')
  if clip.get('full'):
   page.locator('[data-mode=full]').click();video.scroll_into_view_if_needed();page.wait_for_function("document.querySelector('#rollout-video').readyState>=1")
   assert video.get_attribute('src')==clip['full']['src']
   assert page.locator('#rollout-caption').inner_text()==clip['full']['caption']
   video.evaluate('async(v)=>{v.currentTime=v.duration*.95;await v.play();await new Promise(r=>v.requestVideoFrameCallback(r));v.pause();}')
   assert video.evaluate('(v)=>Math.abs(v.currentTime-v.duration*.95)<1')
   assert page.locator('#rollout-chapters').is_visible()==bool(clip['full'].get('chapters'))
   if clip['full'].get('chapters'):
    page.locator('[data-chapter]').nth(2).click();page.wait_for_function("Math.abs(document.querySelector('#rollout-video').currentTime-34.2)<1");video.evaluate('(v)=>v.pause()')
   page.locator('[data-mode=highlights]').click();video.scroll_into_view_if_needed();page.wait_for_function("document.querySelector('#rollout-video').readyState>=1")
 video.evaluate('(v)=>v.play()');page.locator('#resources').scroll_into_view_if_needed();page.wait_for_function("document.querySelector('#rollout-video').paused")
 page.locator('.citation summary').click();page.locator('#copy-citation').click();page.wait_for_function("document.querySelector('#copy-status').textContent==='Copied'")
 assert 'Routing Hoses and Tubing' in page.evaluate('navigator.clipboard.readText()')
 page.locator('.citation summary').click()
 for width in [1440,768,390,320]:
  page.set_viewport_size({'width':width,'height':1000 if width==1440 else 844})
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),width
  page.locator('[data-demo="real-thin"]').click()
  expected=clips[0]['mobile_src'] if width<=600 else clips[0]['src']
  assert video.get_attribute('src')==expected
  video.scroll_into_view_if_needed()
  page.wait_for_function("document.querySelector('#rollout-video').readyState>=1",timeout=30000)
  if width==390:
   video.evaluate('async(v)=>{v.currentTime=7;await v.play();await new Promise(resolve=>v.requestVideoFrameCallback(resolve));v.pause();}')
   assert video.evaluate('(v)=>v.videoWidth===720 && v.videoHeight===810')
   # Resize back and forth preserves the movie's position and paused state.
   page.set_viewport_size({'width':900,'height':844});page.wait_for_function("document.querySelector('#rollout-video').getAttribute('src').endsWith('story/thin-highlights.mp4')");page.wait_for_function("document.querySelector('#rollout-video').readyState>=1 && Math.abs(document.querySelector('#rollout-video').currentTime-7)<1")
   assert video.get_attribute('src')==clips[0]['src']
   page.set_viewport_size({'width':390,'height':844});page.wait_for_function("document.querySelector('#rollout-video').getAttribute('src').endsWith('story/thin-highlights-mobile.mp4')");page.wait_for_function("document.querySelector('#rollout-video').readyState>=1 && Math.abs(document.querySelector('#rollout-video').currentTime-7)<1")
   assert video.evaluate('(v)=>v.paused')
   page.locator('[data-demo="real-corrugated"]').click();assert video.get_attribute('src')==clips[1]['mobile_src']
   video.scroll_into_view_if_needed()
   page.wait_for_function("document.querySelector('#rollout-video').readyState>=1",timeout=30000)
   video.evaluate('async(v)=>{v.currentTime=24;await v.play();await new Promise(resolve=>v.requestVideoFrameCallback(resolve));v.pause();}')
   page.locator('[data-mode=full]').click();video.scroll_into_view_if_needed();page.wait_for_function("document.querySelector('#rollout-video').readyState>=1")
   assert video.get_attribute('src')==clips[1]['full']['mobile_src']
   video.evaluate('async(v)=>{v.currentTime=16;await v.play();await new Promise(r=>v.requestVideoFrameCallback(r));v.pause();}')
   assert video.evaluate('(v)=>v.videoWidth===720 && v.videoHeight===810')
  for selector,name in [('.credits','logos'),('#results','results'),('.rollout-browser','rollout'),('.prediction-results','prediction'),('#setup','setup'),('#learn','learn'),('#adapt','adapt'),('#plan','plan')]:
   page.locator(selector).evaluate('(e)=>window.scrollTo(0,e.getBoundingClientRect().top+scrollY-15)')
   if name=='learn':
    page.wait_for_function("[...document.querySelectorAll('.simulation-example')].every(v=>v.readyState>=2 && !v.seeking)")
    page.wait_for_timeout(500) # Allow offscreen video surfaces to return to the compositor.
   page.screenshot(path=str(a.output/f'{name}-{width}.png'))
  for detail in page.locator('.result-details').all():
   detail.locator('summary').click();assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),width;detail.locator('summary').click()
 # Normal-motion mode starts the hero; a manual pause survives scrolling away/back.
 page.emulate_media(reduced_motion='no-preference');page.goto(a.url,wait_until='domcontentloaded')
 page.wait_for_function("!document.querySelector('#hero-film').paused",timeout=30000)
 page.locator('#hero-toggle').click();page.locator('#real').scroll_into_view_if_needed();page.locator('#top').scroll_into_view_if_needed()
 assert page.locator('#hero-film').evaluate('(v)=>v.paused')
 assert not errors,errors
 assert not failed,failed
 b.close()
report={'status':'passed','url':a.url,'local_links':len(links.links),'demo_videos_decoded':decoded,'method_videos_decoded':method_decoded,'full_physical_views':'passed','routing_chapter_seek':'passed','native_simulator_controls':'passed','native_simulator_checksums':4,'story_media_checksums':9,'manifest_checksums':len(manifest['clips'])+2,'affiliation_logos':3,'routing_data_rows':len(routing),'prediction_models':5,'adaptation_methods':4,'responsive_video_variants':'passed','widths':[1440,768,390,320],'keyboard_disclosures':'passed','clipboard':'passed','reduced_motion':'passed','visibility_pause':'passed','browser_errors':errors,'http_errors':failed}
(a.output/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
