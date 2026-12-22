# The cursor

What the person sees when an agent works: one black arrow with a white rim. It has no face and nothing attached to it. It is alive because it moves.

| It | when |
|---|---|
| presses down, and light runs through it from tip to tail | the agent clicks |
| leans into the turn | it moves to another place |
| shimmers | the agent types, reads or hovers |
| hovers, with a slow glimmer | the agent is listening to the page |
| hops, and light runs through it | it heard something |
| wags its tail | a command failed |

| File | What it holds |
|---|---|
| `cursor.cjs` | The shape and its light |
| `motion.cjs` | The movements, as CSS. People who prefer reduced motion get a still cursor. |
| `behaviour.cjs` | Which movement plays when |
| `../pw-action-visuals.cjs` | Puts it into Playwright CLI. If that fails, the browser works without a cursor. |

It never shows what is typed, and screenshots are taken without it. `PW_ACTION_VISUALS=0` turns it off.

The cursor is also the project's mark. After changing it, run `node scripts/brand.cjs` in the repository: it redraws the website's cursor and all icons.
