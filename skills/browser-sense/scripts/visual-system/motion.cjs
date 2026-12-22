// How the cursor moves. It has no face and no parts: it is alive because light runs
// through it, it hovers while it waits, and its tail wags when something fails.
// Every movement ends. A cursor that never rests costs battery for as long as a page is open.
const {shape} = require('./cursor.cjs');

const tip = `${(shape.tip / shape.grid * 100).toFixed(2)}%`;

// `host` is the element around the <svg>; its data-pw-state picks the movement.
function motion(host, hostIn = state => `${host}[data-pw-state="${state}"]`) {
  const when = state => part => `${hostIn(state)} ${part}`;
  return `
${host} svg{display:block;width:100%;height:100%;overflow:visible;transform-origin:${tip} ${tip}}
${host} .light{transform:translate(-12px,-12px)}
${when('click')('svg')}{animation:pw-press .5s cubic-bezier(.3,.7,.3,1)}
${when('click')('.light')}{animation:pw-light .8s cubic-bezier(.35,0,.3,1)}
${when('glide')('svg')}{animation:pw-lean .56s ease-out}
${when('shine')('.light')}{animation:pw-light .95s cubic-bezier(.35,0,.3,1)}
${when('work')('.light')}{animation:pw-light 1.7s cubic-bezier(.45,0,.4,1) 2}
${when('rest')('svg')}{animation:pw-hover 3.8s ease-in-out 2}
${when('listen')('svg')}{animation:pw-hover 3.8s ease-in-out}
${when('listen')('.light')}{animation:pw-light 2.4s ease-in-out .3s both}
${when('heard')('svg')}{animation:pw-hop .8s cubic-bezier(.3,.7,.3,1)}
${when('heard')('.light')}{animation:pw-light .95s cubic-bezier(.35,0,.3,1)}
${when('error')('svg')}{animation:pw-wag .9s ease-in-out}
@keyframes pw-light{from{transform:translate(-10px,-10px)}to{transform:translate(37px,37px)}}
@keyframes pw-press{0%{transform:none}24%{transform:scale(.82)}64%{transform:scale(1.05)}100%{transform:none}}
@keyframes pw-lean{0%{transform:none}38%{transform:rotate(var(--pw-lean,0deg))}100%{transform:none}}
@keyframes pw-hover{0%,100%{transform:none}50%{transform:translateY(-7%) rotate(-3deg)}}
@keyframes pw-hop{0%{transform:none}28%{transform:translateY(-14%) rotate(-7deg)}62%{transform:translateY(2%) rotate(2deg)}100%{transform:none}}
@keyframes pw-wag{0%{transform:none}13%{transform:rotate(17deg)}30%{transform:rotate(-15deg)}47%{transform:rotate(11deg)}64%{transform:rotate(-8deg)}81%{transform:rotate(4deg)}100%{transform:none}}
@media(prefers-reduced-motion:reduce){${host} svg,${host} .light{animation:none!important}}
`;
}

module.exports = {motion};
