const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const source = fs.readFileSync(path.join(__dirname, '..', 'quick-actions.js'), 'utf8');

function setup({url = '/en/projects/dbt/', github = 'https://github.com/samueldvi/example', copyFails = false} = {}) {
  const elements = {};
  for (const id of ['quickDialog', 'quickClose', 'quickContext', 'quickCase', 'quickGithub', 'quickCopy', 'quickStatus']) {
    elements[id] = {dataset: {}, hidden: false, textContent: '', listeners: {}, addEventListener(type, fn) { this.listeners[type] = fn; }, focus() { this.focused = true; }};
  }
  const dialog = elements.quickDialog;
  dialog.showModal = () => { dialog.open = true; };
  dialog.close = () => { dialog.open = false; dialog.listeners.close?.(); };
  elements.quickStatus.dataset = {success: 'Copied', error: 'Could not copy'};
  const trigger = {dataset: {quickUrl: url, quickGithub: github, quickTitle: 'A case study'}, listeners: {}, addEventListener(type, fn) { this.listeners[type] = fn; }, focus() { this.focused = true; }};
  const copied = [];
  const document = {getElementById(id) { return elements[id]; }, querySelectorAll(selector) { assert.equal(selector, '[data-quick-url]'); return [trigger]; }, documentElement: {classList: {add() {}}}};
  const navigator = {clipboard: {async writeText(value) { if (copyFails) throw new Error('Blocked'); copied.push(value); }}};
  vm.runInNewContext(source, {document, navigator, location: {href: 'https://samuelokotako.com/en/'}, URL});
  return {elements, trigger, copied};
}

test('case actions open a modal, copy the real link and restore focus', async () => {
  const {elements, trigger, copied} = setup();
  trigger.listeners.click();
  assert.equal(elements.quickDialog.open, true);
  assert.equal(elements.quickCase.href, '/en/projects/dbt/');
  assert.equal(elements.quickGithub.hidden, false);
  assert.equal(elements.quickClose.focused, true);
  await elements.quickCopy.listeners.click();
  assert.deepEqual(copied, ['https://samuelokotako.com/en/projects/dbt/']);
  assert.equal(elements.quickStatus.textContent, 'Copied');
  elements.quickClose.listeners.click();
  assert.equal(trigger.focused, true);
});

test('invalid project target does not open and copy errors are announced', async () => {
  const invalid = setup({url: 'javascript:alert(1)'});
  invalid.trigger.listeners.click();
  assert.equal(invalid.elements.quickDialog.open, undefined);
  const blocked = setup({github: '', copyFails: true});
  blocked.trigger.listeners.click();
  assert.equal(blocked.elements.quickGithub.hidden, true);
  await blocked.elements.quickCopy.listeners.click();
  assert.equal(blocked.elements.quickStatus.textContent, 'Could not copy');
});
