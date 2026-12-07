(() => {
  'use strict';
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const smallScreen = matchMedia('(max-width: 600px)');
  const hero = document.querySelector('#hero-film');
  const toggle = document.querySelector('#hero-toggle');
  let heroWanted = !reducedMotion.matches;
  const sourceFor = video => smallScreen.matches && video.dataset.mobileSrc ? video.dataset.mobileSrc : video.dataset.src;
  const posterFor = video => smallScreen.matches && video.dataset.mobilePoster ? video.dataset.mobilePoster : video.dataset.desktopPoster;
  function load(video) {
    if (!video.getAttribute('src')) { video.preload = 'metadata'; video.src = sourceFor(video); }
  }
  function updateHeroButton() {
    toggle.textContent = hero.paused ? 'Play motion' : 'Pause motion';
    toggle.setAttribute('aria-label', `${hero.paused ? 'Play' : 'Pause'} background video`);
  }
  toggle.addEventListener('click', () => {
    heroWanted = hero.paused;
    if (heroWanted) { load(hero); hero.play().catch(updateHeroButton); } else hero.pause();
  });
  hero.addEventListener('play', updateHeroButton);
  hero.addEventListener('pause', updateHeroButton);
  new IntersectionObserver(entries => {
    if (entries[0].isIntersecting && heroWanted) { load(hero); hero.play().catch(updateHeroButton); } else hero.pause();
  }, {threshold: .05}).observe(hero);
  reducedMotion.addEventListener('change', event => { if (event.matches) { heroWanted = false; hero.pause(); } });

  const demos = [...document.querySelectorAll('.demo-video')];
  const loader = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) { load(entry.target); loader.unobserve(entry.target); }
  }), {rootMargin: '250px'});
  const pauser = new IntersectionObserver(entries => entries.forEach(entry => { if (!entry.isIntersecting) entry.target.pause(); }));
  demos.forEach(video => {
    loader.observe(video); pauser.observe(video);
    video.addEventListener('play', () => demos.forEach(other => { if (other !== video) other.pause(); }));
  });

  const rollout = document.querySelector('#rollout-video');
  const choices = [...document.querySelectorAll('[data-demo]')];
  const modes = [...document.querySelectorAll('[data-mode]')];
  const chapterList = document.querySelector('#rollout-chapters');
  let selectedClip, selectedMode = 'highlights', pendingRestore;
  rollout.poster = posterFor(rollout);
  function cancelRestore() { if (pendingRestore) pendingRestore.abort(); }
  function changeSource(time = 0, playing = false) {
    cancelRestore(); pendingRestore = new AbortController();
    rollout.pause(); rollout.preload = 'metadata'; rollout.poster = posterFor(rollout);
    rollout.addEventListener('loadedmetadata', () => {
      if (time) rollout.currentTime = Math.min(time, rollout.duration);
      if (playing) rollout.play().catch(() => {});
    }, {once: true, signal: pendingRestore.signal});
    rollout.src = sourceFor(rollout);
  }
  smallScreen.addEventListener('change', () => {
    if (!rollout.dataset.mobileSrc) return;
    rollout.poster = posterFor(rollout);
    if (rollout.getAttribute('src')) changeSource(rollout.currentTime, !rollout.paused);
  });
  function showClip() {
    const clip = selectedClip;
    const version = selectedMode === 'full' && clip.full ? clip.full : clip;
    rollout.dataset.src = version.src;
    rollout.dataset.mobileSrc = version.mobile_src || '';
    rollout.dataset.mobilePoster = version.mobile_poster || '';
    rollout.dataset.desktopPoster = version.poster;
    changeSource();
    document.querySelector('#rollout-title').textContent = clip.title;
    document.querySelector('#rollout-caption').textContent = version.caption;
    document.querySelector('#rollout-source').textContent = clip.source;
    document.querySelector('#rollout-download').href = version.src;
    document.querySelector('#rollout-frame').classList.toggle('paired', clip.kind === 'physical');
    document.querySelector('#paired-headings').hidden = clip.kind !== 'physical';
    document.querySelector('#forecast-legend').hidden = clip.kind !== 'physical';
    document.querySelector('#rollout-modes').hidden = !clip.full;
    choices.forEach(button => button.setAttribute('aria-pressed', button.dataset.demo === clip.id));
    modes.forEach(button => button.setAttribute('aria-pressed', button.dataset.mode === selectedMode));
    chapterList.replaceChildren(); chapterList.hidden = !version.chapters?.length;
    if (version.chapters?.length) {
      const label = document.createElement('span'); label.textContent = 'Jump to a decision'; chapterList.append(label);
      version.chapters.forEach(chapter => {
        const button = document.createElement('button'); button.type = 'button'; button.textContent = chapter.label;
        button.dataset.chapter = chapter.time;
        button.addEventListener('click', () => {
          const seek = () => { rollout.currentTime = chapter.time; rollout.play().catch(() => {}); };
          if (rollout.readyState >= 1) seek(); else rollout.addEventListener('loadedmetadata', seek, {once:true, signal:pendingRestore.signal});
        });
        chapterList.append(button);
      });
    }
  }
  choices.forEach(button => button.disabled = true); modes.forEach(button => button.disabled = true);
  fetch('assets/data/rollout-choices.json').then(response => {
    if (!response.ok) throw new Error('Missing rollout choices');
    return response.json();
  }).then(clips => {
    const byId = new Map(clips.map(clip => [clip.id, clip])); selectedClip = clips[0];
    choices.forEach(button => {
      button.disabled = false;
      button.addEventListener('click', () => { selectedClip = byId.get(button.dataset.demo); selectedMode = 'highlights'; showClip(); });
    });
    modes.forEach(button => {
      button.disabled = false;
      button.addEventListener('click', () => { selectedMode = button.dataset.mode; showClip(); });
    });
  }).catch(() => { document.querySelector('#rollout-source').textContent += ' Other video choices are temporarily unavailable.'; });
  document.querySelector('#copy-citation').addEventListener('click', async () => {
    const status = document.querySelector('#copy-status');
    try { await navigator.clipboard.writeText(document.querySelector('#bibtex').textContent); status.textContent = 'Copied'; }
    catch { status.textContent = 'Select the citation below to copy it.'; }
  });
})();
