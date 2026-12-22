// The cursor: one solid arrow with a white rim, symmetric about its diagonal.
// Nothing is attached to it. It is also the project's mark: `node scripts/brand.cjs`
// copies this shape to the website, the favicon and the icons.
const shape = Object.freeze({
  grid: 38,   // the viewBox is grid x grid
  size: 36,   // CSS pixels in the browser
  tip: 2.6,   // how far the point is from the top left corner, both ways
  body: 'M3.52 8.11A3.6 3.6 0 0 1 8.11 3.52L31.58 11.83A4.6 4.6 0 0 1 31.27 20.59L24.66 22.44A3.2 3.2 0 0 0 22.44 24.66L20.59 31.27A4.6 4.6 0 0 1 11.83 31.58Z',
  rim: 2.5,
  ink: '#111214',
  // The light that runs through it, from the tip to the tail: [offset, colour, opacity].
  light: [[0, '#ff8a00', 0], [0.3, '#ff9f1c', 0.9], [0.52, '#ffd95a', 1], [0.64, '#fffbe8', 1], [0.8, '#ffd95a', 0.75], [1, '#ffd95a', 0]],
});

// Runs inside web pages: only DOM calls, and no innerHTML, which strict pages forbid.
function createCursor(document, shape) {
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
}

module.exports = {shape, createCursor};
