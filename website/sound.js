// The small sounds of the launch film, made in the browser. Quiet, short, and only after you did something.
{
  let audio;
  const ready = () => {
    audio ??= new AudioContext();
    if (audio.state === 'suspended') audio.resume();
    return audio.currentTime + 0.005;
  };

  // A tone that slides from one pitch to another and dies away.
  const tone = (from, to, slide, decay, loud, at = ready()) => {
    const pitch = new OscillatorNode(audio, {frequency: from});
    const level = new GainNode(audio, {gain: 0});
    pitch.frequency.setTargetAtTime(to, at, slide);
    level.gain.setValueAtTime(0, at);
    level.gain.linearRampToValueAtTime(loud, at + 0.004);
    level.gain.setTargetAtTime(0, at + 0.004, decay);
    pitch.connect(level).connect(audio.destination);
    pitch.start(at);
    pitch.stop(at + 0.01 + decay * 8);
  };

  // The dry edge of a click.
  const edge = (loud, at = ready()) => {
    const grain = audio.createBuffer(1, audio.sampleRate * 0.02, audio.sampleRate);
    const data = grain.getChannelData(0);
    for (let n = 0; n < data.length; n++) data[n] = (Math.random() * 2 - 1) * Math.exp(-n / (audio.sampleRate * 0.004));
    const noise = new AudioBufferSourceNode(audio, {buffer: grain});
    noise.connect(new BiquadFilterNode(audio, {type: 'bandpass', frequency: 3300, Q: 0.7}))
      .connect(new GainNode(audio, {gain: loud})).connect(audio.destination);
    noise.start(at);
  };

  const sounds = {
    duk() { tone(300, 150, 0.033, 0.018, 0.16); edge(0.03); },     // you press something
    click() { tone(420, 150, 0.033, 0.018, 0.12); edge(0.07); },   // your agent presses something
    send() { tone(380, 760, 0.033, 0.05, 0.06); },
    heard() { const at = ready(); tone(784, 784, 1, 0.16, 0.05, at); tone(1175, 1175, 1, 0.16, 0.03, at + 0.07); },
  };
  window.play = name => {
    if (document.hidden) return;
    try { sounds[name](); } catch { /* a page without sound is still a page */ }
  };

  const press = ({target}) => {
    const thing = target.closest?.('a, button');
    if (thing && !thing.closest('.say')) play('duk');
  };
  // A mouse is heard when it goes down. Fingers and keys count when they are done.
  addEventListener('pointerdown', event => { if (event.pointerType === 'mouse') press(event); });
  addEventListener('click', event => { if (event.pointerType !== 'mouse') press(event); });
}
