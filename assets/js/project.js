(() => {
  'use strict';
  const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
  const hero=document.querySelector('#hero-film');
  const toggle=document.querySelector('#hero-toggle');
  let heroWanted=!reducedMotion.matches;
  function load(video){if(!video.getAttribute('src')){video.src=video.dataset.src;}}
  function updateHeroButton(){toggle.textContent=hero.paused?'Play motion':'Pause motion';toggle.setAttribute('aria-label',`${hero.paused?'Play':'Pause'} background video`);}
  toggle.addEventListener('click',()=>{heroWanted=hero.paused;if(heroWanted){load(hero);hero.play().catch(updateHeroButton);}else hero.pause();});
  hero.addEventListener('play',updateHeroButton);hero.addEventListener('pause',updateHeroButton);
  new IntersectionObserver(entries=>{if(entries[0].isIntersecting&&heroWanted){load(hero);hero.play().catch(updateHeroButton);}else hero.pause();},{threshold:.05}).observe(hero);
  reducedMotion.addEventListener('change',event=>{if(event.matches){heroWanted=false;hero.pause();}});
  const demos=[...document.querySelectorAll('.demo-video')];
  const loader=new IntersectionObserver(entries=>{entries.forEach(entry=>{if(entry.isIntersecting){load(entry.target);loader.unobserve(entry.target);}});},{rootMargin:'250px'});
  const pauser=new IntersectionObserver(entries=>entries.forEach(entry=>{if(!entry.isIntersecting)entry.target.pause();}));
  demos.forEach(video=>{loader.observe(video);pauser.observe(video);video.addEventListener('play',()=>demos.forEach(other=>{if(other!==video)other.pause();}));});
  document.querySelector('#copy-citation').addEventListener('click',async()=>{
    const status=document.querySelector('#copy-status');
    try{await navigator.clipboard.writeText(document.querySelector('#bibtex').textContent);status.textContent='Copied';}catch{status.textContent='Select the citation below to copy it.';}
  });
})();
