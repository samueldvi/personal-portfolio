const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');

const project = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(project, 'script.js'), 'utf8');

function render({page = 'gateway', pathname = '/', hash = '', search = '', languages = [], language = '', saved = null, storageBlocked = false} = {}) {
  const redirects = [];
  const stored = {};
  const links = ['it', 'en', 'fr'].map((code) => ({
    dataset: {language: code},
    href: `${code}/`,
    classList: {add() {}},
    addEventListener(type, callback) {
      assert.equal(type, 'click');
      this.click = callback;
    },
    querySelector(selector) {
      assert.equal(selector, 'strong');
      return {textContent: {it: 'Italiano', en: 'English', fr: 'Français'}[code]};
    },
  }));
  const hint = {dataset: {legacyHint: 'Legacy URL', suggestedTemplate: 'Suggested: {language}'}, textContent: ''};
  const document = {
    documentElement: {dataset: {}, classList: {add() {}}, removeAttribute() {}},
    body: {dataset: {page}},
    getElementById(id) { return id === 'languageHint' ? hint : null; },
    querySelectorAll(selector) {
      if (selector === '[data-language]' || selector === '.language-card[data-language]') return links;
      return [];
    },
    querySelector(selector) {
      const code = /^\[data-language="(it|en|fr)"\]$/.exec(selector)?.[1];
      return links.find((link) => link.dataset.language === code) || null;
    },
  };
  const window = {
    location: {pathname, hash, search, replace(target) { redirects.push(target); }},
  };
  const localStorage = {
    getItem(key) {
      if (storageBlocked) throw new Error('Storage unavailable');
      return key === 'portfolio-language' ? saved : null;
    },
    setItem(key, value) {
      if (storageBlocked) throw new Error('Storage unavailable');
      stored[key] = value;
    },
  };
  vm.runInNewContext(source, {document, window, navigator: {languages, language}, localStorage});
  return {redirects, stored, links, hint};
}

test('manual language choice takes precedence over browser preferences', () => {
  const page = render({saved: 'fr', languages: ['it-IT', 'en-US']});
  assert.deepEqual(page.redirects, ['/fr/']);
});

test('root uses the first supported language anywhere in navigator.languages', () => {
  const page = render({languages: ['de-DE', 'es-ES', 'it-CH', 'fr-FR'], language: 'en-US'});
  assert.deepEqual(page.redirects, ['/it/']);
});

test('root falls back to navigator.language, then English', () => {
  assert.deepEqual(render({languages: [], language: 'fr-CH'}).redirects, ['/fr/']);
  assert.deepEqual(render({saved: 'xx', languages: ['de-DE', 'fr-CH']}).redirects, ['/fr/']);
  assert.deepEqual(render({saved: 'xx', languages: ['de-DE', 'es-ES'], language: 'de-DE'}).redirects, ['/en/']);
  assert.deepEqual(render({languages: ['it-IT'], storageBlocked: true}).redirects, ['/it/']);
});

test('legacy root fragments map to localized routes without losing the query string', () => {
  const page = render({saved: 'fr', hash: '#contact', search: '?from=old'});
  assert.deepEqual(page.redirects, ['/fr/contact/?from=old']);
  assert.equal(page.links.find((link) => link.dataset.language === 'it').href, 'it/contact/');
  assert.deepEqual(render({saved: 'en', hash: '#future'}).redirects, ['/en/#future']);
});

test('localized pages and paths other than the neutral root never auto-redirect', () => {
  for (const pathname of ['/it/', '/en/projects/', '/fr/writing/example/']) {
    assert.deepEqual(render({page: 'home', pathname, saved: 'en'}).redirects, []);
  }
  assert.deepEqual(render({page: 'writing', pathname: '/en/writing/english-only/', saved: 'fr'}).redirects, []);
  assert.deepEqual(render({pathname: '/index.html', saved: 'it'}).redirects, []);
});

test('root replacement cannot loop on the resulting localized URL', () => {
  const first = render({saved: 'it'}).redirects;
  assert.deepEqual(first, ['/it/']);
  assert.deepEqual(render({page: 'home', pathname: first[0], saved: 'it'}).redirects, []);
});

test('manual language links persist the selected language', () => {
  const page = render({page: 'home', pathname: '/en/'});
  page.links.find((link) => link.dataset.language === 'fr').click();
  assert.equal(page.stored['portfolio-language'], 'fr');
  const privateMode = render({page: 'home', pathname: '/en/', storageBlocked: true});
  assert.doesNotThrow(() => privateMode.links.find((link) => link.dataset.language === 'it').click());
});

test('generated root keeps accessible HTML language links for visitors without JavaScript', () => {
  const html = fs.readFileSync(path.join(project, 'public', 'index.html'), 'utf8');
  for (const language of ['it', 'en', 'fr']) {
    assert.match(html, new RegExp(`<a class="language-card" href="${language}/" data-language="${language}" hreflang="${language}" lang="${language}"`));
  }
});

test('indexable root has its own canonical and three absolute hreflang targets', () => {
  const source = `import build_pages\nfrom unittest.mock import patch\nwith patch.object(build_pages, 'ORIGIN', 'https://samuelokotako.com'):\n print(build_pages.root_landing())`;
  const html = execFileSync('python3', ['-B', '-c', source], {cwd: project, encoding: 'utf8'});
  assert.match(html, /<link rel="canonical" href="https:\/\/samuelokotako\.com\/">/);
  for (const language of ['it', 'en', 'fr']) {
    assert.match(html, new RegExp(`<link rel="alternate" hreflang="${language}" href="https://samuelokotako.com/${language}/">`));
  }
  assert.match(html, /<link rel="alternate" hreflang="x-default" href="https:\/\/samuelokotako\.com\/">/);
});

test('an untranslated article switches to the target language archive', () => {
  const source = `import build_pages\nfrom unittest.mock import patch\nwith patch.object(build_pages, 'ARTICLES', [{'slug':'english-only','languages':['en']} ]):\n print(build_pages.language_switch('en', 'writing', slug_value='english-only'))`;
  const html = execFileSync('python3', ['-B', '-c', source], {cwd: project, encoding: 'utf8'});
  assert.match(html, /href="\/en\/writing\/english-only\/"/);
  assert.match(html, /href="\/it\/writing\/"/);
  assert.match(html, /href="\/fr\/writing\/"/);
  assert.doesNotMatch(html, /href="\/(?:it|fr)\/writing\/english-only\/"/);
});
