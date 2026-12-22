// Written by scripts/brand.cjs from the skill's own cursor. Change it there.
{
  const shape = {"grid":38,"size":36,"tip":2.6,"body":"M3.52 8.11A3.6 3.6 0 0 1 8.11 3.52L31.58 11.83A4.6 4.6 0 0 1 31.27 20.59L24.66 22.44A3.2 3.2 0 0 0 22.44 24.66L20.59 31.27A4.6 4.6 0 0 1 11.83 31.58Z","rim":2.5,"ink":"#111214","light":[[0,"#ff8a00",0],[0.3,"#ff9f1c",0.9],[0.52,"#ffd95a",1],[0.64,"#fffbe8",1],[0.8,"#ffd95a",0.75],[1,"#ffd95a",0]]};
  const createCursor = function createCursor(document, shape) {
  const make = (name, attributes, ...children) => {
    const node = document.createElementNS('http://www.w3.org/2000/svg', name);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    node.append(...children);
    return node;
  };
  return make('svg', {viewBox: `0 0 ${shape.grid} ${shape.grid}`, 'aria-hidden': 'true'},
    make('defs', {},
      make('clipPath', {id: 'pw-cursor-body'}, make('path', {d: shape.body})),
      make('linearGradient', {id: 'pw-cursor-light', gradientUnits: 'userSpaceOnUse', x1: -9, y1: -9, x2: 9, y2: 9},
        ...shape.light.map(([offset, colour, opacity]) => make('stop', {offset, 'stop-color': colour, 'stop-opacity': opacity})))),
    make('path', {class: 'rim', d: shape.body, fill: '#fff', stroke: '#fff', 'stroke-width': shape.rim * 2, 'stroke-linejoin': 'round'}),
    make('path', {class: 'ink', d: shape.body, fill: shape.ink}),
    make('g', {'clip-path': 'url(#pw-cursor-body)'},
      make('rect', {class: 'light', x: -80, y: -80, width: 160, height: 160, fill: 'url(#pw-cursor-light)', transform: 'translate(-12 -12)'})));
};
  const css = ":host{display:inline-block}\n:host svg{display:block;width:100%;height:100%;overflow:visible;transform-origin:6.84% 6.84%}\n:host .light{transform:translate(-12px,-12px)}\n:host([data-pw-state=\"click\"]) svg{animation:pw-press .5s cubic-bezier(.3,.7,.3,1)}\n:host([data-pw-state=\"click\"]) .light{animation:pw-light .8s cubic-bezier(.35,0,.3,1)}\n:host([data-pw-state=\"glide\"]) svg{animation:pw-lean .56s ease-out}\n:host([data-pw-state=\"shine\"]) .light{animation:pw-light .95s cubic-bezier(.35,0,.3,1)}\n:host([data-pw-state=\"work\"]) .light{animation:pw-light 1.7s cubic-bezier(.45,0,.4,1) 2}\n:host([data-pw-state=\"rest\"]) svg{animation:pw-hover 3.8s ease-in-out 2}\n:host([data-pw-state=\"listen\"]) svg{animation:pw-hover 3.8s ease-in-out}\n:host([data-pw-state=\"listen\"]) .light{animation:pw-light 2.4s ease-in-out .3s both}\n:host([data-pw-state=\"heard\"]) svg{animation:pw-hop .8s cubic-bezier(.3,.7,.3,1)}\n:host([data-pw-state=\"heard\"]) .light{animation:pw-light .95s cubic-bezier(.35,0,.3,1)}\n:host([data-pw-state=\"error\"]) svg{animation:pw-wag .9s ease-in-out}\n@keyframes pw-light{from{transform:translate(-10px,-10px)}to{transform:translate(37px,37px)}}\n@keyframes pw-press{0%{transform:none}24%{transform:scale(.82)}64%{transform:scale(1.05)}100%{transform:none}}\n@keyframes pw-lean{0%{transform:none}38%{transform:rotate(var(--pw-lean,0deg))}100%{transform:none}}\n@keyframes pw-hover{0%,100%{transform:none}50%{transform:translateY(-7%) rotate(-3deg)}}\n@keyframes pw-hop{0%{transform:none}28%{transform:translateY(-14%) rotate(-7deg)}62%{transform:translateY(2%) rotate(2deg)}100%{transform:none}}\n@keyframes pw-wag{0%{transform:none}13%{transform:rotate(17deg)}30%{transform:rotate(-15deg)}47%{transform:rotate(11deg)}64%{transform:rotate(-8deg)}81%{transform:rotate(4deg)}100%{transform:none}}\n@media(prefers-reduced-motion:reduce){:host svg,:host .light{animation:none!important}}\n.rim{stroke-width:var(--rim,5px)}";

  customElements.define('sense-cursor', class extends HTMLElement {
    connectedCallback() {
      if (this.shadowRoot) return;
      const style = document.createElement('style');
      style.textContent = css;
      this.attachShadow({mode: 'open'}).append(style, createCursor(document, shape));
      // While it listens it takes a breath now and then, if anyone can see it.
      let seen = false;
      new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; }).observe(this);
      setInterval(() => {
        if (seen && !document.hidden && this.dataset.pwState === 'listen') this.show('listen');
      }, 5000);
    }
    show(state) {
      this.dataset.pwState = '';
      void this.offsetWidth;
      this.dataset.pwState = state;
    }
    // Plays one movement to its end, then listens again. A new movement ends the one before.
    play(state, ms = 950) {
      clearTimeout(this.timer);
      this.done?.();
      this.show(state);
      return new Promise(done => {
        this.done = done;
        this.timer = setTimeout(() => { this.show('listen'); done(); }, ms);
      });
    }
  });
}
