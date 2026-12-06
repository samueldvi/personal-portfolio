(() => {
  const input = document.getElementById('writingSearch');
  const status = document.getElementById('writingSearchStatus');
  if (!input || !status) return;
  const cards = [...document.querySelectorAll('[data-article-card]')];
  const script = document.currentScript;
  const noResults = script?.dataset.noResults || '';
  const resultsLabel = script?.dataset.results || '';
  const normalize = (value) => String(value || '').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').toLocaleLowerCase();
  input.addEventListener('input', () => {
    const query = normalize(input.value.slice(0, 120).trim());
    let visible = 0;
    for (const card of cards) {
      const match = normalize(card.dataset.search).includes(query);
      card.hidden = !match;
      if (match) visible += 1;
    }
    status.textContent = visible ? `${visible} ${resultsLabel}` : noResults;
  });
})();
