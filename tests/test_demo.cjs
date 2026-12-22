// Run against an empty-directory preview built with site/build.py. See site/README.md.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {JSDOM} = require('jsdom');

const root = path.join(process.env.RIGGER_PREVIEW, 'rigger');
const script = fs.readFileSync(path.join(root, 'preview.js'), 'utf8');
function preview(route = '', setup = () => {}) {
  const html = fs.readFileSync(path.join(root, route, 'index.html'), 'utf8');
  const dom = new JSDOM(html, {runScripts: 'outside-only'});
  setup(dom.window);
  dom.window.eval(script);
  return dom;
}

for (const [option, plan, result] of [
  [/keep.*19/i, /locked in \$19/, /14 trial accounts still show \$19/],
  [/agree/i, /paused automatic charges/, /require confirmation before we charge \$29.99/],
]) {
  test('Keep the transcript and trial policy across view changes ' + option, () => {
    const dom = preview();
    const doc = dom.window.document;
    const style = doc.createElement('style');
    style.textContent = fs.readFileSync(path.join(root, 'style.css'), 'utf8');
    doc.head.append(style);
    const chat = doc.querySelector('#rollout');
    const log = doc.querySelector('[role=log]');
    const evidence = doc.querySelector('#launch-record');
    const pending = evidence.textContent;
    const detail = doc.querySelector('.demo-note a');
    assert.equal(detail.hash, '#evidence');
    assert.match(pending, /14 trials/);
    const support = option.test('Let them keep the $19 price.') ? /will cost \$19/ : /wait for your confirmation/;
    const reset = doc.querySelector('#reset');
    const history = chat.querySelector('[aria-controls=conversation]');
    const visible = () => [...log.children]
      .filter(m => dom.window.getComputedStyle(m).display !== 'none')
      .map(m => m.textContent).join(' ');
    assert.equal(history.hidden, true);
    const reply = pattern => {
      const found = [...chat.querySelectorAll('.replies button')].filter(b => pattern.test(b.textContent));
      assert.equal(found.length, 1);
      found[0].click();
    };
    function mode(name) {
      const before = log.textContent;
      const control = doc.querySelector('[data-mode=' + name + ']');
      control.click();
      assert.equal(chat.dataset.view, name);
      assert.equal(doc.querySelectorAll('[data-mode][aria-pressed=true]').length, 1);
      assert.equal(control.getAttribute('aria-pressed'), 'true');
      assert.equal(log.textContent, before);
    }
    assert.equal(chat.dataset.view, 'desktop');
    const transcript = () => [...log.children].map(item => item.textContent).join(" ");
    const initial = transcript();
    assert.match(initial, /welcome email/);
    assert.match(initial, /Engineering/);
    assert.match(initial, /Billing/);
    assert.match(initial, /last launch/i);
    assert.match(initial, /14 people/);
    assert.equal(reset.hidden, true);
    mode('terminal');
    reply(option);
    assert.match(visible(), plan);
    assert.equal(detail.hash, '#trials');
    assert.match(evidence.textContent, /Awaiting approval/);
    assert.match(evidence.textContent, support);
    assert.doesNotMatch(evidence.textContent, /Live check/);
    assert.doesNotMatch(visible(), /welcome email/);
    assert.equal(history.hidden, false);
    assert.equal(history.getAttribute('aria-expanded'), 'false');
    history.click();
    assert.equal(history.getAttribute('aria-expanded'), 'true');
    assert.match(visible(), /welcome email/);
    mode('desktop');
    assert.match(visible(), /welcome email/);
    history.click();
    assert.doesNotMatch(visible(), /welcome email/);
    assert.doesNotMatch(log.textContent, /It’s live/);
    reply(/change my answer/i);
    assert.equal(transcript(), initial);
    assert.equal(detail.hash, '#evidence');
    assert.equal(evidence.textContent, pending);
    assert.equal(visible(), initial);
    assert.equal(history.hidden, true);
    mode('desktop');
    reply(option);
    mode('terminal');
    assert.doesNotMatch(visible(), /welcome email/);
    assert.match(visible(), plan);
    assert.doesNotMatch(log.textContent, /It’s live/);
    reply(/publish/i);
    mode('desktop');
    const last = log.lastElementChild.textContent;
    assert.match(last, result);
    assert.match(evidence.textContent, result);
    assert.match(evidence.textContent, support);
    assert.match(evidence.textContent, /Live check.*welcome email.*\$29\.99/);
    assert.match(visible(), result);
    assert.equal(history.getAttribute('aria-expanded'), 'false');
    history.click();
    assert.equal(visible(), transcript());
    assert.match(last, /email links again next time/);
    assert.match(last, /only to this launch/);
    assert.match(log.textContent, /Support/);
    assert.match(last, /website, app and welcome email/);
    assert.match(last, /\$29.99 checkout/);
    assert.match(last, /Existing subscribers still pay \$19/);
    assert.equal(log.querySelectorAll('.mine').length, 3);
    assert.ok(chat.querySelector('.replies a[href*="#experiment"]'));
    assert.equal(chat.querySelectorAll('.replies button').length, 0);
    assert.equal(reset.hidden, false);
    reset.click();
    assert.equal(transcript(), initial);
    assert.equal(detail.hash, '#evidence');
    assert.equal(evidence.textContent, pending);
    assert.equal(visible(), initial);
    assert.equal(history.hidden, true);
    assert.equal(chat.querySelectorAll('.replies button').length, 2);
    dom.window.close();
  });
}

test('Each exercise copies just the request and supplied facts, with a selectable fallback', async () => {
  const slugs = fs.readdirSync(path.join(root, 'examples'));
  assert.equal(slugs.length, 11);
  for (const slug of slugs) {
    let copied;
    const dom = preview('examples/' + slug, win => {
      win.navigator.clipboard = {writeText: async text => { copied = text; }};
    });
    const doc = dom.window.document;
    const button = doc.querySelector('details [data-both]');
    const request = doc.querySelector('.ask').textContent;
    const input = [...doc.querySelectorAll('.material p')].map(p => p.textContent);
    assert.ok(input.length);
    assert.equal(button.hidden, false);
    button.click();
    await Promise.resolve();
    assert.equal(copied, [request, ...input].join('\n\n'));
    dom.window.navigator.clipboard = undefined;
    button.click();
    const field = doc.querySelector('textarea');
    assert.equal(field.value, copied);
    assert.equal(field.selectionEnd, copied.length);
    dom.window.close();
  }
});

for (const route of ['', 'guide']) {
  test('The selected assistant gets exactly its prompt on /' + route, async () => {
    let text;
    const dom = preview(route, win => {
      win.navigator.clipboard = {writeText: async value => { text = value; }};
    });
    const doc = dom.window.document;
    const starter = doc.querySelector('.starter');
    const clients = [...starter.querySelectorAll('[aria-controls]')];
    assert.deepEqual(clients.map(c => c.textContent), ['Codex', 'Claude Code']);
    assert.equal(clients[0].getAttribute('aria-pressed'), 'true');
    for (const index of [1, 0]) {
      clients[index].click();
      const current = doc.getElementById(clients[index].getAttribute('aria-controls'));
      assert.equal(current.hidden, false);
      assert.equal(doc.getElementById(clients[1-index].getAttribute('aria-controls')).hidden, true);
      assert.equal(clients[index].getAttribute('aria-pressed'), 'true');
      const copy = current.querySelector('[data-copy]');
      assert.ok(copy.getAttribute('aria-label').includes(clients[index].textContent));
      copy.click();
      await new Promise(resolve => setImmediate(resolve));
      assert.equal(text, (index ? '/' : '$') + 'rigger Build me a social media team that sounds like my brand. Keep going until my first posts are ready to review.');
      assert.equal(copy.textContent, 'Copied');
    }
    dom.window.navigator.clipboard = undefined;
    const fallback = starter.querySelector('#codex-prompt [data-copy]');
    fallback.click();
    assert.equal(dom.window.getSelection().toString(), text);
    assert.match(fallback.textContent, /manually/);
    dom.window.close();
  });
}

test('One brief updates both posts, while manual edits stay separate', () => {
  for (const route of ['', 'guide']) {
    const dom = preview(route);
    const demo = dom.window.document.querySelector('.social-demo');
    const [manual, team] = demo.querySelectorAll('.clients button');
    assert.deepEqual([manual.textContent, team.textContent], ['Without Rigger', 'With Rigger']);
    const copy = () => [...demo.querySelectorAll('.post-copy:not([hidden])')].map(p => p.textContent);
    const edit = channel => demo.querySelector('[data-edit="' + channel + '"]').click();
    const original = copy();
    assert.equal(original.length, 2);
    assert.match(original[0], /shirts/);
    assert.match(original[1], /correction/);
    assert.equal(team.getAttribute('aria-pressed'), 'true');
    edit('all');
    const revised = copy();
    assert.match(revised[0], /4 out of 6/);
    assert.match(revised[1], /zero/);
    manual.click();
    assert.equal(manual.getAttribute('aria-pressed'), 'true');
    assert.equal(demo.querySelector('#with-rigger').hidden, true);
    assert.deepEqual(copy(), original);
    edit('x');
    assert.deepEqual(copy(), [revised[0], original[1]]);
    edit('linkedin');
    assert.deepEqual(copy(), revised);
    edit('x');
    assert.deepEqual(copy(), [original[0], revised[1]]);
    team.click();
    assert.deepEqual(copy(), revised);
    edit('all');
    assert.deepEqual(copy(), original);
    dom.window.close();
  }
});

test('The same five specialists work from separate chats or a shared brief', () => {
  for (const route of ['', 'guide']) {
    const dom = preview(route);
    const doc = dom.window.document;
    const roles = id => [...doc.querySelectorAll(id + ' .crew-list b')].map(n => n.textContent);
    assert.equal(roles('#with-rigger').length, 5);
    assert.deepEqual(roles('#without-rigger'), roles('#with-rigger'));
    assert.equal(doc.querySelectorAll('#without-rigger .wires path').length, 5);
    assert.ok(doc.querySelector('#with-rigger .gather'));
    for (const hub of doc.querySelectorAll('.social-demo .hub')) {
      assert.ok(hub.querySelector('.spot').nextElementSibling.textContent.trim());
    }
    dom.window.close();
  }
});

test('The illustrated handoffs and source records work without JavaScript', () => {
  const stages = new Set();
  const slugs = fs.readdirSync(path.join(root, 'examples'));
  for (const route of ['', 'guide', ...slugs.map(slug => 'examples/' + slug)]) {
    const dom = new JSDOM(fs.readFileSync(path.join(root, route, 'index.html'), 'utf8'));
    const doc = dom.window.document;
    const ids = [...doc.querySelectorAll('[id]')].map(node => node.id);
    assert.equal(ids.length, new Set(ids).size, route);
    for (const ref of doc.querySelectorAll('svg use')) {
      assert.ok(doc.querySelector(ref.getAttribute('href')), route + ' missing ' + ref.outerHTML);
    }
    if (route.startsWith('examples/')) {
      const flow = doc.querySelector('.flow');
      const pictures = [...flow.querySelectorAll('li > .spot')];
      assert.equal(pictures.length, 6);
      assert.equal(flow.querySelectorAll('.handoff').length, 5);
      assert.equal(flow.closest('details'), null);
      for (const picture of pictures) {
        assert.equal(picture.getAttribute('aria-hidden'), 'true');
        assert.ok(picture.nextElementSibling.textContent.trim());
      }
      const reader = flow.querySelector('.remember').nextElementSibling;
      assert.ok(reader.classList.contains('step-' + flow.className.split('rule-')[1]));
      assert.ok(flow.querySelector('.owner + .delivery'));
      stages.add(pictures.map(svg => svg.querySelector('use').getAttribute('href')).join());
      const records = doc.querySelector('details.records');
      assert.equal(records.open, false);
      records.querySelector('summary').click();
      assert.equal(records.open, true);
      assert.equal(records.querySelectorAll('li .source').length, 3);
      assert.ok(records.querySelector('.finish .source'));
      assert.ok(doc.querySelector('details:not(.records) [data-both]'));
    } else {
      for (const id of ['without-rigger', 'with-rigger']) {
        const panel = doc.getElementById(id);
        assert.ok(!panel.hidden && !panel.querySelector('strong').hidden);
        assert.equal(panel.querySelectorAll('.crew-list li .spot').length, 5);
      }
      assert.equal(doc.querySelectorAll('.post-copy:not([hidden])').length, 2);
      assert.equal(doc.querySelectorAll('.edit-line:not([hidden])').length, 0);
      assert.ok(doc.querySelector('.batch-source a'));
      if (!route) assert.equal(doc.querySelectorAll('.route .spot').length, 3);
    }
    dom.window.close();
  }
  assert.equal(stages.size, slugs.length);
});

test('The homepage offers the arcade, a readable comparison and direct installation', () => {
  const dom = preview();
  const doc = dom.window.document;
  const section = doc.querySelector(doc.querySelector('a[href="#prompt-panic"]').hash);
  const games = doc.querySelectorAll('iframe');
  assert.equal(games.length, 1);
  const game = games[0];
  assert.ok(section.contains(game));
  assert.match(game.title, /Prompt Panic/);
  assert.match(game.title, /choose a character/);
  const invitation = section.querySelector('.challenge').textContent;
  for (const role of ['developer', 'farmer', 'solo founder', 'social media manager', 'print shop owner', 'science teacher'])
    assert.ok(invitation.includes(role));
  assert.match(invitation, /45 seconds/);
  assert.doesNotMatch(invitation, /for your approval/);
  assert.equal(game.getAttribute('loading'), 'lazy');
  const file = fs.readFileSync(path.join(root, game.getAttribute('src')), 'utf8');
  const arcade = new JSDOM(file);
  const cabinet = arcade.window.document;
  assert.equal(cabinet.querySelector('meta[name=robots]').content, 'noindex,nofollow');
  assert.equal(cabinet.querySelectorAll('audio[src^="data:audio/"]').length, 21 + 5 * 13);
  assert.ok(cabinet.querySelector('[aria-label="Campaign switches"]'));
  assert.equal(doc.querySelectorAll('#board').length, 0);
  const details = section.querySelector('details');
  assert.ok(!details.open && details.querySelector('.social-demo'));
  details.querySelector('summary').click();
  assert.ok(details.open);
  for (const link of [doc.querySelector('a[href="#start"]'), section.querySelector('a[href="#install"]')]) {
    const install = doc.querySelector(link.hash);
    assert.match(install.textContent, /npx skills add/);
    assert.equal(install.closest('details'), null);
    install.focus();
    assert.equal(doc.activeElement, install);
    assert.ok(!install.contains(game));
  }
  const guide = preview('guide');
  assert.equal(guide.window.document.querySelector('iframe'), null);
  assert.ok(guide.window.document.querySelector('.social-demo'));
  for (const view of [arcade, guide, dom]) view.window.close();
});
