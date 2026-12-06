(() => {
  'use strict';
  // Transcribed from Table III, December 2026 manuscript. [success %, final normalized cost].
  const methods = ['R-HDLO', 'FEM learned', 'PhysX learned', 'XPBD learned', 'AVBD learned', 'Direct AVBD'];
  const rows = {
    sim: {
      avg: [[81.3,.714],[25,15.284],[18.8,10.875],[16.7,23.186],[6.3,7.410],[20.8,11]],
      G1: [[83.3,1.054],[0,12.088],[0,6.136],[0,33.052],[0,10.220],[33.3,12.802]],
      G2: [[100,.143],[0,36.836],[33.3,11.240],[0,47.304],[0,6.330],[0,14.215]],
      G3: [[66.7,.870],[33.3,8.410],[0,20.794],[33.3,6.343],[0,4.148],[0,9.850]],
      G4: [[75,.790],[66.7,3.810],[41.7,5.230],[16.7,9.112],[25,8.940],[50,7.120]]
    },
    real: {
      avg: [[62.5,2.065],[50,10.590],[50,7.285],[0,33.755],[25,11.260]],
      G1: [[25,3.820],[0,15.330],[0,8.450],[0,29.110],[0,14.120]],
      G5: [[100,.310],[100,5.850],[100,6.120],[0,38.400],[50,8.400]]
    }
  };
  const names = {avg:'Average across goals',G1:'G1 · Four-peg routing',G2:'G2 · Three-peg weave',G3:'G3 · Figure-eight crossing',G4:'G4 · Looped peg winding',G5:'G5 · Physical three-peg route'};
  let setting='sim';
  const goal=document.querySelector('#result-goal');
  function draw(){
    const data=rows[setting][goal.value];
    document.querySelector('#result-bars').innerHTML=data.map((r,i)=>`<div class="result-row"><span>${methods[i]}</span><div class="result-track" aria-hidden="true"><div class="result-fill" style="width:${r[0]}%"></div></div><span class="result-value">${r[0].toFixed(1)}%</span><span class="result-cost">${r[1].toFixed(3)}</span></div>`).join('');
    document.querySelector('#result-context').textContent=setting==='sim'?'Four hose mechanics (S1–S4). Success requires the target geometry and all routing constraints to hold after release.':'Two physical hoses, 12 trials per learned model per goal. G1: 25% success for R-HDLO; G5: 100%. The average is 62.5%.';
  }
  function change(s){setting=s;document.querySelectorAll('[data-setting]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.setting===s));goal.innerHTML=Object.keys(rows[s]).map(k=>`<option value="${k}">${s==='real'&&k==='G1'?'G1 · Physical board routing':names[k]}</option>`).join('');draw();}
  document.querySelectorAll('[data-setting]').forEach(b=>b.addEventListener('click',()=>change(b.dataset.setting)));goal.addEventListener('change',draw);change('sim');
  const hero=document.querySelector('#hero-video'),toggle=document.querySelector('#hero-toggle');
  let wantsHero=!matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(!wantsHero){hero.autoplay=false;hero.pause();}
  function label(){toggle.textContent=hero.paused?'Play':'Pause';toggle.setAttribute('aria-label',`${hero.paused?'Play':'Pause'} hero video`);}
  toggle.addEventListener('click',()=>{wantsHero=hero.paused;if(wantsHero)hero.play().catch(()=>{});else hero.pause();});hero.addEventListener('play',label);hero.addEventListener('pause',label);label();
  new IntersectionObserver(es=>{if(es[0].isIntersecting&&wantsHero)hero.play().catch(()=>{});else hero.pause();}).observe(hero);
  document.querySelector('#copy-citation').addEventListener('click',async()=>{const status=document.querySelector('#copy-status');try{await navigator.clipboard.writeText(document.querySelector('#bibtex').textContent);status.textContent='Copied';}catch{status.textContent='Select the citation below to copy it.';}});
  const physical=document.querySelector('#physical-highlight');
  document.querySelectorAll('[data-highlight]').forEach(button=>button.addEventListener('click',()=>{
    const kind=button.dataset.highlight;
    physical.pause();physical.src=`assets/videos/supplemental/${kind}-highlights.mp4`;physical.poster=`assets/videos/supplemental/${kind}-highlights.jpg`;
    document.querySelectorAll('[data-highlight]').forEach(b=>{b.classList.toggle('active',b===button);b.setAttribute('aria-pressed',b===button);});
    document.querySelector('#physical-highlight-caption').textContent=(kind==='corrugated'?'Corrugated-hose':'Thin-hose')+' demonstration from the supplemental presentation. Left: reconstructed planning view. Right: physical camera footage. Edited playback from the supplied clip; this is a qualitative example.';
  }));
  document.querySelector('#real-recordings')?.addEventListener('toggle',event=>{if(!event.target.open)event.target.querySelectorAll('video').forEach(v=>v.pause());});
  const videos=[
    {title:'Research overview',collection:'overview',summary:'A captioned introduction to probing, prediction, and routing, with results from the paper.',src:'assets/videos/overview/r-hdlo-overview.mp4',poster:'assets/videos/overview/poster.jpg',caption:'A captioned overview assembled from existing recorded R-HDLO examples. Includes simulation, probing, physical routing, paper results, and an unsuccessful attempt. Playback changes and reconstruction labels are shown in the film.'},
    {title:'Physical routing',collection:'physical',summary:'Six probing interactions, then four routing moves. Physical footage beside a reconstruction from the run log.',src:'assets/videos/real/g2_run.mp4',poster:'assets/img/posters/g2_run.jpg',caption:'Recorded physical run: Hose 6, Goal 5. Left: Blender reconstruction from the run log. Right: synchronized overhead footage. Six probing interactions followed by four routing moves.'},
    {title:'Model predictions',collection:'physical',summary:'How refinement changes the model’s predictions, shown beside the observed physical outcome.',src:'assets/videos/real/g2_mind.mp4',poster:'assets/img/posters/g2_mind.jpg',caption:'The same physical run, showing predictions before and after latent refinement, then the planned forecast beside the observed outcome. Reconstructed visualization from an earlier recorded run.'},
    {title:'A difficult attempt',collection:'physical',summary:'An unsuccessful Goal 1 attempt, stopped by the operator after five moves. Some pegs remain unrouted.',src:'assets/videos/real/g1_run.mp4',poster:'assets/img/posters/g1_run.jpg',caption:'Hose 5, Goal 1: the operator stopped this attempt after five moves. Not all pegs were routed; this is not a successful trial. Reconstruction beside the physical camera recording.'}
  ];
  const host=document.querySelector('#supplemental-player');
  host.innerHTML=`
    <div class="video-collections" role="group" aria-label="Video collection">
      <button type="button" data-collection="overview" aria-pressed="true">Overview</button>
      <button type="button" data-collection="physical" aria-pressed="false">Robot recordings</button>
      <button type="button" data-collection="planner" aria-pressed="false" disabled>Planner renders</button>
    </div>
    <div class="video-picker" hidden><label for="video-clip">Choose a clip</label><select id="video-clip"></select></div>
    <video id="supplemental-video" controls playsinline preload="metadata" aria-labelledby="video-title" aria-describedby="supplemental-caption"></video>
    <div class="video-description">
      <div><p id="video-kind" class="video-kind"></p><h3 id="video-title"></h3><p id="supplemental-caption"></p></div>
      <p id="supplemental-download" hidden><a class="text-link" download></a></p>
    </div>
    <details id="overview-chapters" class="video-disclosure"><summary>Jump to a chapter</summary><div class="video-tabs" role="group" aria-label="Overview chapters"></div></details>
    <details id="clip-details" class="video-disclosure"><summary>About this clip</summary><p id="clip-provenance"></p></details>`;
  const video=host.querySelector('video'),picker=host.querySelector('#video-clip');
  const collections=host.querySelectorAll('[data-collection]');
  const remembered={overview:0,physical:1};
  let collection='overview';
  function select(i){
    const selected=videos[i];
    remembered[collection]=i;
    picker.value=String(i);
    const chapters=host.querySelector('#overview-chapters');
    chapters.hidden=selected.collection!=='overview';chapters.open=false;
    host.querySelector('#clip-details').open=false;
    video.pause();video.src=selected.src;video.poster=selected.poster;
    host.querySelector('#video-title').textContent=selected.label||selected.title;
    host.querySelector('#video-kind').textContent={overview:'Research film · 1 min 44 sec',physical:'Physical footage + reconstruction',planner:'Illustrative Blender render'}[selected.collection];
    host.querySelector('#supplemental-caption').textContent=selected.summary;
    host.querySelector('#clip-provenance').textContent=selected.caption;
    const download=host.querySelector('#supplemental-download'),link=download.querySelector('a');
    download.hidden=!selected.high_resolution;
    if(selected.high_resolution){
      const file=selected.high_resolution;
      link.href=file.src;link.download=file.src.split('/').pop();
      link.textContent=`Download 4K · ${(file.bytes/1e6).toFixed(1)} MB`;
      link.setAttribute('aria-label',`${selected.title}: ${link.textContent}`);
    }else{link.removeAttribute('href');}
  }
  function populate(){
    picker.replaceChildren();
    videos.forEach((v,i)=>{if(v.collection===collection){const option=document.createElement('option');option.value=i;option.textContent=v.label||v.title;picker.append(option);}});
    host.querySelector('.video-picker').hidden=collection==='overview';
  }
  collections.forEach(button=>button.addEventListener('click',()=>{
    collection=button.dataset.collection;
    collections.forEach(b=>b.setAttribute('aria-pressed',b===button));
    populate();select(remembered[collection]??Number(picker.value));
  }));
  picker.addEventListener('change',()=>select(Number(picker.value)));
  [[0,'Introduction'],[5,'Four simulators'],[15,'Probing'],[30,'Predictions'],[45,'Routing'],[81,'Paper results'],[89,'Difficult attempt']].forEach(([time,label])=>{
    const b=document.createElement('button');b.type='button';b.textContent=`${Math.floor(time/60)}:${String(time%60).padStart(2,'0')} ${label}`;
    b.addEventListener('click',()=>{video.currentTime=time;video.play().catch(()=>{});});host.querySelector('#overview-chapters .video-tabs').append(b);
  });
  populate();select(0);
  fetch('assets/data/supplemental.json').then(r=>r.ok?r.json():null).then(data=>{
    if(!data)return;
    videos.push(...data.clips);
    host.querySelector('[data-collection="planner"]').disabled=false;
    const current=remembered[collection];populate();picker.value=String(current);
  }).catch(()=>{});
})();
