// What the cursor does, and when. This function runs inside web pages, next to
// Playwright's own cursor element, so it uses only what a page has.
function attachCursor(cursor, document, win) {
  if (cursor.__pwCursor) return cursor.__pwCursor;
  const now = () => win.performance.now();
  let position = null;
  let working = false;        // a command is running
  let listeningUntil = 0;     // an agent waits for this page to change
  let movementEnds = 0;       // a click, a wag: it is played to its end
  let shownBefore = false;
  let breathed = 0;
  let timer = null;

  const show = state => {
    win.clearTimeout(timer);
    cursor.dataset.pwState = '';
    void cursor.offsetWidth;  // so the same movement can play twice in a row
    cursor.dataset.pwState = state;
  };
  const settle = () => {
    win.clearTimeout(timer);
    movementEnds = 0;
    const left = listeningUntil - now();
    if (working || left <= 0) return show(working ? 'work' : 'rest');
    // Listening is one breath, then stillness, then another breath. It may go on for hours.
    let pause = breathed + 9000 - now();
    if (pause <= 0 || cursor.dataset.pwState !== 'listen') {
      show('listen');
      breathed = now();
      pause = 9000;
    }
    timer = win.setTimeout(settle, Math.min(left, pause));
  };
  const play = (state, ms, next = settle) => {
    show(state);
    movementEnds = now() + ms;
    timer = win.setTimeout(next, ms);
  };
  const settleSoon = () => { if (now() >= movementEnds) settle(); };

  const announce = ({phase, kind, ok, ms} = {}) => {
    if (phase !== 'begin' && phase !== 'finish') return;
    const begins = phase === 'begin';
    if (kind === 'screenshot') {
      // Pictures of the page show the page, without the cursor.
      if (begins) shownBefore = cursor.style.visibility === 'visible';
      if (shownBefore) cursor.style.visibility = begins ? 'hidden' : 'visible';
      if (!begins && shownBefore) play('shine', 900);
    } else if (kind === 'listen') {
      listeningUntil = begins ? now() + ms : 0;
      if (!begins) return play('heard', 950);
      settleSoon();
    } else if (begins) {
      if (now() < listeningUntil) return;
      working = true;
      settleSoon();
    } else {
      working = false;
      if (ok === false) play('error', 900);
      else if (now() >= listeningUntil) settleSoon();
    }
  };

  // Playwright moves the element itself, in 0.4 seconds, right before it acts.
  const pointer = (x, y, method = '') => {
    const lean = position ? ((x - position.x) - (y - position.y)) * 0.05 : 0;
    position = {x, y};
    cursor.style.setProperty('--pw-lean', Math.max(-16, Math.min(16, lean)).toFixed(1) + 'deg');
    const arrive = () => /click|tap|check|down/i.test(method) ? play('click', 800) : play('shine', 900);
    Math.abs(lean) > 0.5 ? play('glide', 380, arrive) : arrive();
  };

  const onCommand = event => announce(event.detail || {});
  win.addEventListener('pw-cursor', onCommand);
  const controller = {
    announce,
    pointer,
    state: () => ({state: cursor.dataset.pwState, visible: cursor.style.visibility === 'visible', position}),
    dispose() {
      win.clearTimeout(timer);
      win.removeEventListener('pw-cursor', onCommand);
    },
  };
  cursor.__pwCursor = controller;
  return controller;
}

module.exports = {attachCursor};
