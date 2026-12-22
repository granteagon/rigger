// Run with Node and jsdom 26. The clock is deterministic. No interaction with real accounts.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { JSDOM } = require('jsdom');
const read = (name) => fs.readFileSync(__dirname + '/' + name, 'utf8');
const fullPage = process.env.GAME_FILE
  ? fs.readFileSync(process.env.GAME_FILE, 'utf8')
  : read('index.html').replace(
      /<script src="(.+?\.js)"><\/script>/g,
      (_, name) => '<script>' + read(name) + '</script>',
    );
// Parse the large inline recordings once for the byte check. Interaction tests
// use the same game and mocked media with the audio payloads omitted.
const page = fullPage.replace(/data:audio\/mpeg;base64,[A-Za-z0-9+/=]+/g, 'data:audio/mpeg;base64,');
function boot(t, reduced = false, audio = false, embed = null, html = page) {
  const voices = [],
    narration = [],
    reactions = [],
    moves = [],
    calls = [];
  let time = 0,
    step;
  const dom = new JSDOM(html, {
    runScripts: 'dangerously',
    pretendToBeVisual: true,
    beforeParse(w) {
      if (embed) {
        const frame = w.document.createElement('iframe');
        frame.setAttribute('data-arcade', '');
        Object.defineProperty(w, 'frameElement', { value: frame });
        embed.frame = frame;
        frame.getBoundingClientRect = () => ({ top: 380, bottom: 1121 });
        frame.scrollIntoView = ({ block }) => {
          embed.scroll = block;
        };
        w.IntersectionObserver = class {
          constructor(cb) {
            embed.view = (ratio, viewport = 800) =>
              cb([
                {
                  isIntersecting: ratio > 0,
                  intersectionRatio: ratio,
                  rootBounds: { height: viewport },
                  intersectionRect: { height: ratio * 700 },
                },
              ]);
          }
          observe() {}
        };
      }
      const media = w.HTMLMediaElement.prototype;
      const playing = new Set();
      Object.defineProperty(media, 'paused', {
        get() {
          return !playing.has(this);
        },
      });
      media.play = function () {
        if (!audio) return Promise.reject(new Error('Audio unavailable'));
        playing.add(this);
        if (this.id === 'announcer') narration.push(['play', this.currentTime]);
        else if (this.id.startsWith('call-')) calls.push(this.id);
        else if (['kaching', 'buzzer'].includes(this.id)) moves.push(this.id);
        else reactions.push(this.id.startsWith('cheer') ? 'cheer' : this.id);
        return Promise.resolve();
      };
      media.pause = function () {
        playing.delete(this);
        if (this.id === 'announcer') narration.push(['pause', this.currentTime]);
      };
      if (audio) {
        const param = {
          setValueAtTime() {},
          linearRampToValueAtTime() {},
          exponentialRampToValueAtTime() {},
        };
        w.AudioContext = class {
          currentTime = 0;
          state = 'running';
          createGain() {
            return { gain: param, connect() {}, disconnect() {} };
          }
          createOscillator() {
            let thisHz;
            return {
              frequency: {
                ...param,
                setValueAtTime: (value) => {
                  thisHz = value;
                },
              },
              connect() {},
              start(t) {
                voices.push([this.type, t, thisHz, time]);
              },
              stop() {},
            };
          }
        };
      }
      w.matchMedia = () => ({ matches: reduced });
      w.ResizeObserver = class {
        constructor(callback) {
          this.callback = callback;
        }
        observe(el) {
          if (embed && el.tagName === 'MAIN') {
            embed.size = (height) => {
              el.getBoundingClientRect = () => ({ height });
              this.callback();
            };
          }
        }
      };
      w.performance.now = () => time;
      w.setInterval = (fn) => {
        step = fn;
      };
      w.HTMLDialogElement.prototype.showModal = function () {
        this.open = true;
      };
      w.HTMLDialogElement.prototype.close = function () {
        this.open = false;
      };
      w.SVGElement.prototype.getBoundingClientRect = () => ({ width: 800 });
    },
  });
  t.after(() => dom.window.close());
  const d = dom.window.document,
    get = (id) => d.getElementById(id),
    text = (id) => get(id).textContent;
  const click = (...items) =>
    items.forEach((item) => {
      const scope = get('modal').open ? get('modal') : get('buttons');
      const el =
        typeof item === 'number'
          ? get('switch-' + item)
          : Array.from(scope.querySelectorAll('button')).find((b) => b.textContent.includes(item));
      assert.ok(el, 'Missing ' + item + ' in ' + scope.textContent);
      el.click();
    });
  // Existing campaign journeys explicitly choose the original character.
  const tap = (...items) => {
    for (const item of items) {
      click(item);
      if (d.querySelector('dialog[open] .roster')) click('Social Media Manager');
    }
  };
  const elapse = (ms) => {
    time += ms;
  };
  const move = (ms) => {
    elapse(ms);
    step();
  };
  const untilIdle = () => {
    for (let i = 0; i < 48; i++) move(3000);
  };
  function finishIntro() {
    const clip = [...d.querySelectorAll('#announcer, #call-rigger, audio[id$="-rigger"], audio[id$="-intro"]')]
      .find((a) => !a.paused);
    assert.ok(clip, 'Expected an active opening');
    Object.defineProperty(clip, 'ended', { value: true, configurable: true });
    move(0);
    delete clip.ended;
  }
  function play(...keys) {
    tap('Play now');
    if (!get('announcer').paused) finishIntro();
    tap(...keys);
  }
  return {
    d,
    get,
    text,
    tap,
    click,
    move,
    moves,
    play,
    finishIntro,
    elapse,
    untilIdle,
    voices,
    narration,
    reactions,
    calls,
  };
}
const setup = [0, 1, 2, 3, 4];
const first = [...setup, 5, 6];
const second = [...first, 'Skip', 2, 6, 5, 7];
const beforeLaunch = [...second, 'Skip', 3, 4, 7, 5, 6, 9, 10, 8];
function noHints(g) {
  assert.equal(g.d.querySelectorAll('#board .ready').length, 0);
  assert.equal(g.d.querySelectorAll('#wires .wire:not(.hot)').length, 0);
  assert.doesNotMatch(g.text('message'), /amber|first move|start with|finish the|hit launch/i);
  for (const b of g.d.querySelectorAll('#board button:not(.done)')) {
    assert.equal(b.getAttribute('aria-label'), b.querySelector('.label').textContent);
    assert.equal(b.getAttribute('aria-disabled'), String(g.get('modal').open));
    assert.equal(b.tabIndex, g.get('modal').open ? -1 : 0);
  }
}
test('silent teaser clears itself and never demonstrates a successful sequence', (t) => {
  const g = boot(t, false, true);
  g.untilIdle();
  assert.match(g.text('phase'), /Your turn/);
  assert.equal(g.text('count'), '00');
  assert.equal(g.voices.length, 0);
  assert.ok(g.get('pointer').hasAttribute('hidden'));
  g.play();
  noHints(g);
  assert.equal(g.d.activeElement, g.get('board'));
  assert.equal(g.text('clock'), '0:45');
  g.move(1000);
  assert.equal(g.text('clock'), '0:44');
  g.move(44000);
  assert.match(g.text('heading'), /Time’s up/);
});
test('wrong picks rewind in acceptance order without spelling out the answer or resetting the clock', (t) => {
  const g = boot(t);
  g.tap('Play now', 11);
  g.move(1100);
  assert.equal(g.text('clock'), '0:44');
  assert.equal(g.text('count'), '00');
  g.tap(1, 0, 2, 2);
  assert.equal(g.text('count'), '03');
  g.tap(4);
  assert.ok(!g.get('modal').open);
  assert.equal(g.text('count'), '02');
  assert.ok(g.get('switch-2').classList.contains('rewound'));
  assert.match(g.text('message'), /One move lost/);
  assert.doesNotMatch(g.text('message'), /positioning|pricing|research/i);
  assert.ok(g.get('switch-4').classList.contains('bad'));
  g.move(1000);
  assert.ok(!g.get('switch-4').classList.contains('bad'));
  g.tap(10);
  assert.equal(g.text('count'), '01');
  assert.match(g.text('message'), /1 light still on/);
  assert.ok(g.get('switch-1').classList.contains('done'));
  assert.equal(g.text('clock'), '0:43');
  noHints(g);
  g.tap(11, 11);
  assert.equal(g.text('count'), '00');
});
test('reordered research, channels, late QA and a date change leave no focus, label or wire hints', (t) => {
  const g = boot(t);
  g.tap('Play now');
  const sequence = [1, 0, 3, 2, 4, 7, 5];
  for (const n of sequence) {
    g.tap(n);
    noHints(g);
  }
  assert.equal(g.text('heading'), 'The date moved');
  assert.match(g.text('eyebrow'), /Clock paused/i);
  assert.equal(g.text('count'), '04');
  g.tap('Skip', 6);
  assert.equal(g.text('count'), '03');
  noHints(g);
  g.tap(2, 4, 7, 6, 5);
  assert.equal(g.text('heading'), 'Change of plans!');
  assert.equal(g.text('count'), '03');
  g.tap('Skip', 3, 4, 6, 5, 7, 10, 8, 9);
  noHints(g);
  assert.equal(g.text('count'), '11');
  g.tap(11);
  assert.equal(g.text('heading'), 'A new rate');
});
test('the channel clock survives a rewind and expires independently of the main clock', (t) => {
  const g = boot(t);
  g.tap('Play now', ...first, 'Skip', 2, 7);
  g.move(1000);
  g.tap(11);
  g.move(10999);
  assert.match(g.text('phase'), /1s/);
  g.move(1);
  assert.match(g.text('explanation'), /12-second/);
  g.tap('Try again', 1);
  g.move(10000);
  g.tap('Skip');
  g.move(15000);
  g.tap('Skip');
  g.move(19999);
  assert.equal(g.text('clock'), '0:01');
  g.move(1);
  assert.match(g.text('heading'), /Time/);
});
test('timed play, help, pause and switching tabs preserve the clock and lamps', (t) => {
  const g = boot(t, true);
  assert.match(g.text('phase'), /Your turn/);
  assert.doesNotMatch(g.text('buttons'), /practice/i);
  g.tap('Play now', 0);
  g.move(2000);
  Object.defineProperty(g.d, 'hidden', { value: true, configurable: true });
  g.d.dispatchEvent(new g.d.defaultView.Event('visibilitychange'));
  assert.equal(g.text('heading'), 'Game paused');
  g.move(99000);
  g.tap('Resume');
  g.move(1000);
  g.get('help').click();
  assert.match(g.text('explanation'), /endless/);
  g.move(50000);
  g.tap('Got it');
  assert.equal(g.text('clock'), '0:42');
  assert.equal(g.text('count'), '01');
});
for (const reduced of [false, true]) {
  test(
    (reduced ? 'Reduced motion' : 'Play now') +
      ' keeps going for multiple complete scenario cycles and never lights Launch',
    (t) => {
      const g = boot(t, reduced);
      g.tap('Play now', ...beforeLaunch);
      const reports = new Set();
      for (let i = 0; i < 25; i++) {
        assert.equal(g.text('count'), '11');
        assert.equal(g.get('lampCount').hidden, true);
        assert.equal(g.get('score').hidden, false);
        assert.equal(Number(g.text('score')), i + 2);
        noHints(g);
        g.tap(11);
        assert.ok(g.get('modal').open);
        assert.match(g.text('eyebrow'), /Client message/);
        assert.ok(!g.get('switch-11').classList.contains('done'));
        assert.match(g.text('explanation'), new RegExp(i + 2 + ' changes handled'));
        reports.add(g.text('heading'));
        g.tap('Skip');
        for (let k = 0; k < 11; k++) if (!g.get('switch-' + k).classList.contains('done')) g.tap(k);
      }
      assert.equal(reports.size, 8);
    },
  );
}
test('Rigger runs the latest price change, automatically finishes and offers another game', (t) => {
  const g = boot(t);
  g.tap('Play now', ...beforeLaunch, 11, 'Try Rigger');
  assert.ok(g.get('field').classList.contains('guided'));
  assert.equal(g.get('lampCount').hidden, false);
  assert.equal(g.get('score').hidden, true);
  for (let i = 0; i < 35 && g.text('heading') !== 'Launch on hold'; i++) g.move(3000);
  assert.match(g.text('explanation'), /thumbnail/);
  assert.equal(g.text('count'), '10');
  g.tap(11);
  assert.equal(g.text('heading'), 'Launch on hold');
  g.untilIdle();
  assert.equal(g.text('count'), '12');
  assert.equal(g.text('heading'), 'Congratulations!');
  assert.match(g.text('explanation'), /\$75 per couple/);
  g.tap('Play again');
  assert.equal(g.text('count'), '00');
  noHints(g);
});
test('Rigger can pause, cancel, restart from timeout, and win without a prior manual round', (t) => {
  const g = boot(t);
  g.tap('Try Rigger');
  g.move(2000);
  g.move(180);
  g.tap('Pause');
  g.untilIdle();
  assert.equal(g.text('count'), '02');
  g.tap('Start over', 'Play now');
  assert.equal(g.text('count'), '00');
  g.tap('Pause', 'Start over', 'Play now', 0);
  g.move(45001);
  g.tap('Try Rigger');
  g.untilIdle();
  assert.equal(g.text('heading'), 'Congratulations!');
  g.tap('Main menu', 'Try Rigger');
  g.untilIdle();
  assert.equal(g.text('count'), '12');
});
test('audio begins on play, rewind sounds distinct, and a chosen mute survives all restarts', (t) => {
  for (const action of ['Play now', 'Try Rigger']) {
    const g = boot(t, false, true);
    g.untilIdle();
    assert.deepEqual(g.voices, []);
    g.tap(action);
    assert.ok(g.voices.length > 0);
    if (action === 'Try Rigger') continue;
    assert.equal(g.voices.filter(([type]) => type === 'square').length, 3);
    g.finishIntro();
    g.tap(11);
    assert.deepEqual(g.moves, ['buzzer']);
    g.get('audio').click();
    assert.equal(g.get('audio').getAttribute('aria-pressed'), 'false');
    g.voices.length = 0;
    g.tap('Pause', 'Start over', 'Play now', 0);
    g.move(45001);
    g.tap('Try again', 'Try Rigger');
    g.untilIdle();
    assert.deepEqual(g.voices, []);
  }
  const silent = boot(t, false, true);
  silent.get('audio').click();
  silent.tap('Play now', 0, 11);
  assert.deepEqual(silent.voices, []);
  assert.deepEqual(silent.moves, []);
});

test('clock alternates after Go without input, speeds up, and stops on timeout', (t) => {
  const g = boot(t, false, true);
  g.untilIdle();
  assert.deepEqual(g.narration, []);
  g.tap('Play now');
  assert.deepEqual(g.narration, [['play', 0]]);
  g.finishIntro();
  const clicks = () => g.voices.filter(([, , hz]) => hz === 3310 || hz === 2650);
  assert.deepEqual(
    clicks().map((v) => v[2]),
    [3310],
  );
  g.move(999);
  assert.equal(clicks().length, 1);
  g.move(1);
  g.move(1000);
  assert.deepEqual(
    clicks().map((v) => v[2]),
    [3310, 2650, 3310],
  );
  const countIn = (duration) => {
    const before = clicks().length;
    for (let ms = 0; ms < duration; ms += 50) {
      g.move(50);
      if (g.get('modal').open && g.text('eyebrow').includes('Client message')) g.tap('Skip');
    }
    return clicks().length - before;
  };
  assert.equal(countIn(27000), 27);
  countIn(2000);
  assert.equal(countIn(6000), 12);
  countIn(1500);
  assert.equal(countIn(3000), 9);
  countIn(1000);
  assert.equal(countIn(2000), 10);
  g.move(510);
  assert.match(g.text('heading'), /Time’s up/);
  assert.equal(countIn(2000), 0);
  g.tap('Try again');
  assert.deepEqual(g.narration.at(-1), ['play', 0]);
  g.finishIntro();
  const n = clicks().length;
  g.move(8000);
  assert.equal(clicks().length, n + 1, 'delayed frames must never flood the speaker');
});

test('the shorter posting window drives urgency and a client message cancels the old brief', (t) => {
  const g = boot(t, false, true);
  g.play(...setup, 5);
  g.voices.length = 0;
  g.move(500);
  assert.ok(g.voices.some((v) => v[2] === 2650));
  g.tap(6);
  assert.ok(g.get('announcer').paused);
  g.voices.length = 0;
  g.move(1200);
  assert.deepEqual(g.voices, []);
  g.tap('Skip');
  assert.ok(g.get('announcer').paused);
  g.move(1100);
  assert.equal(g.text('clock'), '0:44');
});

test('the announcer follows pause, help, mute, retries and assisted takeover', (t) => {
  const g = boot(t, false, true);
  const voice = g.get('announcer');
  g.tap('Play now');
  voice.currentTime = 1.7;
  g.tap('Pause');
  assert.ok(voice.paused);
  g.voices.length = 0;
  g.move(12000);
  assert.deepEqual(g.voices, []);
  g.tap('Resume');
  assert.deepEqual(g.narration.at(-1), ['play', 1.7]);
  g.get('help').click();
  assert.ok(voice.paused);
  g.tap('Got it');
  assert.ok(!voice.paused);
  g.get('audio').click();
  assert.ok(voice.paused);
  g.voices.length = 0;
  g.move(2000);
  assert.deepEqual(g.voices, []);
  g.get('audio').click();
  assert.ok(voice.paused, 'unmuting mid-round must not restart the intro');
  g.voices.length = 0;
  g.move(1000);
  assert.ok(g.voices.length);
  g.tap('Pause', 'Start over', 'Play now');
  assert.deepEqual(g.narration.at(-1), ['play', 0]);
  g.voices.length = 0;
  voice.currentTime = 5;
  g.move(5000);
  assert.deepEqual(g.voices, []);
  g.finishIntro();
  g.voices.length = 0;
  g.tap('Try Rigger');
  assert.ok(voice.paused);
  assert.equal(voice.currentTime, 0);
  g.untilIdle();
  assert.ok(!g.voices.some((v) => [3310, 2650].includes(v[2])));
  g.tap('Main menu');
  g.get('audio').click();
  const calls = g.narration.length;
  g.tap('Play now');
  assert.equal(g.narration.length, calls);
});

test('all sound clips are local and byte-identical in the offline build', (t) => {
  const g = boot(t, false, false, null, fullPage);
  const clips = g.d.querySelectorAll('audio');
  assert.equal(clips.length, 21 + 5 * 13);
  const voiceBytes = new Set();
  for (const clip of clips) {
    const name = clip.id.replace(/^call-/, '');
    const src = clip.getAttribute('src');
    const file = (name.includes('-') ? 'voices/' : '') + name + '.mp3';
    const bytes = fs.readFileSync(__dirname + '/' + file);
    if (file.startsWith('voices/')) {
      assert.equal(clip.preload, 'none');
      // Skip the ID3 tag so differently labeled copies of one cue still fail.
      assert.equal(bytes.toString('ascii', 0, 3), 'ID3');
      const tagSize = bytes.subarray(6, 10).reduce((size, byte) => size * 128 + byte, 0);
      const audio = bytes.subarray(10 + tagSize).toString('base64');
      assert.ok(!voiceBytes.has(audio), 'Duplicate speech for ' + name);
      voiceBytes.add(audio);
    }
    assert.ok(bytes.length > 10000);
    if (name === 'ovation') {
      // The crowd and the line are mastered together. Catch a stale crowd-only asset.
      assert.ok(
        bytes.includes('Congratulations! You won by choosing Rigger! You get to survive the singularity!'),
      );
    }
    if (process.env.GAME_FILE) {
      assert.ok(src.startsWith('data:audio/mpeg;base64,'));
      assert.ok(bytes.equals(Buffer.from(src.split(',')[1], 'base64')));
    } else assert.equal(src, file);
  }
});

test('one groan per setback, bigger boos on timeout and no leaks into retries', (t) => {
  const g = boot(t, false, true);
  g.untilIdle();
  g.play(11);
  assert.deepEqual(g.reactions, []);
  g.tap(0, 1, 11, 11);
  assert.deepEqual(g.reactions, ['cheer', 'cheer', 'groan']);
  assert.deepEqual(g.moves, ['buzzer', 'kaching', 'kaching', 'buzzer', 'buzzer']);
  assert.ok(g.get('kaching').paused);
  assert.ok(!g.get('buzzer').paused);
  assert.ok(!g.get('groan').paused);
  g.move(45001);
  assert.deepEqual(g.reactions, ['cheer', 'cheer', 'groan', 'boo']);
  assert.ok(g.get('groan').paused);
  assert.ok(!g.get('boo').paused);
  g.tap('Try again');
  assert.ok(g.get('boo').paused);
  g.get('audio').click();
  g.tap(0, 11);
  g.move(45001);
  g.tap('Try Rigger');
  g.untilIdle();
  assert.deepEqual(g.reactions, ['cheer', 'cheer', 'groan', 'boo']);
});

test('all manual greens cheer, including rework, and duplicate taps do not', (t) => {
  const g = boot(t, false, true);
  g.play(0, 0, 1, 11, 1);
  assert.deepEqual(g.moves, ['kaching', 'kaching', 'buzzer', 'kaching']);
  assert.ok(g.get('buzzer').paused);
  assert.ok(!g.get('kaching').paused);
  assert.ok(!g.get('cheerc').paused);
  assert.deepEqual(g.reactions, ['cheer', 'cheer', 'groan', 'cheer']);
  g.tap(2, 3, 4, 5, 6, 'Skip', 2, 6, 5, 7);
  assert.equal(g.reactions.filter((x) => x === 'cheer').length, 12);
  assert.equal(g.text('heading'), 'Change of plans!');
  assert.deepEqual(g.calls, ['call-date', 'call-brand']);
});
test('guided groups each cheer once per green, then Launch cheers and earns the ovation', (t) => {
  const g = boot(t, false, true);
  g.tap('Try Rigger');
  assert.ok(!g.get('modal').open);
  assert.deepEqual(g.calls, ['call-rigger']);
  assert.match(g.text('message'), /Building your campaign/);
  g.finishIntro();
  g.untilIdle();
  assert.deepEqual(g.calls, ['call-rigger', 'call-date', 'call-brand', 'call-thumb']);
  assert.equal(g.text('count'), '12');
  assert.deepEqual(g.moves, []);
  assert.deepEqual(g.reactions, [...Array(18).fill('cheer'), 'ovation']);
  Object.defineProperty(g.d, 'hidden', { value: true, configurable: true });
  g.d.dispatchEvent(new g.d.defaultView.Event('visibilitychange'));
  assert.ok(g.get('ovation').paused);
});
test('a fast launch keeps the earned cheers through the next request and stops them for Rigger', (t) => {
  const g = boot(t, false, true);
  g.play(...beforeLaunch);
  g.get('cheer').currentTime = 0.18;
  g.tap(11);
  assert.equal(g.text('heading'), 'A new rate');
  assert.equal(g.get('cheer').currentTime, 0.18);
  assert.ok(!g.get('cheer').paused);
  g.tap('Try Rigger');
  assert.ok(g.get('cheer').paused);
  assert.ok(g.get('call-rate').paused);
  assert.ok(!g.get('modal').open);
  assert.equal(g.calls.at(-1), 'call-rigger');
  g.untilIdle();
  assert.equal(g.calls.at(-1), 'call-rate');
  assert.equal(g.text('heading'), 'Congratulations!');
  assert.match(g.text('explanation'), /\$75/);
});
test('two automatic changes also reach players who never find a correct move', (t) => {
  const g = boot(t, false, true);
  g.play(11);
  g.move(9999);
  assert.ok(!g.get('modal').open);
  g.move(1);
  assert.equal(g.text('heading'), 'The date moved');
  assert.equal(g.text('clock'), '0:35');
  const clip = g.get('call-date');
  Object.defineProperty(clip, 'duration', { value: 3.4 });
  clip.currentTime = 2.95;
  g.move(3100);
  assert.equal(g.text('cue'), 'Go!');
  assert.ok(g.get('modal').open);
  assert.equal(g.text('clock'), '0:35');
  g.tap(1);
  assert.equal(g.text('count'), '00');
  Object.defineProperty(clip, 'ended', { value: true });
  g.move(360);
  assert.ok(!g.get('modal').open);
  g.move(15000);
  assert.equal(g.text('heading'), 'Change of plans!');
  assert.equal(g.text('clock'), '0:20');
  assert.deepEqual(g.calls, ['call-date', 'call-brand']);
  assert.equal(g.text('score'), '00');
  g.move(3000);
  assert.ok(!g.get('modal').open);
  g.move(20001);
  assert.match(g.text('heading'), /Time’s up/);
  g.tap('Try Rigger');
  assert.ok(!g.get('modal').open);
  assert.equal(g.calls.at(-1), 'call-rigger');
});
test('muted, blocked and stalled speech always resume, without advancing a hidden tab', (t) => {
  for (const scenario of ['muted', 'blocked', 'stalled']) {
    const g = boot(t, false, scenario !== 'blocked');
    if (scenario === 'muted') g.get('audio').click();
    g.play(...first);
    const clip = g.get('call-date');
    Object.defineProperty(clip, 'duration', { value: 4 });
    Object.defineProperty(g.d, 'hidden', { value: true, configurable: true });
    g.d.dispatchEvent(new g.d.defaultView.Event('visibilitychange'));
    g.move(99000);
    assert.ok(g.get('modal').open);
    assert.ok(clip.paused);
    Object.defineProperty(g.d, 'hidden', { value: false, configurable: true });
    g.d.dispatchEvent(new g.d.defaultView.Event('visibilitychange'));
    g.move(2400);
    assert.ok(g.get('modal').open);
    g.move(600);
    if (scenario === 'stalled') {
      assert.ok(g.get('modal').open);
      g.move(5000);
    }
    assert.ok(!g.get('modal').open);
    assert.equal(g.text('clock'), '0:45');
    g.move(1000);
    assert.equal(g.text('clock'), '0:44');
  }
});
test('all ten client announcements fire in order with no clicks to dismiss', (t) => {
  const g = boot(t, false, true);
  g.play(...first);
  for (const key of [
    'date',
    'brand',
    'rate',
    'studio',
    'links',
    'music',
    'price',
    'sponsor',
    'map',
    'mugs',
  ]) {
    assert.ok(g.get('modal').open);
    assert.equal(g.calls.at(-1), 'call-' + key);
    g.move(3200);
    assert.ok(!g.get('modal').open);
    for (let i = 0; i < 11 && !g.get('modal').open; i++)
      if (!g.get('switch-' + i).classList.contains('done')) g.tap(i);
    if (!g.get('modal').open) g.tap(11);
  }
  assert.equal(g.calls.at(-1), 'call-rate');
});

test('a guided change owns the transition frame even if Pause or Help caused the tick', (t) => {
  for (const action of ['Pause', 'Help']) {
    const g = boot(t, false, true);
    g.tap('Try Rigger');
    g.finishIntro();
    for (const ms of [200, 160, 1300, 160, 1300, 1245]) g.move(ms);
    g.elapse(10);
    if (action === 'Help') g.get('help').click();
    else g.tap(action);
    assert.equal(g.text('heading'), 'The date moved');
    assert.ok(!g.get('call-date').paused);
    g.move(1000);
    assert.equal(g.text('count'), '04');
    g.move(2000);
    assert.ok(!g.get('modal').open);
    g.move(350);
    assert.equal(g.text('count'), '05');
    assert.ok(g.get('call-date').paused);
  }
});

test('tab hide crossing the timed trigger defers speech and sound until the tab returns', (t) => {
  const g = boot(t, false, true);
  g.play();
  g.move(9995);
  g.elapse(10);
  g.voices.length = 0;
  function hide(hidden) {
    Object.defineProperty(g.d, 'hidden', { value: hidden, configurable: true });
    g.d.dispatchEvent(new g.d.defaultView.Event('visibilitychange'));
  }
  hide(true);
  g.move(30000);
  assert.deepEqual(g.calls, []);
  assert.deepEqual(g.voices, []);
  assert.equal(g.text('heading'), 'The date moved');
  hide(false);
  assert.deepEqual(g.calls, ['call-date']);
  assert.ok(!g.get('call-date').paused);
  g.move(3000);
  assert.ok(!g.get('modal').open);
  assert.equal(g.text('clock'), '0:35');
});

test('the entire opening holds both boards, even if speech takes longer than expected', (t) => {
  for (const guided of [false, true]) {
    const g = boot(t, false, true);
    g.tap(guided ? 'Try Rigger' : 'Play now');
    const voice = g.get(guided ? 'call-rigger' : 'announcer');
    for (let seconds = 1; seconds <= 12; seconds++) {
      voice.currentTime = seconds;
      g.move(1000);
      assert.equal(g.d.querySelectorAll('#board button:disabled').length, 12);
      assert.equal(g.d.querySelectorAll('#board [data-live],#board .ready').length, 0);
      g.tap(0, 11);
      assert.equal(g.text('clock'), guided ? 'AUTO' : '0:45');
      assert.equal(g.text('count'), '00');
      assert.ok(!g.get('modal').open);
    }
    assert.deepEqual(g.moves, []);
    assert.deepEqual(g.reactions, []);
    assert.ok(!g.voices.some(([, , hz]) => hz === 3310 || hz === 2650));
    g.finishIntro();
    if (guided) {
      g.move(199);
      assert.equal(g.text('count'), '00');
      g.move(1);
      assert.equal(g.text('count'), '01');
    } else {
      noHints(g);
      g.tap(0);
      assert.deepEqual(g.moves, ['kaching']);
      g.move(9999);
      assert.ok(!g.get('modal').open);
      g.move(1);
      assert.equal(g.text('clock'), '0:35');
      assert.equal(g.d.querySelectorAll('#board button:disabled').length, 12);
      g.tap('Skip');
      g.move(35000);
      g.tap('Try again', 0);
      assert.equal(g.text('count'), '00');
      assert.equal(g.text('clock'), '0:45');
      assert.equal(g.d.querySelectorAll('#board button:disabled').length, 12);
    }
  }
});
test('stalled, failed or muted introductions release the board without charging time', (t) => {
  for (const reason of ['stall', 'error', 'mute']) {
    const g = boot(t, false, true);
    g.tap('Play now');
    g.move(2999);
    assert.ok(g.get('switch-0').disabled);
    if (reason === 'error') Object.defineProperty(g.get('announcer'), 'error', { value: {} });
    if (reason === 'mute') g.get('audio').click();
    g.move(reason === 'stall' ? 1 : 0);
    assert.equal(g.text('clock'), '0:45');
    assert.ok(g.get('announcer').paused);
    g.tap(0);
    assert.equal(g.text('count'), '01');
    g.get('help').click();
    assert.ok(g.get('kaching').paused);
    g.tap('Got it', 11);
    g.get('audio').click();
    assert.ok(g.get('buzzer').paused);
  }
});

test('a slow client call still gets its whole line and Go before the clock resumes', (t) => {
  const g = boot(t, false, true);
  g.play();
  g.move(10000);
  const clip = g.get('call-date');
  Object.defineProperty(clip, 'duration', { value: 3.4 });
  for (const position of [0.5, 1, 2, 3.2]) {
    clip.currentTime = position;
    g.move(4000);
    assert.ok(g.get('modal').open);
    assert.equal(g.text('clock'), '0:35');
    assert.ok(!clip.paused);
  }
  assert.equal(g.text('cue'), 'Go!');
  Object.defineProperty(clip, 'ended', { value: true });
  g.move(200);
  assert.ok(!g.get('modal').open);
  g.move(1000);
  assert.equal(g.text('clock'), '0:34');
});

test('homepage waits to show the setback, resizes, and pauses the round on scroll away', (t) => {
  const embed = {};
  const g = boot(t, false, true, embed);
  assert.ok(g.d.body.classList.contains('embedded'));
  for (const h of [684.3, 795.6, 646]) {
    embed.size(h);
    assert.equal(embed.frame.style.height, Math.ceil(h) + 'px');
  }
  embed.view(0);
  g.move(40000);
  embed.view(0.1);
  g.move(8000);
  assert.equal(g.text('count'), '07');
  embed.view(0.8);
  g.move(1550);
  assert.equal(g.text('count'), '04');
  assert.deepEqual(g.voices, []);
  g.tap('Play now');
  assert.equal(embed.scroll, 'center');
  const outside = g.d.createElement('a');
  outside.href = '#install';
  g.d.body.append(outside);
  outside.focus();
  embed.view(0);
  assert.equal(g.d.activeElement, outside);
  assert.ok(g.get('announcer').paused);
  assert.equal(g.text('heading'), 'Game paused');
  g.move(60000);
  embed.view(0.9);
  assert.ok(g.get('modal').open);
  g.tap('Resume');
  g.finishIntro();
  g.tap(0);
  embed.view(0);
  assert.ok(g.get('kaching').paused);
  assert.ok(g.get('cheer').paused);
  g.move(60000);
  embed.view(0.9);
  g.tap('Resume');
  assert.equal(g.text('clock'), '0:45');
  g.move(10000);
  assert.equal(g.text('heading'), 'The date moved');
  embed.view(0);
  assert.ok(g.get('call-date').paused);
  g.move(60000);
  assert.ok(g.get('modal').open);
  embed.view(0.001);
  g.move(15000);
  assert.ok(g.get('call-date').paused);
  assert.equal(g.text('clock'), '0:35');
  assert.ok(g.get('modal').open);
  embed.view(0.8);
  assert.ok(!g.get('call-date').paused);
  g.tap('Try Rigger');
  g.finishIntro();
  embed.view(0);
  g.move(60000);
  embed.view(1);
  assert.equal(g.text('count'), '00');
  g.tap('Resume');
  g.move(200);
  assert.equal(g.text('count'), '01');
});

test('a short landscape viewport can start the homepage teaser', (t) => {
  const embed = {};
  const g = boot(t, false, true, embed);
  embed.view(0.35, 320);
  g.move(1600);
  assert.equal(g.text('count'), '04');
});

test('the victory announcement is exclusive to automatic wins and stops on exit', (t) => {
  const g = boot(t, false, true);
  const finale = g.get('ovation');
  for (const exit of ['Play again', 'Main menu']) {
    g.tap('Try Rigger');
    g.finishIntro();
    assert.ok(finale.paused);
    const wins = () => g.reactions.filter((name) => name === 'ovation').length;
    const before = wins();
    g.untilIdle();
    assert.equal(g.text('heading'), 'Congratulations!');
    assert.equal(wins(), before + 1);
    assert.equal(finale.currentTime, 0);
    assert.ok(!finale.paused);
    // Leave during the crowd lead-in or while the announcer is speaking.
    finale.currentTime = exit === 'Play again' ? 0.6 : 4;
    g.tap(exit);
    assert.ok(finale.paused);
    assert.equal(finale.currentTime, 0);
    if (exit === 'Play again') g.finishIntro();
    g.move(8500);
    assert.equal(wins(), before + 1);
  }
});

const cast = [
  // Name, mission, first change, second change, final check, first recurring reset, later fact.
  ['Social Media Manager', 'pottery', 'The date moved', 'Change of plans!', 'Launch on hold', [2,4,5,6,7,8,9,10], '$75 per couple'],
  ['Developer', 'Pay button', 'Smaller phone', 'Missing price', 'False pass', [5,8,9,10], '320 px'],
  ['Solo Founder', 'subscription', 'Lost cents', 'Trial surprise', 'First invoice', [7,8,9], '$25'],
  ['Farmer', 'frost', 'Early freeze', 'Silent sensor', 'Mud on the lane', [5,8,10], '8 pm'],
  ['Print Shop Owner', 'festival', 'Early pickup', 'Short by 24', 'Wrong address', [5,6,8,10], '2 pm'],
  ['Science Teacher', 'pendulum', 'Count again', 'Made-up count', 'Old conclusion', [1,3,4,5,6,7,8,9,10], '20 swings'],
];
// Expected recordings in manual order, followed by the last assisted check.
const voicesByRole = {
  Developer: ['developer', 'width price import focus double zoom minimum timeout skipped swap payment', 'Pay button'],
  'Solo Founder': ['founder', 'cents trials link annual weekend discounts account expired preview fixture invoice', 'subscription price'],
  Farmer: ['farmer', 'freeze sensor cloth bench gate wind cart row forecast weights mud', 'frost'],
  'Print Shop Owner': ['printer', 'pickup stock sponsor sizes dock ink stages jam van box address', 'shirt order'],
  'Science Teacher': ['teacher', 'count missing repeat axis rounding link claim duplicate total fault conclusion', 'pendulum poster'],
};

for (const [name, [id, script, goal]] of Object.entries(voicesByRole)) {
  test(name + ' speaks all ten changes and the assisted recheck, including late takeover', (t) => {
    const g = boot(t, false, true);
    const call = (key) => 'call-' + id + '-' + key;
    const checkText = (key, text) => {
      const recording = fs.readFileSync(__dirname + '/voices/' + key.slice(5) + '.mp3');
      assert.ok(recording.includes(text), 'Recording needs updating for ' + key + ' / ' + text);
    };
    const changes = script.split(' ').map(call);
    const snag = changes.pop();
    g.click('Play now', name);
    assert.deepEqual(g.calls, [call('intro')]);
    g.finishIntro();
    g.click(...first);
    for (const [i, key] of changes.entries()) {
      assert.equal(g.calls.at(-1), key);
      checkText(key, g.get('explanation').querySelector('p').textContent);
      const voice = g.get(key);
      assert.ok(!voice.paused);
      const time = g.text('clock');
      Object.defineProperty(voice, 'duration', { value: 6 });
      voice.currentTime = 4;
      g.move(4000);
      assert.ok(g.get('modal').open, 'Long speech must hold the clock');
      assert.equal(g.text('clock'), time);
      if (i === changes.length - 1) break;
      if (i === 0) {
        Object.defineProperty(voice, 'ended', { value: true });
        g.move(2000);
      } else g.click('Skip');
      assert.ok(voice.paused);
      assert.equal(voice.currentTime, 0);
      g.click(...outstanding(g).filter((n) => i > 0 || n < 8));
      if (!g.get('modal').open) g.click(11);
    }
    g.click('Try Rigger');
    assert.ok(g.get(changes.at(-1)).paused);
    assert.ok(g.text('message').includes(goal));
    assert.equal(g.calls.at(-1), call('rigger'));
    checkText(call('rigger'), g.text('message'));
    g.finishIntro();
    for (let i = 0; i < 60 && g.text('count') !== '12'; i++) {
      g.move(3000);
      if (!g.get(snag).paused) checkText(snag, g.get('explanation').querySelector('p').textContent);
    }
    assert.equal(g.text('heading'), 'Congratulations!');
    assert.deepEqual(g.calls.slice(0, 15), [call('intro'), ...changes, call('rigger'), ...changes.slice(0, 2), snag]);
    assert.equal(g.calls.at(-1), changes.at(-1));
    assert.ok(g.calls.every((key) => key.startsWith('call-' + id + '-')));
  });
}

const outstanding = (g) =>
  Array.from({ length: 11 }, (_, i) => i).filter((i) => !g.get('switch-' + i).classList.contains('done'));

test('both entrances wait for a role, with six distinct portraits, accessible goals and cancel', (t) => {
  const g = boot(t, false, true);
  for (const action of ['Play now', 'Try Rigger']) {
    g.click(action);
    g.move(60000);
    const choices = [...g.d.querySelectorAll('.character')];
    assert.equal(g.d.activeElement, choices[0]);
    assert.equal(new Set(choices.map((b) => b.querySelector('svg').innerHTML)).size, 6);
    for (const [name, mission] of cast) {
      const b = choices.find((b) => b.textContent.includes(name));
      assert.equal(b.tagName, 'BUTTON');
      assert.ok(b.textContent.includes(mission));
    }
    assert.equal(g.text('clock'), '0:45');
    assert.deepEqual(g.calls, []);
    assert.deepEqual(g.voices, []);
    assert.ok(g.get('announcer').paused);
    if (action === 'Play now') g.click('Back');
    else g.get('modal').dispatchEvent(new g.d.defaultView.Event('cancel'));
    assert.ok(!g.get('modal').open);
    assert.equal(g.get('player').childElementCount, 0);
  }
});

for (const [name, mission, change1, change2, snag, reset, later] of cast) {
  test(name + ' gets a fresh board, a timed batch and ten repairable interruptions', (t) => {
    const g = boot(t);
    g.click('Play now', name);
    assert.equal(g.d.querySelector('.tagline').textContent, name);
    assert.ok(g.get('player').querySelector('svg'));
    assert.ok(g.text('message').includes(mission));
    assert.equal(g.d.activeElement, g.get('board'));
    const labels = [...g.d.querySelectorAll('.key .label')].map((x) => x.textContent);
    assert.equal(new Set(labels).size, 12);
    if (name !== cast[0][0]) assert.doesNotMatch(labels.join(' '), /Instagram|Facebook|YouTube|campaign/);
    g.click(0, 11);
    assert.equal(g.text('count'), '00');
    g.click(...setup, 5);
    assert.match(g.text('phase'), /deadline · 12s/);
    g.click(6);
    assert.equal(g.text('heading'), change1);
    assert.deepEqual(outstanding(g), [2,5,6,7,8,9,10]);
    g.click('Skip', 2, 5, 6, 7);
    assert.equal(g.text('heading'), change2);
    assert.deepEqual(outstanding(g), [3,4,5,6,7,8,9,10]);
    g.click('Skip', ...outstanding(g));
    const titles = new Set([change1, change2]);
    for (let turn = 0; turn < 8; turn++) {
      assert.equal(Number(g.text('score')), turn + 2);
      g.click(11);
      assert.equal(g.get('modal').open, true);
      titles.add(g.text('heading'));
      const redo = outstanding(g);
      if (turn === 0) assert.deepEqual(redo, reset);
      assert.ok(redo.length && redo.length < 11);
      g.click('Skip', ...redo);
      assert.equal(g.text('count'), '11');
      assert.equal(Number(g.text('score')), turn + 3);
      assert.doesNotMatch(g.text('message'), /undefined|\{fact\}/);
    }
    assert.equal(titles.size, 10);
    g.click(11);
    assert.deepEqual(outstanding(g), reset);
  });
  test(name + ' keeps changed facts through Rigger takeover and can change character on replay', (t) => {
    const g = boot(t, true);
    g.click('Play now', name, ...beforeLaunch, 11);
    const changes = { Developer: 5, 'Solo Founder': 3, Farmer: 4, 'Print Shop Owner': 3 };
    for (let i = 1; i < (changes[name] || 1); i++) g.click('Skip', ...outstanding(g), 11);
    const latest = g.text('heading');
    g.click('Try Rigger');
    let sawLatest = false;
    for (let i = 0; i < 48 && g.text('count') !== '12'; i++) {
      g.move(3000);
      if (g.get('modal').open && g.text('heading') === latest) sawLatest = true;
    }
    assert.ok(sawLatest);
    assert.equal(g.text('heading'), 'Congratulations!');
    assert.equal(g.text('count'), '12');
    assert.ok(g.text('explanation').includes(later));
    assert.equal(g.get('confetti').childElementCount, 0);
    g.click('Play again', name === 'Farmer' ? 'Developer' : 'Farmer');
    assert.equal(g.text('clock'), '0:45');
    assert.equal(g.text('score'), '00');
    assert.equal(g.text('count'), '00');
    assert.ok(!g.get('modal').open);
    assert.ok(g.text('message').includes(name === 'Farmer' ? 'Pay button' : 'frost'));
  });
  test(name + ' pauses on both timed changes, retries and wins automatically with the right sounds', (t) => {
    const g = boot(t, false, true);
    g.click('Play now', name);
    const intro = name === cast[0][0] ? 'announcer' : 'voices/' + voicesByRole[name][0] + '-intro';
    const recording = fs.readFileSync(__dirname + '/' + intro + '.mp3');
    const missionText = g.text('message').replace('300', 'three hundred').replace('order.', 'order!');
    assert.equal(g.text('phase'), '45 seconds · Find the order');
    assert.ok(recording.includes(
      'Prompt Panic! How many changes can you handle? Forty five seconds. Find the order! ' + missionText + ' Go!',
    ), 'Spoken instructions must match the selected character and follow the question');
    if (name !== cast[0][0]) {
      assert.ok(g.get('announcer').paused);
      assert.equal(g.calls.at(-1), 'call-' + voicesByRole[name][0] + '-intro');
      assert.equal(g.d.querySelectorAll('#board button:disabled').length, 12);
    }
    g.finishIntro();
    g.move(10000);
    assert.equal(g.text('heading'), change1);
    g.move(3000);
    assert.equal(g.text('clock'), '0:35');
    g.move(15000);
    assert.equal(g.text('heading'), change2);
    g.click('Skip', ...setup, 5);
    g.move(12001);
    assert.match(g.text('explanation'), /12-second/);
    g.click('Try again');
    assert.ok(g.text('message').includes(mission));
    g.click('Pause', 'Start over', 'Try Rigger', name);
    g.finishIntro();
    const updates = new Set();
    for (let i = 0; i < 48; i++) {
      g.move(3000);
      if (g.get('modal').open) updates.add(g.text('heading'));
    }
    assert.deepEqual([...updates], [change1, change2, snag, 'Congratulations!']);
    assert.equal(g.text('count'), '12');
    assert.equal(g.d.querySelectorAll('.key.done').length, 12);
    assert.ok(g.text('eyebrow').includes(name));
    assert.equal(g.reactions.filter((x) => x === 'ovation').length, 1);
    if (name !== cast[0][0]) {
      const [id, script] = voicesByRole[name];
      const changes = script.split(' ');
      assert.deepEqual(g.calls, [
        'intro', changes[0], changes[1], 'intro', 'rigger', changes[0], changes[1], changes.at(-1),
      ].map((key) => 'call-' + id + '-' + key));
    }
    g.click('Play again', 'Back');
    assert.ok(g.get('ovation').paused);
    assert.match(g.text('buttons'), /Play now/);
  });
}

for (const [name, turns, correction, fact, followUp, targets] of [
  ['Farmer', 5, 'Cold wind', '8 pm', 'One cart', [5, 7, 10]],
  ['Solo Founder', 4, 'Weekend offer', '$25', 'Two discounts', [5, 7, 8, 9]],
  ['Developer', 7, 'New minimum', '320 px', 'Test skipped', [8]],
  ['Print Shop Owner', 4, 'Loading dock', '2 pm', 'Wrong ink', [5, 6, 8, 10]],
  ['Social Media Manager', 2, 'A new rate', '$75', 'Wrong studio', [4, 5, 6, 7, 9, 10]],
]) {
  test(name + ' rechecks a changed fact before a later, unrelated fix', (t) => {
    const g = boot(t);
    g.click('Play now', name, ...beforeLaunch, 11);
    for (let i = 1; i < turns; i++) g.click('Skip', ...outstanding(g), 11);
    assert.equal(g.text('heading'), followUp);
    g.click('Try Rigger');
    const observed = [];
    for (let i = 0; i < 60 && g.text('count') !== '12'; i++) {
      g.move(3000);
      if (!g.get('modal').open) continue;
      if (g.text('heading') === correction) {
        assert.ok(g.text('explanation').includes(fact));
        const stale = [2, 5, 6, 7, 8, 9, 10];
        if (name === 'Social Media Manager') stale.splice(1, 0, 4);
        assert.deepEqual(outstanding(g), stale);
        observed.push(correction);
      }
      if (g.text('heading') === followUp) {
        assert.deepEqual(outstanding(g), targets);
        observed.push(followUp);
      }
    }
    assert.deepEqual(observed, [correction, followUp]);
    assert.equal(g.text('heading'), 'Congratulations!');
    assert.ok(g.text('explanation').includes(fact));
  });
}
