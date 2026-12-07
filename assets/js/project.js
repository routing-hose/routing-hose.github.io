(() => {
  'use strict';
  const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
  const smallScreen=matchMedia('(max-width: 600px)');
  const hero=document.querySelector('#hero-film');
  const toggle=document.querySelector('#hero-toggle');
  let heroWanted=!reducedMotion.matches;
  function sourceFor(video){return smallScreen.matches&&video.dataset.mobileSrc?video.dataset.mobileSrc:video.dataset.src;}
  function posterFor(video){return smallScreen.matches&&video.dataset.mobilePoster?video.dataset.mobilePoster:video.dataset.desktopPoster;}
  function load(video){if(!video.getAttribute('src')){video.preload='metadata';video.src=sourceFor(video);}}
  function updateHeroButton(){toggle.textContent=hero.paused?'Play motion':'Pause motion';toggle.setAttribute('aria-label',`${hero.paused?'Play':'Pause'} background video`);}
  toggle.addEventListener('click',()=>{heroWanted=hero.paused;if(heroWanted){load(hero);hero.play().catch(updateHeroButton);}else hero.pause();});
  hero.addEventListener('play',updateHeroButton);hero.addEventListener('pause',updateHeroButton);
  new IntersectionObserver(entries=>{if(entries[0].isIntersecting&&heroWanted){load(hero);hero.play().catch(updateHeroButton);}else hero.pause();},{threshold:.05}).observe(hero);
  reducedMotion.addEventListener('change',event=>{if(event.matches){heroWanted=false;hero.pause();}});
  const demos=[...document.querySelectorAll('.demo-video')];
  const loader=new IntersectionObserver(entries=>{entries.forEach(entry=>{if(entry.isIntersecting){load(entry.target);loader.unobserve(entry.target);}});},{rootMargin:'250px'});
  const pauser=new IntersectionObserver(entries=>entries.forEach(entry=>{if(!entry.isIntersecting)entry.target.pause();}));
  demos.forEach(video=>{loader.observe(video);pauser.observe(video);video.addEventListener('play',()=>demos.forEach(other=>{if(other!==video)other.pause();}));});
  const rollout=document.querySelector('#rollout-video');
  rollout.poster=posterFor(rollout);
  smallScreen.addEventListener('change',()=>{
    if(!rollout.dataset.mobileSrc)return;
    rollout.poster=posterFor(rollout);
    if(!rollout.getAttribute('src'))return;
    const time=rollout.currentTime,playing=!rollout.paused;
    rollout.pause();rollout.src=sourceFor(rollout);
    rollout.addEventListener('loadedmetadata',()=>{rollout.currentTime=Math.min(time,rollout.duration);if(playing)rollout.play().catch(()=>{});},{once:true});
  });
  const choices=[...document.querySelectorAll('[data-demo]')];
  choices.forEach(button=>button.disabled=true);
  fetch('assets/data/rollout-choices.json').then(response=>{if(!response.ok)throw new Error('Missing rollout choices');return response.json();}).then(clips=>{
    const byId=new Map(clips.map(clip=>[clip.id,clip]));
    choices.forEach(button=>{
      button.disabled=false;
      button.addEventListener('click',()=>{
        const clip=byId.get(button.dataset.demo);
        rollout.pause();rollout.preload='metadata';rollout.dataset.src=clip.src;rollout.dataset.mobileSrc=clip.mobile_src||'';rollout.dataset.mobilePoster=clip.mobile_poster||'';rollout.dataset.desktopPoster=clip.poster;rollout.poster=posterFor(rollout);rollout.src=sourceFor(rollout);
        document.querySelector('#rollout-title').textContent=clip.title;
        document.querySelector('#rollout-caption').textContent=clip.caption;
        document.querySelector('#rollout-source').textContent=clip.source;
        document.querySelector('#rollout-download').href=clip.src;
        document.querySelector('#rollout-frame').classList.toggle('paired',clip.kind==='physical');
        document.querySelector('#paired-headings').hidden=clip.kind!=='physical';
        document.querySelector('#forecast-legend').hidden=clip.kind!=='physical';
        choices.forEach(choice=>choice.setAttribute('aria-pressed',choice===button));
      });
    });
  }).catch(()=>{document.querySelector('#rollout-source').textContent+=' Other video choices are temporarily unavailable.';});
  document.querySelector('#copy-citation').addEventListener('click',async()=>{
    const status=document.querySelector('#copy-status');
    try{await navigator.clipboard.writeText(document.querySelector('#bibtex').textContent);status.textContent='Copied';}catch{status.textContent='Select the citation below to copy it.';}
  });
})();
