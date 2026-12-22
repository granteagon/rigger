// Each unmute gets a fresh bus so a muted fanfare can never leak into a retry.
const sound = (() => {
  let context, bus;
  let announcer = document.getElementById('announcer');
  // A short pool lets rapid successes overlap without an unbounded chorus.
  const cheers = ['cheer', 'cheerb', 'cheerc'].map((id) => document.getElementById(id));
  const register = document.getElementById('kaching');
  const buzzer = document.getElementById('buzzer');
  function move(correct) {
    if (!enabled || document.hidden) return;
    // Only the latest verdict should be audible, even on rapid guesses.
    const clip = correct ? register : buzzer;
    if (correct) {
      if (crowd) stopCrowd('cheer');
      buzzer.pause();
    } else {
      register.pause();
      for (const cheer of cheers) if (!cheer.paused) cheer.pause();
    }
    clip.currentTime = 0;
    playClip(clip);
  }
  let cheerIndex = 0;
  function reward() {
    if (!enabled || document.hidden) return;
    const clip = cheers[cheerIndex++ % cheers.length];
    clip.currentTime = 0;
    clip.volume = announcer.paused ? 0.68 : 0.35;
    playClip(clip);
  }
  let interrupted = false,
    enabled = false,
    crowd = null;

  // Media playback is optional. Neither missing files nor browser policies block play.
  function playClip(clip) {
    try {
      clip.play().catch(() => {});
    } catch {
      // Some embedded browsers do not implement media playback.
    }
  }
  function announce(name = 'announcer') {
    stopIntro();
    announcer = document.getElementById(name);
    // A visibility event can land on the exact frame an update becomes due.
    interrupted = enabled && document.hidden;
    if (enabled && !interrupted) playClip(announcer);
    return announcer;
  }
  function stopCrowd(keep) {
    if (keep !== 'cheer') {
      register.pause();
      buzzer.pause();
      for (const clip of cheers) if (!clip.paused) clip.pause();
    }
    if (!crowd) return;
    crowd.pause();
    crowd.currentTime = 0;
    crowd = null;
  }
  function react(name) {
    if (!enabled || document.hidden) return;
    const next = document.getElementById(name);
    // A flurry of guesses should sound like one audience, never a stack of boos.
    if (crowd === next && !next.paused) return;
    stopCrowd(name === 'ovation' ? 'cheer' : null);
    crowd = next;
    playClip(crowd);
  }
  function stopIntro() {
    interrupted = false;
    if (!announcer.paused) announcer.pause();
    if (announcer.currentTime) announcer.currentTime = 0;
  }
  function pauseIntro() {
    if (!announcer.paused && !announcer.ended) {
      interrupted = true;
      announcer.pause();
    }
  }
  function resumeIntro() {
    if (interrupted && enabled) playClip(announcer);
    interrupted = false;
  }
  const steps = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26, 28];
  const scores = {
    guide: [
      [0, 4],
      [0.08, 9],
      [0.16, 11],
      [0.25, 16],
    ],
    change: [
      [0, 12],
      [0.12, 6],
      [0.24, 9],
    ],
    fail: [
      [0, 3],
      [0.11, -2],
      [0.23, -9],
    ],
    win: [
      [0, 0],
      [0.08, 4],
      [0.16, 7],
      [0.24, 12],
      [0.4, 16],
      [0.4, 19],
    ],
  };

  function enable(on) {
    enabled = on;
    if (!on) {
      stopCrowd();
      stopIntro();
      if (bus) bus.disconnect();
      bus = null;
      return;
    }
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) return;
      if (!context || context.state === 'closed') {
        context = new Audio();
        bus = null;
      }
      if (!bus) {
        bus = context.createGain();
        bus.gain.value = 0.36;
        bus.connect(context.destination);
      }
      if (context.state !== 'running') context.resume().catch(() => {});
    } catch {
      bus = null;
    }
  }

  function tone(time, hz, volume, duration, endHz = hz, shape = 'sine') {
    const wave = context.createOscillator();
    wave.type = shape;
    const envelope = context.createGain();
    wave.frequency.setValueAtTime(hz, time);
    if (endHz !== hz) wave.frequency.exponentialRampToValueAtTime(endHz, time + duration);
    envelope.gain.setValueAtTime(0, time);
    envelope.gain.linearRampToValueAtTime(volume, time + 0.004);
    envelope.gain.exponentialRampToValueAtTime(0.0001, time + duration);
    wave.connect(envelope);
    envelope.connect(bus);
    wave.start(time);
    wave.stop(time + duration + 0.01);
  }

  function play(name, index = 0) {
    if (!bus || document.hidden || context.state === 'closed') return;
    try {
      const now = context.currentTime;
      if (name === 'tick' || name === 'tock') {
        // An escapement click and two different hollow wood-block resonances.
        // A higher metallic overtone comes forward as the deadline approaches.
        const high = name === 'tick';
        const pitch = (high ? 1030 : 690) * (1 + 0.11 * index);
        const strength = 0.25 + 0.042 * index;
        tone(now, high ? 3310 : 2650, strength * 0.55, 0.021, 950, 'triangle');
        tone(now, pitch, strength, high ? 0.095 : 0.115, pitch * 0.88);
        tone(now + 0.004, pitch * 0.48, strength * 0.76, 0.087);
        if (index >= 2) tone(now + 0.012, pitch * 1.51, index * 0.034, 0.12, pitch * 1.39, 'triangle');
        return;
      }
      if (name === 'start') {
        // A coin hits the chute, then a bright three-step arcade pickup.
        tone(now, 530, 0.18, 0.055, 95);
        tone(now + 0.012, 2350, 0.055, 0.1);
        tone(now + 0.038, 1568, 0.09, 0.12);
        for (const [delay, hz] of [
          [0.07, 659],
          [0.13, 784],
          [0.19, 1319],
        ]) {
          tone(now + delay, hz, 0.09, 0.115, hz, 'square');
          tone(now + delay, hz / 2, 0.15, 0.18, hz / 2, 'triangle');
        }
        return tone(now + 0.19, 1319, 0.16, 0.32);
      }
      const notes =
        name === 'light' ? [[0, steps[Math.max(0, Math.min(12, Math.floor(index)))] || 0]] : scores[name];
      if (!notes) return;
      // Spring return, then a chime with a slightly inharmonic metal overtone.
      tone(now, 330, 0.14, 0.055, 84);
      for (const [delay, step] of notes) {
        const t = now + delay + 0.008;
        const hz = 261.63 * 2 ** (step / 12);
        tone(t, hz, 0.21, name === 'win' ? 0.72 : 0.4, name === 'fail' ? hz * 0.74 : hz);
        tone(t, hz * 2.016, 0.055, 0.19);
        tone(t, hz * 3.87, 0.018, 0.085);
      }
    } catch {
      // Keep the game playable when the browser revokes audio access.
      enable(false);
    }
  }

  return { enable, play, move, reward, announce, stopIntro, pauseIntro, resumeIntro, react, stopCrowd };
})();
