/** Opens the game in the page. Nothing of it is loaded before somebody wants to play. On a small screen it takes the whole window; the bar above it, Escape and the back key lead out again. */
(() => {
  const stage = document.querySelector('.stage'); if (!stage) return;
  const door = stage.querySelector('.open'), bar = stage.querySelector('.bar'), wider = stage.querySelector('.wider'), small = matchMedia('(max-width: 900px), (max-height: 819px)');
  let frame = null, mine = false;
  const fill = (on) => { document.documentElement.classList.toggle('playing', on); if (wider) wider.textContent = on ? 'Back into the window' : 'Fill the window'; };
  const close = () => { if (!frame) return; frame.remove(); frame = null; stage.classList.remove('on'); fill(false); door.focus({ preventScroll: true }); };
  const leave = () => { if (mine) history.back(); else close(); };
  const open = () => {
    if (frame) return;
    frame = document.createElement('iframe'); frame.title = stage.dataset.title; frame.allow = 'autoplay; fullscreen'; frame.allowFullscreen = true;
    frame.addEventListener('load', () => frame?.contentWindow?.focus()); frame.src = 'play/index.html';
    stage.append(frame); stage.classList.add('on'); fill(small.matches); if (!small.matches) stage.scrollIntoView({ block: 'center' }); history.pushState({ play: 1 }, ''); mine = true;
  };
  door.addEventListener('click', (e) => { e.preventDefault(); open(); });
  bar.querySelector('.leave').addEventListener('click', leave);
  wider?.addEventListener('click', () => { fill(!document.documentElement.classList.contains('playing')); frame?.contentWindow?.focus(); });
  addEventListener('popstate', () => { mine = false; close(); });
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && frame) leave(); });
  // everything a game keeps lies in one drawer of this browser
  const gone = document.querySelector('.forget'); let sure = false;
  gone?.addEventListener('click', () => {
    if (!sure) { sure = true; gone.textContent = 'Really? Press again'; setTimeout(() => { if (sure) { sure = false; gone.textContent = gone.dataset.text; } }, 5000); return; }
    sure = false; let done = true; if (frame) leave(); try { localStorage.removeItem(gone.dataset.drawer); } catch { done = false; } gone.textContent = done ? 'Deleted' : 'This browser does not let me';
  });
})();
