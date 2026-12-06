const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {normalize, findResults, isSafeSearchUrl} = require('../site-search.js');

const root = path.resolve(__dirname, '..');

test('search ignores case and accents and requires every query word', () => {
  const entries = [
    {title: 'Gouvernance des données', description: 'Qualité des données', type: 'Projet'},
    {title: 'Data Pipeline', description: 'Governance with PostgreSQL', type: 'Case study'},
  ];
  assert.equal(normalize('  ÉTUDES  '), 'etudes');
  assert.deepEqual(findResults(entries, ' GOUVERNANCE  DONNÉES '), [entries[0]]);
  assert.deepEqual(findResults(entries, 'governance POSTGRESQL'), [entries[1]]);
  assert.deepEqual(findResults(entries, 'not-present'), []);
});

test('title matches rank ahead of description matches', () => {
  const entries = [
    {title: 'Projects', description: 'Find a data pipeline', type: 'Page'},
    {title: 'Data Pipeline', description: 'A project', type: 'Case study'},
  ];
  assert.deepEqual(findResults(entries, 'data'), [entries[1], entries[0]]);
  assert.equal(findResults(Array(20).fill(entries[0]), '').length, 12);
});

test('search query is bounded and HTML-like text is treated as plain text', () => {
  const entries = [{title: '<script>alert(1)</script>', description: 'électronique 東京', type: 'Case study'}];
  assert.deepEqual(findResults(entries, '<script>'), entries);
  assert.deepEqual(findResults(entries, 'ELECTRONIQUE'), entries);
  assert.deepEqual(findResults(entries, '東京'), entries);
  assert.deepEqual(findResults(entries, 'x'.repeat(10000)), []);
});

test('search links accept only exact same-language static routes', () => {
  for (const route of ['/en/', '/en/projects/', '/en/projects/governance/', '/en/#home-hackathon']) {
    assert.equal(isSafeSearchUrl(route, 'en'), true, route);
  }
  for (const route of ['javascript:alert(1)', '//evil.example/en/', '/en//evil.example/', '/en/%2f%2fevil/', '/en/../it/', '/fr/projects/', '/en/projects/?next=https://evil.example', '/en/projects/#x<svg>']) {
    assert.equal(isSafeSearchUrl(route, 'en'), false, route);
  }
});

test('generated indexes contain published local routes and no drafts or private surfaces', () => {
  const projects = JSON.parse(fs.readFileSync(path.join(root, 'content/projects.json'), 'utf8'));
  for (const language of ['it', 'en', 'fr']) {
    const entries = JSON.parse(fs.readFileSync(path.join(root, `public/search-index/${language}.json`), 'utf8'));
    assert.ok(entries.some((entry) => entry.title === 'Spindox'));
    assert.ok(entries.some((entry) => entry.title === 'ITS Steve Jobs Academy'));
    for (const entry of entries) {
      assert.match(entry.url, new RegExp(`^/${language}/`));
      assert.equal(isSafeSearchUrl(entry.url, language), true);
      assert.doesNotMatch(entry.url, /editorial|fashion-book|drafts/);
    }
    for (const item of projects.filter((project) => project.status === 'draft')) {
      assert.ok(!entries.some((entry) => entry.url.includes(item.id)));
    }
  }
});
