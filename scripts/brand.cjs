// The cursor is the project's mark. This redraws it everywhere from the skill's own code.
//   node scripts/brand.cjs           write the files
//   node scripts/brand.cjs --check   fail if a file is out of date
const fs = require('node:fs');
const path = require('node:path');

const root = path.join(__dirname, '..');
const visual = path.join(root, 'skills/browser-sense/scripts/visual-system');
const {shape, createCursor} = require(path.join(visual, 'cursor.cjs'));
const {motion} = require(path.join(visual, 'motion.cjs'));

const arrow = `<path d="${shape.body}" fill="#fff" stroke="#fff" stroke-width="${shape.rim * 2}" stroke-linejoin="round"/><path d="${shape.body}" fill="${shape.ink}"/>`;

const files = {
  'website/favicon.svg':
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${shape.grid} ${shape.grid}" role="img" aria-label="browser-sense">${arrow}</svg>\n`,

  'skills/browser-sense/assets/icon.svg':
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" role="img" aria-label="browser-sense"><rect width="128" height="128" rx="30" fill="#ffd95a"/><g transform="translate(26 26) scale(2.1)">${arrow}</g></svg>\n`,

  'website/cursor.js': `// Written by scripts/brand.cjs from the skill's own cursor. Change it there.
{
  const shape = ${JSON.stringify(shape)};
  const createCursor = ${createCursor};
  const css = ${JSON.stringify(':host{display:inline-block}' + motion(':host', state => `:host([data-pw-state="${state}"])`) + '.rim{stroke-width:var(--rim,5px)}')};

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
`,
};

const stale = Object.entries(files).filter(([name, content]) => {
  const file = path.join(root, name);
  return !fs.existsSync(file) || fs.readFileSync(file, 'utf8') !== content;
});
if (process.argv.includes('--check')) {
  if (stale.length) {
    console.error('Out of date, run node scripts/brand.cjs:\n' + stale.map(([name]) => '  ' + name).join('\n'));
    process.exitCode = 1;
  }
} else {
  for (const [name, content] of stale) {
    fs.writeFileSync(path.join(root, name), content);
    console.log('wrote ' + name);
  }
}
