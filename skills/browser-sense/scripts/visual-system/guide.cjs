// The light around a page that an agent controls, and the box where the person writes to it.
// `attachGuide` runs inside web pages, in a JavaScript world of its own. A page can see that
// something is there. It cannot read what is typed, write a message or press Send.
const {shape, createCursor} = require('./cursor.cjs');

const CSS = `
:host{all:initial}
*{box-sizing:border-box;margin:0;padding:0;border:0;background:none;color:inherit;font:inherit;text-align:left}
.light,.flare{position:absolute;inset:0}
.light{box-shadow:inset 0 0 3px 1px rgb(255 178 38/.95),inset 0 0 12px 1px rgb(255 170 28/.5),inset 12px 12px 44px -10px rgb(255 226 128/.8),inset -12px -12px 44px -10px rgb(255 138 0/.62);animation:in .9s ease-out both;transition:opacity 1.2s}
.away .light{opacity:.45}
.flare{box-shadow:inset 0 0 6px 2px rgb(255 236 170/.95),inset 0 0 34px 4px rgb(255 196 64/.75),inset 0 0 96px 0 rgb(255 178 38/.5);opacity:0}
.flare.on{animation:flare 1.15s ease-out}
.box{position:absolute;left:0;right:0;bottom:0;margin:0 auto;width:min(420px,100% - 24px);display:flex;flex-direction:column;align-items:center;font:500 14px/1.45 system-ui,-apple-system,sans-serif;color:#fff;-webkit-font-smoothing:antialiased;direction:ltr;animation:in .6s ease-out .3s both}
.talk{list-style:none;width:100%;display:flex;flex-direction:column;gap:6px;padding-bottom:10px}
.talk li{max-width:86%;padding:9px 13px;border-radius:16px;overflow-wrap:anywhere;white-space:pre-wrap;box-shadow:0 0 0 1px rgb(255 255 255/.1),0 6px 22px rgb(0 0 0/.24);animation:rise .32s cubic-bezier(.2,.8,.3,1) both}
.talk .person{align-self:flex-end;background:#111214;border-bottom-right-radius:5px}
.talk .agent{align-self:flex-start;background:#ffd95a;color:#111214;border-bottom-left-radius:5px}
.talk .person span{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden}
.talk small{display:block;font-size:11.5px;line-height:1.5;opacity:.66}
.talk .leaves{animation:leave .45s ease-in both}
.card{width:100%;margin-bottom:14px;padding:6px 6px 0 16px;border-radius:18px;background:#111214;box-shadow:0 0 0 1px rgb(255 255 255/.1),0 5px 26px rgb(74 34 0/.26),0 0 30px rgb(255 176 32/.3);display:none;pointer-events:auto}
.open .card,.intro .card{display:block;animation:rise .26s cubic-bezier(.2,.8,.3,1)}
.melts .card{display:block;position:absolute;bottom:0;transform-origin:50% 100%;pointer-events:none;animation:melt .28s cubic-bezier(.5,0,.9,.6) both}
.line{display:flex;align-items:flex-end;gap:8px}
textarea{flex:1;min-width:0;resize:none;outline:none;padding:7px 0;height:36px;max-height:132px;font-size:15px;line-height:22px;overflow-y:auto;scrollbar-width:none;caret-color:#ffd95a;user-select:text;cursor:text}
textarea::placeholder{color:rgb(255 255 255/.5)}
.send{flex:none;width:36px;height:36px;border-radius:12px;display:grid;place-items:center;background:rgb(255 255 255/.09);cursor:pointer;transition:background .2s}
.send svg{width:19px;height:19px;transform:rotate(90deg)}
.send .rim{display:none}
.send .ink{fill:rgb(255 255 255/.5);transition:fill .2s}
.full .send{background:#ffd95a}
.full .send .ink{fill:#111214}
.state{display:flex;align-items:center;gap:7px;padding:1px 0 9px;font-size:12px;color:rgb(255 255 255/.6)}
.state i{width:6px;height:6px;border-radius:50%;background:#ffb020;flex:none}
.listening .state i,.waiting .state i{background:#ffd95a;box-shadow:0 0 8px 1px #ffb020}
.away .state i{background:rgb(255 255 255/.34)}
.grip{pointer-events:auto;cursor:pointer;padding:9px 20px 5px;outline:none;animation:in .3s ease-out}
.open .grip,.intro .grip{display:none}
.grip i{display:block;width:64px;height:5px;border-radius:3px;background:linear-gradient(90deg,#ff9410,#ffd95a 50%,#ff9410);box-shadow:0 1px 5px rgb(120 60 0/.35),0 0 14px 1px rgb(255 176 32/.7);transition:width .22s,box-shadow .22s}
.grip:hover i,.grip:focus-visible i{width:96px;box-shadow:0 1px 5px rgb(120 60 0/.35),0 0 20px 4px rgb(255 196 64/.9)}
.aside .card,.aside .grip{pointer-events:none}
@keyframes in{from{opacity:0}}
@keyframes flare{0%{opacity:0}22%{opacity:.85}100%{opacity:0}}
@keyframes rise{from{opacity:0;transform:translateY(12px) scale(.97)}}
@keyframes melt{to{opacity:0;transform:translateY(8px) scale(.18,.1)}}
@keyframes leave{to{opacity:0;transform:translateY(-6px)}}
@media(prefers-reduced-motion:reduce){*{animation-duration:.01s!important;transition:none!important}.flare.on{animation:none}}
@media print{:host{display:none!important}}
`;

const WORDS = {
  placeholder: 'Tell your agent…',
  open: 'Tell your agent something',
  send: 'Send',
  state: {
    listening: 'Your agent is listening',
    waiting: 'Your agent waits while you write',
    working: 'Your agent reads this before its next step',
    away: 'Your agent reads this when it comes back',
  },
  sent: 'Sent',
  read: 'Your agent has read this',
};

function attachGuide({css, shape, words, limit, binding, pause}, createCursor) {
  // Always `document`, never a copy: a pop-up keeps its window while another document moves in.
  if (window.top !== window || document.contentType !== 'text/html') return;
  globalThis.pwGuide?.({gone: true});
  const tell = message => globalThis[binding](JSON.stringify(message));

  const make = (name, attributes = {}, ...children) => {
    const node = document.createElement(name);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    node.append(...children);
    return node;
  };
  const host = make('x-pw-guide');
  host.style.cssText = 'all:initial!important;position:fixed!important;inset:0!important;display:block!important;'
    + 'pointer-events:none!important;z-index:2147483647!important;contain:strict!important';
  const root = host.attachShadow({mode: 'closed'});
  const flare = make('div', {class: 'flare'});
  const talk = make('ol', {class: 'talk', role: 'log', 'aria-live': 'polite'});
  const field = make('textarea', {rows: 1, maxlength: limit, dir: 'auto', placeholder: words.placeholder,
    'aria-label': words.open, autocomplete: 'off'});
  const send = make('button', {class: 'send', type: 'button', 'aria-label': words.send}, createCursor(document, shape));
  const label = make('span');
  const card = make('div', {class: 'card'}, make('div', {class: 'line'}, field, send),
    make('p', {class: 'state'}, make('i'), label));
  const grip = make('button', {class: 'grip', type: 'button', 'aria-label': words.open}, make('i'));
  const box = make('div', {class: 'box'}, talk, card, grip);
  const all = make('div', {class: 'working'}, make('div', {class: 'light'}), flare, box);
  root.append(all);
  const is = (name, on) => all.classList.toggle(name, on);

  let act = '';           // what the agent does right now: 'mouse', 'keys', 'script' or nothing
  let text = '';          // what the person has typed; `field.value` only counts after a real key
  let expected = false;   // a real key, a paste or dictation is about to change the field
  let writing = false;    // the person has started a message
  let last = -Infinity;   // when they last did something in the box
  let mine = false;       // their place is in the box, also when the agent or a new page has the focus
  let before = null;      // what had the focus in the page before they came here
  let told = false;       // the agent's process has said whether the person was writing on the last page
  const early = [];       // the keys until then
  const born = performance.now();
  let ready = null;       // the document that has started up
  let intro = false;
  let over = false;
  let heard = performance.now();
  let patience = 250;     // how long a page that threw the box out is left alone
  let shone = -Infinity;

  const isOpen = () => all.classList.contains('open');
  const isNew = () => all.classList.contains('intro');
  const inside = () => document.activeElement === host;
  const inFrame = () => /^(I?FRAME|OBJECT|EMBED)$/.test(document.activeElement?.nodeName);
  const since = moment => performance.now() - moment;
  const report = active => {
    if (active) last = performance.now();
    writing = active || writing && isOpen() && !!text;
    tell({type: 'draft', text, open: isOpen(), focused: mine, active: !!active});
  };
  const fit = () => {
    field.style.height = '36px';
    field.style.height = Math.min(field.scrollHeight || 36, 132) + 'px';
    is('full', !!text.trim());
  };
  const write = value => { text = value; if (field.value !== value) field.value = value; fit(); };
  const enter = () => {
    mine = true;
    if (act === 'keys') return;  // they go to whatever has the focus
    if (!inside()) before = document.activeElement;
    field.focus({preventScroll: true});
  };
  const leave = () => {
    if (!inside()) return;
    field.blur();
    if (before?.isConnected) before.focus?.({preventScroll: true});
  };
  const melt = name => {
    is(name, false);
    is('melts', true);
    setTimeout(() => is('melts', false), 280);
  };
  const show = () => { is('intro', false); is('open', true); fit(); enter(); report(true); };
  const hide = () => { mine = false; leave(); if (isOpen()) melt('open'); report(); };
  const submit = () => {
    const message = text.trim();
    if (!message) return;
    write('');
    last = performance.now();
    tell({type: 'send', text: message});
    enter();
    report();
  };

  // Every event that belongs to the box ends here, before the page's own listeners run: this
  // code is there first. So the page cannot follow what is typed, its shortcuts and focus traps
  // do not react, and an open menu stays open. The box itself is worked from here as well.
  const buttonAt = event => (event.clientX || event.clientY
    ? root.elementFromPoint(event.clientX, event.clientY) : root.activeElement)?.closest('button');
  const handle = {
    pointerdown: () => {
      if (!inside()) before = document.activeElement;
      mine = true;
      if (isNew()) show();
    },
    // A button leaves the focus where it is, and the agent's keys need it for a moment.
    mousedown: event => { if (buttonAt(event) || act === 'keys') event.preventDefault(); },
    click: event => {
      const button = buttonAt(event);
      if (button === grip) show();
      else if (button === send) submit();
    },
    beforeinput: event => {
      if (act === 'keys') return event.preventDefault();
      expected = true;  // the change follows at once, or not at all
      setTimeout(() => { expected = false; });
    },
    input: () => {
      // A page can change the field that has the focus, with document.execCommand. That does not count.
      if (!expected) return write(text);
      expected = false;
      text = field.value;
      fit();
      report(true);
    },
    keydown: event => {
      if (act === 'keys') return event.preventDefault();
      if (event.isComposing) return;
      if (event.key === 'Tab') setTimeout(() => { mine = inside(); });
      const does = event.key === 'Escape' ? hide
        : event.key !== 'Enter' ? null
          : root.activeElement === grip ? show
            : event.shiftKey ? null : submit;
      if (does) { event.preventDefault(); does(); }
    },
    focus: () => { mine = true; if (isNew()) show(); else if (!over) report(); },
    blur: () => {
      if (!act) setTimeout(() => { if (inFrame()) mine = false; });  // they clicked into it
      if (!over) report();
    },
  };

  // The box itself takes a moment to appear on a new page.
  const keep = event => {
    const {key} = event;
    if (event.metaKey || event.ctrlKey) return;
    event.preventDefault();
    if (key === 'Escape') return hide();
    if (key === 'Enter' && !event.shiftKey) return submit();
    write(key === 'Backspace' ? [...text].slice(0, -1).join('')
      : text + (key === 'Enter' ? '\n' : key.length === 1 ? key : ''));
    report(true);
  };
  // The agent clicked somewhere, or a new page came, and the person just writes on. Then the key
  // is for the box, not for the page.
  const writeOn = event => {
    const {key = '', metaKey, ctrlKey} = event;
    const writes = key.length === 1 ? key === 'v' || !metaKey && !ctrlKey
      : /^(Enter|Backspace|Delete|Escape|Arrow\w+|Dead|Process)$/.test(key);
    if (!writes || act === 'keys' || told && !(mine && isOpen() && since(last) < 120000)) return;
    if (!host.isConnected && (ready === document || since(born) > (told ? 10000 : 1000))) return;
    event.stopImmediatePropagation();
    if (host.isConnected) {
      enter();  // the letter follows the focus
      handle.keydown(event);
    } else if (told) {
      keep(event);
    } else {
      event.preventDefault();
      early.push(event);
    }
  };
  const onEvent = event => {
    if (event.target === host) {
      event.stopImmediatePropagation();
      if (event.isTrusted) handle[event.type]?.(event);
    } else if (event.isTrusted && event.type === 'keydown') {
      writeOn(event);
    } else if (event.isTrusted && event.type === 'pointerdown' && !act) {
      mine = false;
      if (isOpen() && !text.trim()) hide();  // a click on the page puts an empty box away
    }
  };
  const EVENTS = ('keydown keypress keyup beforeinput input change compositionstart compositionupdate compositionend '
    + 'paste copy cut focus blur focusin focusout pointerdown pointerup mousedown mouseup click dblclick auxclick '
    + 'contextmenu dragenter dragover drop selectstart').split(' ');
  const PASSIVE = ['wheel', 'touchstart', 'touchmove', 'touchend'];

  const lines = new Map();
  const setTalk = wanted => {
    for (const [id, node] of lines) {
      if (wanted.some(line => line.id === id)) continue;
      lines.delete(id);
      node.classList.add('leaves');
      setTimeout(() => node.remove(), 450);
    }
    for (const {id, from, text: said, read} of wanted) {
      let node = lines.get(id);
      if (!node) {
        node = make('li', {class: from, dir: 'auto'}, make('span', {}, said));
        if (from === 'person') node.append(make('small'));
        lines.set(id, node);
        talk.append(node);
      }
      if (from === 'person') node.lastChild.textContent = read ? words.read : words.sent;
    }
  };

  // The agent's process says something every minute. If it is gone, so is the light.
  const alone = () => performance.now() - heard > 150000;
  const place = () => {
    if (over || alone() || ready !== document || !document.documentElement || document.contentType !== 'text/html') return;
    if (host.isConnected && host.ownerDocument === document) return;
    document.documentElement.append(host);
    const sheet = new CSSStyleSheet();  // a style sheet belongs to one document
    sheet.replaceSync(css);
    root.adoptedStyleSheets = [sheet];
    for (const node of [document, document.documentElement]) changes.observe(node, {childList: true});
    fit();
    // The page of the setup has a field of its own. Two at once would only confuse.
    if (!intro || document.querySelector('meta[name="browser-sense"][content="hello"]')) return;
    is('intro', true);
    setTimeout(() => {
      if (isNew()) melt('intro');
      if (host.isConnected) tell({type: 'introduced'});
      intro = false;
    }, 6000);
  };
  // The box steps aside when the agent points at something under it, and only then.
  const covers = point => !point || [card, grip].some(part => {
    const {left, right, top, bottom} = part.getBoundingClientRect();
    return point.x >= left - 1 && point.x <= right + 1 && point.y >= top - 1 && point.y <= bottom + 1;
  });
  const shine = () => {
    if (since(shone) < 1150) return;
    shone = performance.now();
    flare.classList.remove('on');
    void flare.offsetWidth;
    flare.classList.add('on');
  };
  const apply = message => {
    if (over) return;
    heard = performance.now();
    if (message.act && !message.must && writing && since(last) < pause) return 'writing';
    if (message.gone) {
      over = true;
      changes.disconnect();
      host.remove();
      for (const type of [...EVENTS, ...PASSIVE]) window.removeEventListener(type, onEvent, true);
      return;
    }
    if (message.mode) {
      for (const mode of Object.keys(words.state)) is(mode, mode === message.mode);
      label.textContent = words.state[message.mode];
    }
    if (message.talk) setTalk(message.talk);
    if ('hidden' in message) host.style.setProperty('opacity', message.hidden ? '0' : '1', 'important');
    if (message.intro) intro = true;
    if (message.draft) {
      write(message.draft.text);
      if (message.draft.open) is('open', true);
      mine = message.draft.open && message.draft.focused;
      last = performance.now() - message.draft.idle;
    }
    if ('draft' in message) {
      told = true;
      if (mine) early.forEach(keep);
    }
    place();
    if ('act' in message) {
      act = message.act;
      is('aside', act === 'script' || act === 'mouse' && covers(message.at));
      if (act) { shine(); leave(); }
      // Keys in a frame do not pass by here, so the person gets the focus back at once.
      else if (mine && isOpen() && inFrame()) enter();
    }
  };
  globalThis.pwGuide = apply;

  // Wait until the page has started up: some frameworks give up when they meet an unknown element earlier.
  const start = () => {
    const now = document;
    setTimeout(() => { if (now === document && ready !== now) { ready = now; apply({}); } }, 250);
  };
  const startLater = () => {
    const now = document;
    setTimeout(() => { if (now === document) start(); }, 2500);
  };
  // A page that comes back from the browser's memory is a page the agent has to be told about again.
  const comeBack = event => { if (event.persisted && !over) tell({type: 'ready'}); };
  // Adding a listener twice does nothing. A page that calls document.open() removes them all.
  const listen = () => {
    for (const type of EVENTS) window.addEventListener(type, onEvent, true);
    for (const type of PASSIVE) window.addEventListener(type, onEvent, {capture: true, passive: true});
    window.addEventListener('load', start);
    window.addEventListener('DOMContentLoaded', startLater);
    window.addEventListener('pageshow', comeBack);
    changes.observe(document, {childList: true});
    if (document.readyState === 'complete') start();
  };
  const changes = new MutationObserver(() => {
    if (over) return;
    listen();
    if (ready !== document || host.isConnected) return;
    setTimeout(place, patience);
    patience = Math.min(patience * 2, 60000);
  });
  listen();
  setInterval(() => { if (alone()) host.remove(); }, 60000);
  tell({type: 'ready'});
}

const guideSource = options => `(${attachGuide})(${JSON.stringify({css: CSS, shape, words: WORDS, ...options})}, ${createCursor})`;

module.exports = {CSS, WORDS, attachGuide, guideSource};
