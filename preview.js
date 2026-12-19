// With scripts off, all labeled views remain readable in source order.
for (const group of document.querySelectorAll('.starter, .team-controls')) {
  const chooser = group.querySelector('.clients');
  const panels = [...group.querySelectorAll(':scope > [id]')];
  function select(selected) {
    panels.forEach((panel, i) => {
      panel.hidden = panel !== selected;
      chooser.children[i].setAttribute('aria-pressed', String(panel === selected));
    });
  }
  for (const panel of panels) {
    const label = panel.querySelector('strong');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = label.textContent;
    button.setAttribute('aria-controls', panel.id);
    button.addEventListener('click', () => select(panel));
    chooser.append(button);
    label.hidden = true;
  }
  select(panels.find(panel => panel.hasAttribute('data-default')) || panels[0]);
  chooser.hidden = false;
}

// Each approach keeps its own edits while the visitor compares the same drafts.
for (const demo of document.querySelectorAll('.social-demo')) {
  function renderPosts() {
    const active = demo.querySelector('.team-controls > [id]:not([hidden])');
    for (const post of demo.querySelectorAll('[data-post]')) {
      const edit = active.querySelector(`[data-edit="all"], [data-edit="${post.dataset.post}"]`);
      const [original, revised] = post.querySelectorAll('.post-copy');
      original.hidden = edit.getAttribute('aria-pressed') === 'true';
      revised.hidden = !original.hidden;
    }
  }
  for (const button of demo.querySelectorAll('[data-edit]')) {
    const label = button.textContent;
    button.closest('.edit-line').hidden = false;
    button.setAttribute('aria-pressed', 'false');
    button.addEventListener('click', () => {
      const undo = button.getAttribute('aria-pressed') === 'true';
      button.setAttribute('aria-pressed', String(!undo));
      button.textContent = undo ? label : label.replace('Update', 'Reset');
      renderPosts();
    });
  }
  demo.querySelector('.clients').addEventListener('click', renderPosts);
}

for (const button of document.querySelectorAll('[data-copy]')) {
  const code = button.previousElementSibling;
  const client = button.closest('.starter')?.querySelector('[aria-controls="' + button.parentElement.parentElement.id + '"]');
  const description = client ? 'Copy ' + client.textContent + ' prompt' : 'Copy ' + code.textContent.split('\n')[0].slice(0, 48);
  button.setAttribute('aria-label', description);
  button.hidden = false;
  let restore;
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'Copied';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = 'Selected · copy manually';
    }
    button.setAttribute('aria-label', button.textContent);
    clearTimeout(restore);
    restore = setTimeout(() => {
      button.textContent = 'Copy';
      button.setAttribute('aria-label', description);
    }, 2500);
  });
}

// Without JavaScript every example remains readable in source order.
for (const walk of document.querySelectorAll('[data-walk]')) {
  const chooser = walk.querySelector('.choices');
  const drafts = Array.from(walk.querySelectorAll('article'));
  function show(selected) {
    drafts.forEach((draft, i) => {
      draft.hidden = i !== selected;
      chooser.children[i].setAttribute('aria-pressed', String(i === selected));
    });
  }
  drafts.forEach((draft, i) => {
    const button = document.createElement('button');
    button.textContent = draft.querySelector('h3').textContent;
    button.setAttribute('aria-controls', draft.id);
    button.addEventListener('click', () => show(i));
    chooser.append(button);
  });
  walk.querySelector('.drafts').setAttribute('aria-live', 'polite');
  show(0);
  chooser.hidden = false;
}

for (const button of document.querySelectorAll('[data-both]')) {
  const box = button.closest('.inputbox');
  const parts = [...box.querySelectorAll('.ask, .material p')];
  const label = button.textContent;
  button.hidden = false;
  button.addEventListener('click', async () => {
    const text = parts.map(p => p.textContent).join('\n\n');
    try {
      await navigator.clipboard.writeText(text);
      button.textContent = 'Copied request + sample material';
    } catch {
      let field = box.querySelector('textarea');
      if (!field) {
        field = document.createElement('textarea');
        field.rows = 7;
        field.style.width = '100%';
        field.setAttribute('aria-label', 'Request and sample material');
        field.readOnly = true;
        box.insertBefore(field,button);
      }
      field.value = text;
      field.select();
      button.textContent = 'Selected both · press Ctrl or ⌘ + C';
    }
    setTimeout(() => {button.textContent = label}, 2500);
  });
}

(() => {
 const chat = document.querySelector('#demo .rollout');
 if (!chat) return;
 const log = chat.querySelector('.thread');
 const replies = chat.querySelector('.replies');
 const reset = chat.querySelector('#reset');
 const historyButton = chat.querySelector('.history');
 // Keep the current exchange in view without trapping the reader in a scrolling pane.
 function showHistory(expanded) {
   const previous = Array.from(log.children).slice(0, -2);
   historyButton.hidden = !previous.length;
   historyButton.setAttribute('aria-expanded', String(expanded));
   historyButton.textContent = expanded ? 'Hide earlier messages' : 'Show earlier messages';
   for (const message of previous) message.hidden = !expanded;
 }
 historyButton.addEventListener('click', () => {
   showHistory(historyButton.getAttribute('aria-expanded') !== 'true');
 });
 const modes = document.querySelector('.display-mode');
 modes.hidden = false;
 for (const button of modes.querySelectorAll('button')) {
   button.addEventListener('click', () => {
     chat.dataset.view = button.dataset.mode;
     for (const choice of modes.querySelectorAll('button')) {
       choice.setAttribute('aria-pressed', String(choice === button));
     }
   });
 }
 const opening = Array.from(log.children);
 const policies = {
   keep: {
     reply: 'Let them keep the $19 price.',
     support: 'Your Pro plan will cost $19 a month after your trial ends.',
     plan: 'Billing locked in $19 for those 14 trials. Support updated the reply they’ll get.',
     result: 'All 14 trial accounts still show $19.'
   },
   ask: {
     reply: 'Ask them first. Charge $29.99 only if they agree.',
     support: 'Would you like to continue at $29.99 a month? We’ll wait for your confirmation before charging you.',
     plan: 'Billing paused automatic charges for those 14 trials. Support drafted an email asking them to accept $29.99.',
     result: 'The 14 trial accounts require confirmation before we charge $29.99.'
   }
 };
 function say(mine, ...lines) {
   const entry = document.createElement('div');
   entry.className = mine ? 'message mine' : 'message';
   const who = document.createElement('b');
   who.textContent = mine ? 'You' : 'Rigger';
   entry.append(who);
   for (const line of lines) {
     const bubble = document.createElement('p');
     bubble.textContent = line;
     entry.append(bubble);
   }
   log.append(entry);
 }
 function offer(options, initial = false) {
   const links = options.map(([label, act]) => {
     const el = document.createElement(typeof act === 'string' ? 'a' : 'button');
     el.textContent = label;
     if (el.tagName === 'A') el.href = act;
     else {
       el.type = 'button';
       el.addEventListener('click', act);
     }
     return el;
   });
   replies.replaceChildren(...links);
   replies.hidden = false;
   showHistory(false);
   if (!initial) {
     links[0].focus({preventScroll:true});
     const rect = chat.getBoundingClientRect();
     if (rect.top < 0 || rect.bottom > innerHeight) {
       chat.scrollIntoView({block: rect.height < innerHeight - 36 ? 'nearest' : 'end', behavior:'instant'});
     }
   }
 }
 const record = document.getElementById('launch-record');
 const back = document.getElementById('return-demo');
 const workLink = document.querySelector('.demo-note a');
 const original = record.firstElementChild;
 const chooseLabel = back.textContent;
 function showDecision(policy, released) {
   const status = document.createElement('strong');
   status.textContent = released ? 'Released in the demo' : 'Preview · Awaiting approval';
   const billing = document.createElement('p');
   billing.textContent = policy.result;
   const reply = document.createElement('p');
   reply.textContent = 'Support → “' + policy.support + '”';
   const paths = document.createElement('p');
   paths.textContent = (released ? 'Live check' : 'Test checkout') + ' · Website, app and welcome email → $29.99 for new signups.';
   record.replaceChildren(status, billing, reply, paths);
   workLink.href = '#trials';
   workLink.textContent = 'See the billing terms and support reply ↓';
   back.textContent = released ? 'Back to the conversation ↑' : 'Review the release ↑';
 }
 function begin(initial = false) {
   reset.hidden = true;
   record.replaceChildren(original);
   back.textContent = chooseLabel;
   if (!initial) {
     workLink.href = '#evidence';
     workLink.textContent = 'See the team’s work ↓';

     for (const message of opening) message.hidden = false;
     log.replaceChildren(...opening);
   }
   offer(Object.values(policies).map(policy => [policy.reply, () => prepare(policy)]), initial);
 }
 function prepare(policy) {
   reset.hidden = false;
   showDecision(policy, false);
   say(true, policy.reply);
   say(false, policy.plan, 'We fixed the email link and updated the site and app. QA tested all three paths to checkout. New signups see $29.99 and existing subscribers keep $19. Ready to go live in the demo?');
   offer([['Yes, publish the change.', () => {
     showDecision(policy, true);
     say(true, 'Yes, publish the change.');
     say(false, 'It’s live. QA checked the website, app and welcome email again. All three lead to the $29.99 checkout. Existing subscribers still pay $19.', policy.result,
       'We’ll check email links again next time. Your trial policy applies only to this launch.');
     offer([['How Rigger shares a decision →', 'guide/memory/#experiment']]);
   }], ['Change my answer about trials', () => begin()]]);
 }
 reset.addEventListener('click', () => begin());
 begin(true);
})();
