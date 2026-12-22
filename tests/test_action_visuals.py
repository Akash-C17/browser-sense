import shutil
import subprocess
from pathlib import Path
import unittest

SCRIPT = Path(__file__).parents[1] / 'skills/browser-sense/scripts/pw-action-visuals.cjs'


@unittest.skipUnless(shutil.which('node'), 'Node.js required')
class ActionVisualTests(unittest.TestCase):
    def test_existing_and_new_pages_are_enabled_once_and_errors_are_nonfatal(self):
        code = '''
const assert=require('node:assert/strict');
const {prepare}=require(process.argv[1]);
(async()=>{
let listener, calls=0, warnings=0;
const page={screencast:{showActions:async options=>{calls++;assert.equal(options.cursor,'pointer');}}};
const pages=[page];
const context={pages:()=>pages,on:(name,fn)=>{assert.equal(name,'page');listener=fn;}};
const ready=await prepare(context,{emit:()=>warnings++});
await ready();assert.equal(calls,1);
const other={screencast:{showActions:async()=>{calls++;throw Error('closed');}}};
pages.push(other);listener(other);await ready();await ready();
assert.equal(calls,2);assert.equal(warnings,1);
})().catch(e=>{console.error(e);process.exitCode=1;});
'''
        result = subprocess.run(['node', '-e', code, str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_which_commands_the_cursor_reacts_to(self):
        code = r'''
const assert = require('node:assert/strict');
const {classifyAction, broadcast, CSS} = require(process.argv[1]);
const kinds = {
  browser_type: 'work', browser_press_key: 'work', browser_mouse_wheel: 'work', browser_snapshot: 'work',
  browser_evaluate: 'work', browser_take_screenshot: 'screenshot', browser_click: '', browser_hover: '',
};
for (const [name, kind] of Object.entries(kinds)) assert.equal(classifyAction(name), kind, name);
assert.match(CSS, /prefers-reduced-motion/);
(async () => {
  const told = [];
  const context = {pages: () => [{evaluate: async (_, detail) => told.push(detail)}]};
  await broadcast(context, 'begin', 'browser_click');
  await broadcast(context, 'finish', 'browser_click', true);
  assert.deepEqual(told, [], 'a click moves the cursor by itself');
  await broadcast(context, 'finish', 'browser_click', false);
  assert.deepEqual(told, [{phase: 'finish', kind: '', ok: false}]);
})().catch(error => { console.error(error); process.exitCode = 1; });
'''
        result = subprocess.run(['node', '-e', code, str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_browser_works_without_a_cursor_when_it_cannot_be_drawn(self):
        code = '''
const assert = require('node:assert/strict');
const events = [];
const source = 'a Playwright build this code has never seen';
assert.equal(require(process.argv[1]).instrument(source, {emit: name => events.push(name)}), source);
assert.deepEqual(events, ['action_visuals_unavailable']);
'''
        result = subprocess.run(['node', '-e', code, str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
