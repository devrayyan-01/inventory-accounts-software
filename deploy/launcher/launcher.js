const companies = document.getElementById('companies');
const arrow = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>';

function showMessage(message) {
  const paragraph = document.createElement('p');
  paragraph.textContent = message;
  companies.replaceChildren(paragraph);
}

async function loadCompanies() {
  try {
    const response = await fetch('/companies.json', { cache: 'no-store' });
    if (!response.ok) throw new Error('Company directory unavailable');
    const directory = await response.json();
    if (!Array.isArray(directory)) throw new Error('Invalid company directory');

    const cards = document.createDocumentFragment();
    for (const entry of directory) {
      if (!entry || typeof entry.name !== 'string' || !entry.name.trim() ||
          typeof entry.host !== 'string' ||
          !/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.localhost$/.test(entry.host)) continue;

      const card = document.createElement('a');
      card.href = `http://${entry.host}${location.port ? `:${location.port}` : ''}/login`;
      const mark = document.createElement('span');
      mark.className = 'company-mark';
      mark.setAttribute('aria-hidden', 'true');
      const logo = new Image();
      logo.alt = '';
      logo.referrerPolicy = 'no-referrer';
      logo.addEventListener('load', () => mark.append(logo), { once: true });
      logo.src = new URL('/api/method/distribution_suite.company_branding.company_logo', card.href).href;
      const label = document.createElement('span');
      const name = document.createElement('strong');
      name.textContent = entry.name.trim();
      label.append(name);
      card.append(mark, label);
      card.insertAdjacentHTML('beforeend', arrow);
      cards.append(card);
    }
    if (!cards.childElementCount) return showMessage('No companies are available yet.');
    companies.replaceChildren(cards);
  } catch {
    showMessage('Could not load companies. Reload this page to try again.');
  }
}

loadCompanies();
window.addEventListener('pageshow', (event) => {
  if (event.persisted) loadCompanies();
});
