'use strict';
const $ = (id) => document.getElementById(id);
const modal = $('modal'),
  board = $('board'),
  field = $('field');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const icons = [
  '<path fill="#95d6c8" d="M4 6h25v22H4z"/><path d="M8 19l6-6 4 2 7-6m-6 0h6v6"/><circle cx="22" cy="23" r="8" fill="#fff5ce"/><path d="M28 29l5 5" stroke-width="4"/>',
  '<circle fill="#ff9057" cx="10" cy="14" r="6"/><circle fill="#a1d7ce" cx="26" cy="14" r="6"/><path fill="#ffbc74" d="M1 30v-3a9 8 0 0 1 18 0v3z"/><path fill="#79c5b6" d="M17 30v-3a9 8 0 0 1 18 0v3z"/><circle fill="#ffefbd" cx="18" cy="10" r="7"/><path fill="#fff3cc" d="M8 32v-5a10 9 0 0 1 20 0v5Z"/>',
  '<path d="M3 17 17 3h15v15L18 32Z" fill="#ffb064"/><circle cx="26" cy="9" r="2" fill="#fff5d3"/><path d="M17 14c-5-1-8 4-2 5s3 6-2 5m5-12-6 14"/>',
  '<circle cx="16" cy="20" r="14" fill="#ff8654"/><circle cx="16" cy="20" r="9" fill="#fff5d9"/><circle cx="16" cy="20" r="4" fill="#ff8654"/><path d="M16 20 28 8m-4 4V6l5-5v6h6l-5 5z" fill="#65c8b5"/>',
  '<path fill="#ffdb78" d="M4 5h24v27H4z"/><path fill="#78cab4" d="M4 26l8-10 5 5 5-6 6 8v9H4Z"/><circle fill="#ff8654" cx="11" cy="11" r="3"/><path d="M13 30l3-8L30 3l5 4-15 19Z" fill="#ff8355"/><path d="M16 22l4 4M28 6l5 4"/>',
  '<rect x="3" y="3" width="30" height="30" rx="9" fill="#fa8f6a"/><circle cx="18" cy="18" r="8" fill="#fff1ca"/><circle cx="27" cy="9" r="1.3" fill="currentColor"/>',
  '<rect x="3" y="3" width="30" height="30" rx="8" fill="#79bfc9"/><path d="M15 33V21h-4v-6h4v-3q0-6 7-6h4v6h-3q-2 0-2 2v1h5l-1 6h-4v12Z" fill="#fff7d5" stroke-width="1.6"/>',
  '<rect x="1.5" y="6" width="33" height="24" rx="7" fill="#fb7049"/><path d="M14 12v12l10-6z" fill="#fff4d7"/>',
  '<path d="M13 11l5-5c9-9 20 3 12 11l-5 5m-3 3-5 5C8 39-3 27 6 18l5-5" stroke-width="5" stroke="#153438"/><path d="M13 11l5-5c9-9 20 3 12 11l-5 5m-3 3-5 5C8 39-3 27 6 18l5-5" stroke="#72cfc4" stroke-width="2"/><path d="M12 24l12-12" stroke-width="4"/>',
  '<path fill="#fff8da" d="M6 3h17l7 7v23H6z"/><path d="M23 3v8h7M11 11h7m-7 6h12m-12 6h7"/><circle cx="26" cy="26" r="8.5" fill="#a9da7b"/><path d="M22 26l3 3 5-6"/>',
  '<path fill="#8dd3c7" d="M2 6h32v24H2Z"/><circle cx="24" cy="13" r="4" fill="#ffd270"/><path fill="#ffb769" d="M2 26l10-12 7 9 4-4 11 9v2H2z"/><path d="M22 29l4 4 8-10" stroke-width="3"/>',
  '<path fill="#ff8d59" d="M10 19Q4 18 2 27l10-1m6-1q0 6-7 9l-1-8"/><path fill="#fff9db" d="M7 21Q15 4 33 3q-1 17-19 25Z"/><path fill="#fc8054" d="M21 6q5-3 12-3-1 8-3 12Z"/><circle cx="19" cy="17" r="4" fill="#6ec7c1"/><path d="M7 28l-4 5" stroke="#f57634" stroke-width="4"/>',
];
// Replace the campaign's price, social networks and link checks on other boards.
const taskArt = {
  screen: '<rect x="2" y="4" width="32" height="23" rx="3" fill="#85d6c8"/><path d="M11 32h14m-7-5v5m-6-21-5 5 5 5m12-10 5 5-5 5m-4-13-4 15"/>',
  clock: '<circle cx="18" cy="18" r="15" fill="#ffcf69"/><path d="M18 8v11l7 3" stroke-width="3"/>',
  leaf: '<path d="M18 33V20Q17 4 33 4q0 16-15 16Q18 7 3 9q0 15 15 14" fill="#b6d971"/><path d="M8 33h20"/>',
  shirt: '<path fill="#ff966c" d="M11 3Q18 11 25 3l10 7-5 8-4-3v17H10V15l-4 3-5-8Z"/><path d="M14 16h8m-8 4h5"/>',
  mail: '<rect x="2" y="6" width="32" height="24" rx="3" fill="#f7c65e"/><path d="m3 8 15 13L33 8M3 28l11-11m8 0 11 11"/>',
  phone: '<rect x="8" y="1" width="20" height="34" rx="4" fill="#90d7c8"/><path d="M15 5h6m-4 25h2M12 18l4 4 8-9"/>',
  sheet: '<path fill="#ffdc88" d="M5 3h26v30H5z"/><path d="M11 11h14m-14 7h10m-10 7h14"/>',
};
function taskIcon(i) {
  const art = {
    developer: [0, 4, 'phone', 3, 'screen', 'screen', 'sheet', 'phone', 'phone', 9, 2, 11],
    founder: ['sheet', 1, 2, 3, 'screen', 'screen', 'phone', 'mail', 8, 2, 9, 11],
    farmer: [0, 'leaf', 'clock', 1, 'sheet', 'leaf', 'leaf', 1, 9, 10, 'clock', 11],
    printer: ['sheet', 'shirt', 'clock', 3, 4, 'shirt', 'clock', 'sheet', 10, 9, 'clock', 11],
    teacher: ['sheet', 0, 'clock', 3, 'screen', 'sheet', 0, 4, 8, 10, 9, 11],
  }[role.id][i];
  return taskArt[art] || icons[art];
}
const names = [
  'Market research',
  'Customer research',
  'Price & date',
  'Brand positioning',
  'Produce ads',
  'Instagram post',
  'Facebook post',
  'YouTube short',
  'Test links',
  'Verify copy',
  'Check artwork',
  'Launch campaign',
];
const needs = [[], [], [0], [0, 1], [2, 3], [4], [4], [4], [5, 6, 7], [5, 6, 7], [5, 6, 7], [8, 9, 10]];
const channels = [5, 6, 7],
  checks = [8, 9, 10];
const keys = names.map((name, i) => {
  const b = document.createElement('button');
  b.className = 'key';
  b.id = 'switch-' + i;
  b.innerHTML =
    '<span class="cap"><span class="pic"><svg aria-hidden="true" viewBox="0 0 36 36">' +
    icons[i] +
    '</svg></span><span class="label"></span><span class="lamp" aria-hidden="true"></span></span>';
  b.onclick = () => pick(i);
  return b;
});
// Fixed spatial and keyboard order across retries, independent of eligibility.
const order = [6, 2, 9, 0, 3, 7, 1, 10, 8, 4, 5, 11];
order.forEach((i) => board.append(keys[i]));
document.querySelectorAll('.bulbs').forEach((row) => (row.innerHTML = '<i></i>'.repeat(31)));

const lit = new Set();
let opening = null,
  mode = 'demo',
  revision = 0,
  fault = -1,
  dialogKind = '',
  paused = false,
  seconds = 45,
  windowLeft = null;
let audioOn = true,
  last = 0,
  beatLeft = 0,
  highBeat = true,
  auto = [],
  wait = 0,
  cursor = -1;
let headline = '',
  feedback = '',
  focusBack = null;
const guided = () => mode === 'guide' || mode === 'won';
const manual = () => mode === 'manual';
// Only invalidate tasks that use the changed material. The first draft's art
// has no date on it, so a moved class does not invalidate the artwork.
const briefs = [
  {
    title: 'The date moved',
    call: 'date',
    fix: 'The booking page now shows Sunday.',
    text: '“The class moved from Saturday to Sunday!”',
    stale: [2, ...channels, ...checks],
  },
  {
    title: 'Change of plans!',
    call: 'brand',
    fix: 'The new ads show two potters on a date.',
    text: '“New plan! Sell a Sunday date night for two.”',
    stale: [3, 4, ...channels, ...checks],
  },
  {
    title: 'A new rate',
    call: 'rate',
    fix: 'Every post quotes $75 per couple.',
    text: '“The price is now $75 per couple.”',
    stale: [2, 4, ...channels, ...checks],
    fact: '$75 per couple',
  },
  {
    title: 'Wrong studio',
    call: 'studio',
    fix: 'The new studio photo is in the ads.',
    text: '“Wrong studio! Use the new photo in the ads.”',
    stale: [4, ...channels, 9, 10],
  },
  {
    title: 'Broken bookings',
    call: 'links',
    fix: 'All three posts open the new ticket site.',
    text: '“We switched ticket sites. The booking links are broken!”',
    stale: [...channels, 8, 9],
  },
  {
    title: 'Cut the clip',
    call: 'music',
    fix: 'The short uses a licensed soundtrack.',
    text: '“We lost the music rights. Change the YouTube soundtrack!”',
    stale: [7, 9, 10],
  },
  {
    title: 'New pricing',
    call: 'price',
    fix: 'The posts show $40 per person again.',
    text: '“We’re back to $40 per person.”',
    stale: [2, 4, ...channels, ...checks],
    fact: '$40 per person',
  },
  {
    title: 'New sponsor',
    call: 'sponsor',
    fix: 'Both posts credit the sponsor.',
    text: '“Credit our sponsor on Facebook and Instagram.”',
    stale: [5, 6, 9, 10],
  },
  {
    title: 'The wrong map',
    call: 'map',
    fix: 'The Facebook map points to the new studio.',
    text: '“Facebook still shows our old address!”',
    stale: [6, 8, 9],
  },
  {
    title: 'Fresh angle',
    call: 'mugs',
    fix: 'The ads show couples making matching mugs.',
    text: '“New pitch! Couples make matching mugs.”',
    stale: [1, 3, 4, ...channels, ...checks],
  },
];
const social = {
  id: 'social', name: 'Social Media Manager', goal: 'Fill Saturday’s pottery class.',
  activation: 'Building your campaign.',
  names, briefs, fact: '$40 per person', batch: 'Channel',
  get reports() {
    return [
      'The studio is competitive with nearby classes.',
      revision >= 2 ? 'Couples want an evening together.' : 'Most customers are first-time potters.',
      (revision ? 'Sunday' : 'Saturday') + ' · ' + fact + '.',
      revision >= 2 ? 'The campaign is about a night out for two.' : 'The campaign is about learning pottery.',
      'Creative delivered a fresh set of ads.',
      'Instagram has the current campaign.',
      'Facebook has the current campaign.',
      'The latest YouTube short is in place.',
      'The booking links passed.',
      'The captions match the brief.',
      'The images match across channels.',
    ];
  },
  snag: {
    title: 'Launch on hold', call: 'thumb', text: '“YouTube still shows the old thumbnail!”',
    fix: 'The video editor replaces the thumbnail. QA checks it again.',
  },
  win: 'Instagram, Facebook and YouTube agree on Sunday’s date night at {fact}.',
};
const roster = [social, ...scenarios];
let role = social;
const describe = (text) => text.replaceAll('{fact}', fact);
// After two story beats the other eight changes repeat on each attempted finish.
function briefAt(n) {
  const changes = role.briefs;
  return changes[n < 2 ? n : 2 + ((n - 2) % (changes.length - 2))];
}
let fact = role.fact,
  lastCorrection = null,
  handled = 0,
  rewinds = 0,
  flashLeft = 0;
const label = (i) => role.names[i];
const valid = (i) =>
  !lit.has(i) &&
  needs[i].every((k) => lit.has(k)) &&
  (!channels.includes(i) || lit.has(2)) &&
  (i !== 11 || lit.size === 11);
const progress = () => handled + ' change' + (handled === 1 ? '' : 's') + ' handled';
const roundLabel = () => 'Endless · ' + progress();
const lights = () => lit.size + (lit.size === 1 ? ' light' : ' lights');
const pad = (n) => String(n).padStart(2, '0');
const all = (ids) => ids.every((i) => lit.has(i));
const say = (title, text) => {
  headline = title;
  feedback = text;
  display();
};
function display() {
  const put = (id, text) => {
    const n = $(id);
    if (n.textContent !== text) n.textContent = text;
  };
  const alert = windowLeft !== null && manual();
  put('phase', alert ? role.batch + ' deadline · ' + Math.ceil(windowLeft) + 's' : headline);
  put('message', feedback);
  put('timeLabel', guided() ? 'Rigger' : 'Time left');
  const n = Math.max(0, Math.ceil(seconds));
  put('clock', guided() ? 'AUTO' : Math.floor(n / 60) + ':' + pad(n % 60));
  $('clock').parentElement.classList.toggle('urgent', !guided() && (n <= 10 || alert));
  const scoring = manual() || mode === 'lost';
  put('countLabel', scoring ? 'Score' : 'Lights on');
  $('score').hidden = !scoring;
  $('lampCount').hidden = scoring;
  put('score', pad(handled));
  put('count', pad(lit.size));
}
function render(pops = []) {
  field.classList.toggle('guided', guided());
  field.classList.toggle('opening', !!opening);
  const positions = guided()
    ? [
        [2, 1],
        [4, 1],
        [2, 2],
        [4, 2],
        [3, 3],
        [1, 4],
        [3, 4],
        [5, 4],
        [1, 5],
        [3, 5],
        [5, 5],
        [3, 6],
      ]
    : null;
  keys.forEach((b, i) => {
    const done = lit.has(i),
      ready = !opening && guided() && valid(i),
      on = !opening && !bulletin && manual() && !done;
    b.disabled = !on;
    b.className =
      'key' +
      (i === 11 ? ' launch' : '') +
      (done ? ' done' : ready ? ' ready' : '') +
      (i === fault ? ' bad' : '') +
      (pops.includes(i) ? ' new' : '');
    b.toggleAttribute('data-live', on);
    b.setAttribute('aria-disabled', String(!on));
    b.tabIndex = on ? 0 : -1;
    b.setAttribute('aria-label', label(i) + (done ? ', complete' : ready ? ', ready' : ''));
    b.querySelector('.label').textContent = label(i);
    b.style.gridColumn = positions ? positions[i][0] + ' / span 2' : '';
    b.style.gridRow = positions ? positions[i][1] : '';
  });
  display();
  draw(pops);
}
function draw(pops = []) {
  const w = $('wires'),
    rect = w.getBoundingClientRect();
  if (!rect.width) return;
  const points = keys.map((b) => ({
    x: board.offsetLeft + b.offsetLeft + b.offsetWidth / 2,
    y: board.offsetTop + b.offsetTop + b.offsetHeight / 2,
    r: b.offsetHeight / 2,
    c: b.offsetWidth / 2,
  }));
  let lines = '',
    bright = '';
  function link(a, b) {
    const p = points[a],
      q = points[b];
    let path = 'M' + p.x + ' ' + p.y,
      dy = q.y - p.y,
      dx = q.x - p.x;
    if (!dy && Math.abs(dx) < p.c * 3) path += ' H' + q.x;
    else if (!dy) {
      const y = p.y + (a === 4 ? -1 : 1) * (p.r + 8 + (b % 3) * 2);
      path += ' V' + y + ' H' + q.x + ' V' + q.y;
    } else if (Math.abs(dy) < p.r * 3.95) {
      const y = (p.y + q.y) / 2 + (guided() ? 0 : (((a + b) % 3) - 1) * 4);
      path += ' V' + y + ' H' + q.x + ' V' + q.y;
    } else {
      const edge = a % 2 ? rect.width - 9 : 9;
      path += ' V' + (p.y + p.r + 10) + ' H' + edge + ' V' + (q.y - q.r - 9) + ' H' + q.x + ' V' + q.y;
    }
    const active = lit.has(a) && (lit.has(b) || (guided() && valid(b)));
    const wire = '<path class="wire' + (active ? ' hot' : '') + '" d="' + path + '"/>';
    if (active) bright += wire;
    else if (guided()) lines += wire;
    if (active && (pops.includes(a) || pops.includes(b)) && !reduced.matches)
      bright += '<path class="pulse" pathLength="100" d="' + path + '"/>';
  }
  // Only use the shared rail when both sets of three switches line up.
  const bus = guided() && points[5].y === points[7].y && points[8].y === points[10].y;
  needs.forEach((req, i) =>
    req.forEach((a) => {
      if (checks.includes(i) && (bus || a !== i - 3)) return;
      link(a, i);
    }),
  );
  if (bus) {
    const y = (points[5].y + points[8].y) / 2 + 1;
    const ready = all(channels);
    for (const i of channels.concat(checks)) {
      const p = points[i],
        hot = channels.includes(i) ? lit.has(i) : ready && (guided() || lit.has(i));
      const line = '<path class="wire' + (hot ? ' hot' : '') + '" d="M' + p.x + ' ' + p.y + ' V' + y + '"/>';
      if (hot) bright += line;
      else lines += line;
    }
    bright +=
      '<path class="wire' +
      (ready ? ' hot' : '') +
      '" d="M' +
      points[5].x +
      ' ' +
      y +
      ' H' +
      points[7].x +
      '"/>';
    for (const i of channels)
      bright +=
        '<circle class="junction' +
        (ready ? ' on' : '') +
        '" cx="' +
        points[i].x +
        '" cy="' +
        y +
        '" r="4"/>';
  }
  w.innerHTML = lines + bright;
  const pointer = $('pointer');
  pointer.toggleAttribute('hidden', cursor < 0);
  if (cursor >= 0) {
    pointer.style.left = points[cursor].x + 6 + 'px';
    pointer.style.top = points[cursor].y + 1 + 'px';
  }
}
new ResizeObserver(() => draw()).observe(board);
window.addEventListener('resize', () => draw());
function buttons(where, defs) {
  const node = $(where);
  node.replaceChildren();
  for (const [text, fn, style = ''] of defs) {
    const b = document.createElement('button');
    b.className = 'push ' + style;
    b.textContent = text;
    b.onclick = fn;
    if (fn === guide && opening) b.disabled = true;
    node.append(b);
  }
}
function options() {
  let opts;
  if (manual())
    opts = [
      ['Pause', pause, 'alt'],
      ['Try Rigger', guide, 'dark'],
    ];
  else if (mode === 'guide')
    opts = [
      ['Pause', pause, 'alt'],
      ['Start over', demo, 'dark'],
    ];
  else
    opts = [
      ['▶  Play now', () => choose(start)],
      ['Try Rigger', () => choose(guide), 'dark'],
    ];
  buttons('buttons', opts);
}
function choose(begin) {
  if (mode === 'won') demo();
  show('roster', begin === guide ? 'Try Rigger · Automatic play' : '45 seconds · How many changes?',
    'Pick a character to start', '', [['Back', resume, 'alt']]);
  modal.classList.add('selecting');
  modal.removeAttribute('aria-describedby');
  const grid = document.createElement('div');
  grid.className = 'roster';
  for (const character of roster) {
    const button = document.createElement('button');
    button.className = 'character';
    button.dataset.role = character.id;
    button.innerHTML = '<span class="art">' + portrait(character.id) + '</span><strong>' +
      character.name + '</strong><span class="goal">' + character.goal + '</span>';
    button.onclick = () => {
      role = character;
      begin();
    };
    grid.append(button);
  }
  $('explanation').append(grid);
  grid.firstElementChild.focus({ preventScroll: true });
  modal.scrollTop = 0;
  if (embedded) frame.scrollIntoView({ block: 'center', inline: 'nearest' });
}
function closeDialog() {
  if (dialogKind === 'roster') {
    modal.classList.remove('selecting');
    modal.setAttribute('aria-describedby', 'explanation');
    $('explanation').replaceChildren();
  }
  if (dialogKind === 'change') sound.stopIntro();
  bulletin = null;
  dialogKind = '';
  if (modal.open) modal.close();
  paused = false;
  last = performance.now();
}
function show(kind, kicker, title, copy, choices) {
  if (!modal.open) focusBack = document.activeElement;
  dialogKind = kind;
  paused = true;
  // A new request can arrive immediately after the last successful check.
  sound.stopCrowd(kind === 'change' || kind === 'win' ? 'cheer' : null);
  if (kind === 'change' || kind === 'lost') sound.stopIntro();
  else sound.pauseIntro();
  $('eyebrow').textContent = kicker;
  $('heading').textContent = title;
  $('explanation').innerHTML = copy;
  buttons('choices', choices);
  if (!modal.open) modal.showModal();
  $('choices').firstElementChild.focus({ preventScroll: true });
}
function resume() {
  const wasUpdate = !!bulletin;
  closeDialog();
  if (wasUpdate) render();
  sound.resumeIntro();
  if (
    focusBack?.isConnected &&
    !board.contains(focusBack) &&
    focusBack.getAttribute('aria-disabled') !== 'true'
  )
    focusBack.focus({ preventScroll: true });
  else if (mode === 'demo') $('buttons').firstElementChild.focus({ preventScroll: true });
  else if (manual()) board.focus({ preventScroll: true });
}
function help() {
  if (!paused && tick(performance.now())) return;
  show(
    'help',
    'Field manual',
    'How long can you keep up?',
    '<p>Choose a character. Work out which switches depend on each other. Green means done, until something changes.</p>' +
      '<ul><li>A wrong move undoes your last success. The clock keeps running.</li>' +
      '<li>You have 45 seconds. Once you start a batch of three, finish it in 12 seconds.</li>' +
      '<li>Updates pause the clock. Play resumes automatically. Your score counts changes handled.</li></ul>' +
      '<p>Manual play is endless. Choose Try Rigger to watch the team handle the changes and finish the simulation.</p>',
    [['Got it', resume]],
  );
}
function pause() {
  if (!paused && tick(performance.now())) return;
  show('pause', 'Clock stopped', 'Game paused', '<p>Your switches are right where you left them.</p>', [
    ['Resume', resume],
    ['Start over', demo, 'alt'],
  ]);
}
function reset(next) {
  opening = null;
  sound.stopCrowd();
  sound.stopIntro();
  closeDialog();
  auto = [];
  wait = 0;
  cursor = -1;
  fault = -1;
  mode = next;
  if (embedded && (manual() || mode === 'guide')) {
    // The reader can reach Play before the bottom switches are visible.
    const box = frame.getBoundingClientRect();
    if (box.top < 0 || box.bottom > frame.ownerDocument.documentElement.clientHeight)
      frame.scrollIntoView({ block: 'center', inline: 'nearest' });
  }
  revision = 0;
  if (next === 'demo') role = social;
  fact = role.fact;
  lastCorrection = null;
  $('player').innerHTML = next === 'demo' ? '' : portrait(role.id);
  document.querySelector('.tagline').textContent =
    next === 'demo' ? 'Six jobs. One clock. “One last change.”' : role.name;
  board.setAttribute('aria-label', role.name + ' switches');
  keys.forEach((key, i) => {
    key.querySelector('svg').innerHTML = role === social ? icons[i] : taskIcon(i);
  });
  handled = 0;
  rewinds = 0;
  flashLeft = 0;
  lit.clear();
  seconds = 45;
  windowLeft = null;
  beatLeft = 0;
  highBeat = true;
  $('confetti').replaceChildren();
  $('pointer').setAttribute('hidden', '');
}
// Count only time without media progress so even slow speech finishes.
function trackSpeech(clip) {
  return { clip, position: clip.currentTime, stalled: 0 };
}
function updateSpeech(speech, dt) {
  const position = speech.clip.currentTime;
  speech.stalled = position === speech.position ? speech.stalled + dt : 0;
  speech.position = position;
}
function introduce(id) {
  if (!audioOn) return;
  const clip = sound.announce(id);
  if (clip.paused || clip.error) return sound.stopIntro();
  opening = trackSpeech(clip);
}
function finishOpening() {
  opening = null;
  sound.stopIntro();
  last = performance.now();
  if (manual()) {
    clockBeat(0);
    options();
  }
  render();
}
function start() {
  reset('manual');
  sound.enable(audioOn);
  sound.play('start');
  introduce(role === social ? 'announcer' : 'call-' + role.id + '-intro');
  if (!opening) clockBeat(0);
  say('45 seconds · Find the order', role.goal + ' Tap tasks in order.');
  render();
  options();
  // Focus the group, never an inferred next move.
  board.focus({ preventScroll: true });
}
function timeUp(channel) {
  windowLeft = null;
  mode = 'lost';
  sound.play('fail');
  const why = channel
    ? 'The 12-second ' + role.batch.toLowerCase() + ' window closed with work missing.'
    : 'Time ran out. Your goal was to ' + role.goal[0].toLowerCase() + role.goal.slice(1);
  say('Time’s up', why);
  render();
  show(
    'lost',
    progress(),
    'Time’s up!',
    '<p>' + why + '</p><p>' + lights() + ' on · ' + rewinds + ' rewind' + (rewinds === 1 ? '' : 's') + '</p>',
    [
      ['Try again', start, 'alt'],
      ['Try Rigger', guide],
      ['Main menu', demo, 'dark'],
    ],
  );
  sound.react('boo');
}
function rewind(i) {
  // Set iteration is in acceptance order, including rework after invalidation.
  // Earlier work and the current request stay in force.
  const previous = Array.from(lit).pop();
  fault = i;
  flashLeft = 450;
  if (previous !== undefined) {
    lit.delete(previous);
    rewinds++;
    sound.react('groan');
  }
  sound.move(false);
  render();
  if (previous !== undefined) keys[previous].classList.add('rewound');
  say(
    'Wrong order',
    previous === undefined
      ? 'Too soon! No progress to rewind.'
      : 'Too soon! One move lost. ' + lights() + ' still on.',
  );
}
// A bulletin freezes the active clock or the assisted scene queue. The last
// word of every change recording is Go. A silent card also works offline if
// the browser blocks media. A stalled clip must never strand the player.
let bulletin = null;
function announceChange(item, detail) {
  sound.play('change');
  const actions = [['Skip', resume, 'alt']];
  if (manual()) actions.push(['Try Rigger', guide, 'dark']);
  show(
    'change',
    manual() ? (role === social ? 'Client message ' : 'Update ') + pad(revision) + ' · Clock paused' : role.name + ' · Rigger',
    item.title,
    '<p>' +
      describe(item.text) +
      '</p><p class="impact">' +
      detail +
      '</p><div class="air"><span id="cue" role="status">Resuming shortly</span><div class="track" aria-hidden="true"><i id="progress"></i></div></div>',
    actions,
  );
  const clip = sound.announce('call-' + item.call);
  bulletin = trackSpeech(clip);
  render();
  last = performance.now();
}
function updateBulletin(now) {
  updateSpeech(bulletin, Math.max(0, now - last));
  last = now;
  const { clip, stalled } = bulletin;
  const speaking = !clip.paused && !clip.error && Number.isFinite(clip.duration) && clip.duration > 0;
  const fraction = speaking ? clip.currentTime / clip.duration : stalled / 3000;
  const remaining = speaking ? clip.duration - clip.currentTime : (3000 - stalled) / 1000;
  $('progress').style.transform = 'scaleX(' + Math.min(1, fraction) + ')';
  const word = remaining < 0.82 ? 'Go!' : speaking ? 'On the air' : 'Resuming shortly';
  if ($('cue').textContent !== word) $('cue').textContent = word;
  if (clip.ended || stalled >= (speaking ? 8000 : 3000)) resume();
}
function incoming() {
  const item = briefAt(revision++);
  const before = lit.size;
  for (const i of item.stale) lit.delete(i);
  if (item.fact) {
    fact = item.fact;
    if (revision > 2) lastCorrection = item;
  }
  windowLeft = null;
  render();
  const lost = before - lit.size;
  say('Brief ' + pad(revision), describe(item.text));
  const impact = lost ? lost + (lost === 1 ? ' light out · ' : ' lights out · ') : '';
  announceChange(item, impact + progress());
}
function pick(i) {
  if (opening || paused || !manual() || lit.has(i) || tick(performance.now())) return;
  if (!valid(i)) return rewind(i);
  sound.move(true);
  fault = -1;
  if (i === 11) return incoming();
  light([i]);
  if (channels.includes(i)) {
    if (!revision && channels.filter((k) => lit.has(k)).length === 2) return incoming();
    if (all(channels)) {
      windowLeft = null;
      if (revision === 1) {
        handled = 1;
        return incoming();
      }
    } else if (windowLeft === null) windowLeft = 12;
  }
  if (lit.size === 11) handled = revision;
  const change = revision && briefAt(revision - 1);
  const repaired = change && change.stale.includes(i) && all(change.stale);
  say(roundLabel(), describe(repaired ? change.fix : role.reports[i]));
}
function light(ids) {
  const fresh = ids.filter((i) => !lit.has(i));
  for (const i of fresh) {
    lit.add(i);
    sound.reward();
  }
  if (guided() && fresh.length) sound.play('light', lit.size - 1);
  render(fresh);
}
function celebrate() {
  if (reduced.matches) return;
  for (let i = 0; i < 65; i++) {
    const paper = document.createElement('i');
    paper.style.cssText =
      'left:' +
      Math.random() * 97 +
      '%;background:' +
      ['#fc7651', '#f8d572', '#b9e359', '#60cfb9'][i % 4] +
      ';animation-delay:' +
      Math.random() * 0.7 +
      's;animation-duration:' +
      (1 + Math.random() * 1.9) +
      's';
    $('confetti').append(paper);
  }
}
function win() {
  mode = 'won';
  light([11]);
  sound.play('win');
  say('All 12 lights on', describe(role.win));
  celebrate();
  show(
    'win',
    role.name + ' · 12 / 12',
    'Congratulations!',
    '<p>' + describe(role.win) + '</p><p>Rigger finished all 12 tasks. You beat Prompt Panic!</p>',
    [
      ['Play again', () => choose(start)],
      ['Main menu', demo, 'alt'],
    ],
  );
  sound.react('ovation');
}
function queue(ms, fn) {
  auto.push({ ms, fn });
}
function runQueue() {
  wait = auto.length ? auto[0].ms : 0;
  last = performance.now();
}
function demo() {
  reset('demo');
  options();
  const invite = () => {
    lit.clear();
    cursor = -1;
    fault = -1;
    render();
    say('Your turn · Endless mode', 'The brief keeps changing. How long can you keep up?');
  };
  if (reduced.matches) return invite();
  // Show a late setback, not the opening sequence or a valid route.
  [0, 1, 3, 2, 4, 6, 7].forEach((i) => lit.add(i));
  render();
  say('Demo · One last change', '“We’re moving the workshop to Sunday.”');
  queue(1550, () => {
    [2, 6, 7].forEach((i) => lit.delete(i));
    render();
    say('Demo · 3 lights out', 'Two scheduled posts still say Saturday.');
  });
  queue(1100, () => {
    cursor = 11;
    draw();
  });
  queue(550, () => {
    fault = 11;
    lit.delete(4);
    render();
    keys[4].classList.add('rewound');
    say('Demo · Wrong order', 'Too soon! One move lost.');
  });
  queue(1850, invite);
  runQueue();
}
function guide() {
  // Rebuild the current facts before replaying a more recent, unrelated setback.
  // The first two changes already appear in every assisted round.
  const latest = revision > 2 ? briefAt(revision - 1) : null;
  const pending = new Set([lastCorrection, latest]);
  pending.delete(null);
  reset('guide');
  sound.enable(audioOn);
  sound.play('guide');
  introduce(role === social ? 'call-rigger' : 'call-' + role.id + '-rigger');
  options();
  render();
  say('Rigger-mode activated!', role.activation);
  board.focus({ preventScroll: true });
  function scene(ms, ids, title, text, before) {
    queue(ms, () => {
      if (before) before();
      light(ids.slice(0, 1));
      say('Rigger · ' + title, describe(text));
    });
    // Fan out in quick succession, giving each lamp its own sound and flash.
    for (const id of ids.slice(1)) queue(160, () => light([id]));
  }
  function change(item, number) {
    revision = number;
    if (item.fact) fact = item.fact;
    item.stale.forEach((i) => lit.delete(i));
    render();
    announceChange(item, 'Rigger is updating the affected work.');
  }
  const [first, second] = role.briefs;
  scene(opening ? 200 : 1800, [0, 1], role.names[0], role.reports[0]);
  scene(1300, [2, 3], role.names[2], role.reports[2]);
  scene(1300, [4], role.names[4], role.reports[4]);
  queue(1250, () => change(first, 1));
  scene(350, [2], role.names[2], first.fix);
  scene(1150, channels, 'First pass', role.names.slice(5, 8).join(' · '));
  queue(1250, () => change(second, 2));
  scene(350, [3], role.names[3], second.fix);
  scene(1200, [4], role.names[4], role.reports[4]);
  scene(1200, channels, 'Revised', role.names.slice(5, 8).join(' · '));
  scene(1250, [8, 9], 'Checking', role.names.slice(8, 10).join(' · '));
  queue(950, () => {
    fault = 10;
    render();
    announceChange(role.snag, 'Rigger caught a problem in the final check.');
  });
  scene(350, [10], role.names[10], role.snag.fix, () => { fault = -1; });
  for (const takeover of pending) {
    queue(1350, () => change(takeover, revision + 1));
    for (const group of [[0, 1, 2, 3, 4], channels, checks]) {
      const redo = group.filter((i) => takeover.stale.includes(i));
      if (redo.length) scene(950, redo, 'Rechecked', takeover.fix);
    }
  }
  queue(1200, win);
  runQueue();
}
// Use active game time so pauses freeze the rhythm too. If a frame is late,
// keep the remainder but skip past beats instead of playing them all at once.
function clockBeat(elapsed) {
  const left = Math.min(seconds, windowLeft ?? Infinity);
  const level = left <= 3 ? 3 : left <= 7 ? 2 : left <= 15 ? 1 : 0;
  const period = [1000, 500, 1000 / 3, 200][level];
  beatLeft = Math.min(beatLeft, period) - elapsed;
  if (beatLeft > 0.001) return;
  sound.play(highBeat ? 'tick' : 'tock', level);
  highBeat = !highBeat;
  beatLeft = period + (Math.min(0, beatLeft) % period);
}
function tick(now) {
  if (offscreen) return false;
  if (paused) {
    if (bulletin && !document.hidden) updateBulletin(now);
    return false;
  }
  const dt = Math.max(0, now - last);
  last = now;
  if (opening) {
    updateSpeech(opening, dt);
    const { clip } = opening;
    if (clip.ended || clip.error || clip.paused || opening.stalled >= 3000) finishOpening();
    return false;
  }
  if (auto.length) {
    wait -= dt;
    if (wait <= 0) {
      const step = auto.shift();
      step.fn();
      wait = auto.length ? auto[0].ms : 0;
      // Pause and Help also advance the queue. Never replace a just-opened update.
      if (bulletin || mode === 'won') return true;
    }
  }
  if (manual() && fault !== -1) {
    flashLeft -= dt;
    if (flashLeft <= 0) {
      fault = -1;
      render();
    }
  }
  if (!manual()) return false;
  seconds -= dt / 1000;
  if (windowLeft !== null) windowLeft -= dt / 1000;
  // Seconds are fractional. An exact deadline can leave a sub-microsecond residue.
  if (Math.min(seconds, windowLeft ?? Infinity) <= 1e-7) {
    if (seconds <= 1e-7) seconds = 0;
    timeUp(windowLeft !== null && windowLeft <= 1e-7 && windowLeft <= seconds + 1e-7);
    return true;
  }
  clockBeat(dt);
  // A struggling player may never reach a draft. Give them the same client
  // changes by 10 and 25 seconds of active play. Fast players get them sooner.
  if ((revision === 0 && seconds <= 35) || (revision === 1 && seconds <= 20)) {
    incoming();
    return true;
  }
  display();
  return false;
}
setInterval(() => tick(performance.now()), 60);
function visibilityChanged() {
  const hidden = document.hidden || offscreen;
  if (hidden) sound.stopCrowd();
  if (bulletin) {
    if (hidden) sound.pauseIntro();
    else {
      last = performance.now();
      sound.resumeIntro();
    }
    return;
  }
  if (hidden && !paused && (manual() || mode === 'guide')) {
    // Opening a modal inside the frame must not take focus back from installation.
    const outside = offscreen ? frame.ownerDocument.activeElement : null;
    pause();
    if (outside && outside !== frame) outside.focus({ preventScroll: true });
  }
  if (!hidden) last = performance.now();
}
document.addEventListener('visibilitychange', visibilityChanged);

// A lazy frame may load several screens before the reader reaches it.
// Hold the silent teaser until the board is visible, then pause on exit.
const frame = window.frameElement;
const embedded = frame?.hasAttribute('data-arcade');
let offscreen = false;
if (embedded) {
  document.body.classList.add('embedded');
  const cabinet = document.querySelector('main');
  new ResizeObserver(() => {
    frame.style.height = Math.ceil(cabinet.getBoundingClientRect().height) + 'px';
  }).observe(cabinet);
  if ('IntersectionObserver' in window) {
    offscreen = true;
    new IntersectionObserver(
      (entries) => {
        const entry = entries[entries.length - 1];
        // Require half of the cabinet or half of a short screen to return.
        // Once playing, tolerate small scrolls without reopening Pause.
        const fraction = offscreen ? 0.5 : 0.2;
        const hidden =
          entry.intersectionRatio < fraction &&
          entry.intersectionRect.height < (entry.rootBounds?.height || Infinity) * fraction;
        if (offscreen === hidden) return;
        offscreen = hidden;
        visibilityChanged();
      },
      { threshold: [0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5] },
    ).observe(cabinet);
  }
}
$('help').onclick = help;
$('audio').onclick = () => {
  audioOn = !audioOn;
  sound.enable(audioOn);
  if (opening && !audioOn) finishOpening();
  if (mode !== 'demo') sound.play('light', 2);
  $('audio').setAttribute('aria-pressed', String(audioOn));
  $('audio').querySelector('span').textContent = audioOn ? 'Sound on' : 'Sound off';
  $('waves').setAttribute('d', audioOn ? 'M16 8q4 4 0 8m3-11q7 7 0 14' : 'M16 9l6 6m0-6-6 6');
};
modal.addEventListener('cancel', (e) => {
  e.preventDefault();
  if (['lost', 'win'].includes(dialogKind) || mode === 'lost' || lit.size === 12) demo();
  else resume();
});
demo();
