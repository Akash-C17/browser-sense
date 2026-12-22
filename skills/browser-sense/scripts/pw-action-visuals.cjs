// Reuse Playwright's input instrumentation and isolated overlay, without recording
// video or adding a delay to input. Only the adapter's pinned daemon is modified.
const vm = require('node:vm');
const {shape, createCursor} = require('./visual-system/cursor.cjs');
const {motion} = require('./visual-system/motion.cjs');
const {attachCursor} = require('./visual-system/behaviour.cjs');

const HOST = 'x-pw-action-cursor';
const OFFSET = (shape.tip * shape.size / shape.grid).toFixed(2);
const CSS = `
${HOST}{width:${shape.size}px!important;height:${shape.size}px!important;transform:translate(-${OFFSET}px,-${OFFSET}px);filter:none!important}
${HOST}>svg{width:100%!important;height:100%!important}
${motion(HOST)}`;

function classifyAction(name) {
  if (/screenshot/.test(name)) return 'screenshot';
  if (/snapshot|_find$|verify_|wait_for|evaluate|run_code|type|press|fill|replace|wheel|scroll/.test(name)) return 'work';
  return '';
}

async function broadcast(context, phase, toolName, ok = true, recorder) {
  const kind = classifyAction(toolName);
  // A click or a hover moves the cursor by itself. It only needs to hear when one failed.
  if (!kind && (phase === 'begin' || ok)) return;
  await Promise.all(context.pages().map(async page => {
    if (typeof page.evaluate !== 'function') return;
    // While an alert is open, the page answers nobody. The command itself must still go on.
    let timer;
    const patience = new Promise(done => { timer = setTimeout(done, 400); });
    const told = page.evaluate(detail => {
      window.dispatchEvent(new CustomEvent('pw-cursor', {detail}));
    }, {phase, kind, ok}).catch(() => recorder?.emit('agent_activity_unavailable'));
    await Promise.race([told, patience]);
    clearTimeout(timer);
  }));
}

function replaceOnce(source, anchor, replacement) {
  if (source.split(anchor).length !== 2)
    throw new Error('pw action visuals: unsupported Playwright CLI build; reconnect with the pinned CLI.');
  return source.replace(anchor, replacement);
}

async function prepare(context, recorder) {
  const pending = new WeakMap();
  const enable = page => {
    if (!pending.has(page)) {
      pending.set(page, page.screencast.showActions({duration: 700, position: 'top-right', fontSize: 12, cursor: 'pointer'})
        .catch(() => recorder?.emit('action_visuals_unavailable')));
    }
    return pending.get(page);
  };
  context.on('page', enable);
  await Promise.all(context.pages().map(enable));
  // Newly created pages finish setup before the next CLI command uses them.
  return () => Promise.all(context.pages().map(enable));
}

// The cursor is a courtesy. If it cannot be drawn, the browser must still work.
function instrument(source, recorder) {
  try {
    return addCursor(source, recorder);
  } catch {
    recorder?.emit('action_visuals_unavailable');
    return source;
  }
}

function addCursor(source, recorder) {
  const anchor = 'async function startCliDaemonServer(sessionName, browserContext, browserInfo2, contextConfig, clientInfo, mcpClientInfo, options) {';
  globalThis.__pwActionVisuals = {
    prepare: context => prepare(context, recorder),
    broadcast: (context, phase, name, ok) => broadcast(context, phase, name, ok, recorder),
  };
  source = replaceOnce(source, anchor, anchor + '\n  const pwVisualsReady = await globalThis.__pwActionVisuals.prepare(browserContext);');
  source = replaceOnce(source, 'const response2 = await backend.callTool(toolName, toolParams, abortController.signal);',
    `await pwVisualsReady();
          await globalThis.__pwActionVisuals.broadcast(browserContext, 'begin', toolName);
          let response2;
          try {
            response2 = await backend.callTool(toolName, toolParams, abortController.signal);
          } finally {
            await globalThis.__pwActionVisuals.broadcast(browserContext, 'finish', toolName, !!response2 && !response2.isError);
          }`);
  source = replaceOnce(source,
    'await new Promise((f) => injected2.utils.builtins.setTimeout(f, duration));\n          injected2.setScreencastAnnotation(null);',
    '// Keep the cursor at the last action point; the next input moves it.');
  // Typing has no point of its own: the cursor goes to the lower edge of the field.
  source = replaceOnce(source, 'point,\n          box,\n          actionTitle: actionTitle2,',
    `point: point || box && {x: box.x + Math.min(24, box.width / 4), y: box.y + Math.max(box.height / 2, box.height - 8)},
          box: undefined,
          pwMethod: progress2.metadata?.method,
          actionTitle: "",`);
  let modified = 0;
  source = source.replace(/source\d* = ('(?:\\.|[^'\\])*');/g, (assignment, literal) => {
    if (!literal.includes('setScreencastAnnotation') || !literal.includes('_createCursorSvg')) return assignment;
    let injected = vm.runInNewContext(literal, Object.create(null), {timeout: 1000});
    const style = injected.match(/var highlight_default = ("(?:\\.|[^"\\])*");/);
    if (!style) throw new Error('pw action visuals: missing overlay stylesheet.');
    injected = replaceOnce(injected, style[0], 'var highlight_default = ' + JSON.stringify(JSON.parse(style[1]) + CSS) + ';');
    const start = injected.indexOf('  _createCursorSvg(document) {');
    const end = injected.indexOf('  showActionTitle(', start);
    if (start < 0 || end < 0) throw new Error('pw action visuals: missing cursor renderer.');
    const cursorFactory = `  _createCursorSvg(document) {
    return (${createCursor})(document, ${JSON.stringify(shape)});
  }
`;
    injected = injected.slice(0, start) + cursorFactory + injected.slice(end);
    injected = replaceOnce(injected,
      'this._actionCursorElement.appendChild(this._createCursorSvg(document));',
      `this._actionCursorElement.appendChild(this._createCursorSvg(document));
    this.__pwCursor = (${attachCursor})(this._actionCursorElement, document, this._injectedScript.window);`);
    injected = replaceOnce(injected, 'moveActionCursor(x, y, fadeDuration) {', 'moveActionCursor(x, y, fadeDuration, method) {');
    injected = replaceOnce(injected, 'highlight.moveActionCursor(annotation.point.x, annotation.point.y, fadeDuration);',
      'highlight.moveActionCursor(annotation.point.x, annotation.point.y, fadeDuration, annotation.pwMethod);');
    injected = replaceOnce(injected, 'this._actionCursorElement.style.visibility = "visible";',
      'this._actionCursorElement.style.visibility = "visible";\n    this.__pwCursor?.pointer(x, y, method);');
    injected = replaceOnce(injected, 'highlight.showActionPoint(annotation.point.x, annotation.point.y, fadeDuration);', 'highlight.hideActionPoint();');
    modified++;
    return assignment.slice(0, assignment.indexOf('=')) + '= ' + JSON.stringify(injected) + ';';
  });
  if (modified !== 1) throw new Error('pw action visuals: unsupported injected overlay build.');
  return source;
}

module.exports = {CSS, prepare, instrument, addCursor, classifyAction, broadcast};
