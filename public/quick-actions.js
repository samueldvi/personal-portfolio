/* Optional actions for published case studies; direct links remain available. */
(function () {
  const dialog = document.getElementById('quickDialog');
  const close = document.getElementById('quickClose');
  const context = document.getElementById('quickContext');
  const caseLink = document.getElementById('quickCase');
  const githubLink = document.getElementById('quickGithub');
  const copy = document.getElementById('quickCopy');
  const status = document.getElementById('quickStatus');
  if (!dialog?.showModal || !close || !context || !caseLink || !githubLink || !copy || !status) return;
  let returnFocus = null;
  document.querySelectorAll('[data-quick-url]').forEach((trigger) => {
    trigger.addEventListener('click', () => {
      const url = trigger.dataset.quickUrl;
      if (!/^\/(it|en|fr)\/projects\/[a-z0-9-]+\/$/.test(url)) return;
      returnFocus = trigger;
      caseLink.href = url;
      context.textContent = trigger.dataset.quickTitle || '';
      const github = trigger.dataset.quickGithub || '';
      githubLink.hidden = !/^https:\/\/github\.com\/[a-z0-9-]+\/[a-z0-9-]+\/?$/i.test(github);
      if (!githubLink.hidden) githubLink.href = github;
      status.textContent = '';
      dialog.showModal();
      close.focus();
    });
  });
  close.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener('close', () => returnFocus?.focus());
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(new URL(caseLink.href, location.href).href);
      status.textContent = status.dataset.success;
    } catch (_) {
      status.textContent = status.dataset.error;
    }
  });
  document.documentElement.classList.add('quick-ready');
}());
