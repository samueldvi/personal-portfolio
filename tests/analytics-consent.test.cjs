const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source = fs.readFileSync(path.join(__dirname, '..', 'analytics-consent.js'), 'utf8');

function render(saved = null, id = 'G-TEST123456') {
  const stored = saved ? {'portfolio-analytics-consent': saved} : {};
  const scripts = [];
  const control = () => ({hidden: true, listeners: {}, focused: false,
    addEventListener(name, fn) { this.listeners[name] = fn; },
    focus() { this.focused = true; }});
  const panel = {...control(), dataset: {measurementId: id}};
  const preferences = control();
  const accept = control();
  const reject = control();
  const nodes = {analyticsConsent: panel, analyticsPreferences: preferences, analyticsAccept: accept, analyticsReject: reject};
  const document = {getElementById(name) { return nodes[name]; }, createElement() { return {}; }, head: {append(tag) { scripts.push(tag); }}};
  const localStorage = {getItem(key) { return stored[key] || null; }, setItem(key, value) { stored[key] = value; }};
  const window = {};
  const location = {origin: 'https://samuelokotako.com', pathname: '/en/contact/', search: '?email=private@example.com', hash: '#message'};
  vm.runInNewContext(source, {document, localStorage, window, location});
  return {panel, preferences, accept, reject, stored, scripts, window};
}

test('no Google script is loaded before an affirmative choice', () => {
  const page = render();
  assert.equal(page.panel.hidden, false);
  assert.equal(page.preferences.hidden, false);
  assert.equal(page.scripts.length, 0);
  page.reject.listeners.click();
  assert.equal(page.stored['portfolio-analytics-consent'], 'denied');
  assert.equal(page.scripts.length, 0);
  assert.equal(page.panel.hidden, true);
});

test('consent loads one script and strips query and hash from page location', () => {
  const page = render('denied');
  page.preferences.listeners.click();
  page.accept.listeners.click();
  assert.equal(page.stored['portfolio-analytics-consent'], 'granted');
  assert.equal(page.scripts.length, 1);
  assert.equal(page.scripts[0].src, 'https://www.googletagmanager.com/gtag/js?id=G-TEST123456');
  const commands = [...page.window.dataLayer].map((args) => Array.from(args));
  assert.deepEqual(commands.slice(0, 3).map((args) => args.slice(0, 2)), [
    ['consent', 'default'], ['consent', 'update'], ['js', commands[2][1]]
  ]);
  const config = commands.find((args) => args[0] === 'config');
  assert.equal(config[1], 'G-TEST123456');
  assert.equal(config[2].page_location, 'https://samuelokotako.com/en/contact/');
  assert.equal(JSON.stringify(commands).includes('private@example.com'), false);
  page.preferences.listeners.click();
  page.accept.listeners.click();
  assert.equal(page.scripts.length, 1);
});

test('saved consent is respected and can be withdrawn', () => {
  const page = render('granted');
  assert.equal(page.scripts.length, 1);
  assert.equal(page.panel.hidden, true);
  page.preferences.listeners.click();
  page.reject.listeners.click();
  assert.equal(page.stored['portfolio-analytics-consent'], 'denied');
  assert.equal(page.window['ga-disable-G-TEST123456'], true);
});

test('an absent or invalid measurement ID cannot load analytics', () => {
  const page = render(null, 'G-INVALID<script>');
  assert.equal(page.scripts.length, 0);
  assert.equal(page.preferences.hidden, true);
});
