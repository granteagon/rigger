for (const button of document.querySelectorAll('[data-copy]')) {
  if (!navigator.clipboard) continue;
  button.hidden = false;
  button.addEventListener('click', async () => {
    const code = button.previousElementSibling;
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = 'Copied';
    } catch {
      window.getSelection().selectAllChildren(code);
      button.textContent = 'Selected';
    }
    setTimeout(() => { button.textContent = 'Copy'; }, 2200);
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
