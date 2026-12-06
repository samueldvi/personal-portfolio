/* Browser layout gate. Uses the Chrome installed on the runner; no npm packages. */
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const origin = process.argv[2] || 'http://127.0.0.1:8767';
const chromePath = process.env.CHROME_BIN || [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/google-chrome-stable'
].find(existsSync);
if (!chromePath) throw new Error('Google Chrome is required for the browser layout gate');

const profile = mkdtempSync(join(tmpdir(), 'portfolio-layout-'));
const chrome = spawn(chromePath, [
  '--headless=new', '--disable-gpu', '--no-sandbox', '--remote-allow-origins=*',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'
], { stdio: 'ignore' });
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let socket;
let checks = 0;
const exceptions = [];

try {
  const portFile = join(profile, 'DevToolsActivePort');
  for (let attempt = 0; attempt < 100 && !existsSync(portFile); attempt++) await pause(100);
  if (!existsSync(portFile)) throw new Error('Chrome DevTools did not start');
  const port = readFileSync(portFile, 'utf8').split('\n')[0];
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(targets.find((target) => target.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve, { once: true });
    socket.addEventListener('error', reject, { once: true });
  });
  let nextId = 0;
  const pending = new Map();
  socket.addEventListener('message', (event) => {
    const message = JSON.parse(event.data);
    if (message.method === 'Runtime.exceptionThrown') {
      exceptions.push(message.params.exceptionDetails.text);
    }
    const entry = pending.get(message.id);
    if (!entry) return;
    pending.delete(message.id);
    message.error ? entry.reject(new Error(message.error.message)) : entry.resolve(message.result);
  });
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++nextId;
    pending.set(id, { resolve, reject });
    socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expression) => {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
    return result.result.value;
  };
  const navigate = async (route) => {
    await send('Page.navigate', { url: origin + route });
    await pause(100);
    for (let attempt = 0; attempt < 100; attempt++) {
      if (await evaluate(`document.readyState === "complete" && location.pathname === ${JSON.stringify(route)}`)) break;
      await pause(50);
    }
    await evaluate('document.fonts.ready.then(() => true)');
  };
  const setWidth = async (width) => send('Emulation.setDeviceMetricsOverride', {
    width, height: 900, deviceScaleFactor: 1, mobile: false
  });
  const assert = (condition, label, detail) => {
    if (!condition) throw new Error(`${label}: ${JSON.stringify(detail)}`);
    checks++;
  };
  const geometry = `(() => {
    const rect = (element) => { const r = element.getBoundingClientRect(); return {left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:r.width,height:r.height}; };
    const visible = (element) => element && getComputedStyle(element).display !== 'none' && rect(element).width > 0;
    const controls = ['.wordmark', '.header-primary', '#searchOpen', '#languageSwitch summary', '.theme-control', '#navPanel summary']
      .map((selector) => document.querySelector(selector)).filter(visible).map(rect);
    const icons = [...document.querySelectorAll('.site-header svg.icon')]
      .filter((element) => !element.matches('.language-switch > summary .icon:last-child'))
      .filter(visible).map(rect);
    const overlaps = [];
    for (let i = 0; i < controls.length; i++) for (let j = i + 1; j < controls.length; j++) {
      const a = controls[i], b = controls[j];
      if (Math.min(a.right,b.right)-Math.max(a.left,b.left) > 1 && Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top) > 1) overlaps.push([i,j]);
    }
    return { viewport: innerWidth, scroll: document.documentElement.scrollWidth,
      header: rect(document.querySelector('.site-header')).height, controls, icons, overlaps };
  })()`;

  await send('Page.enable');
  await send('Runtime.enable');
  const routes = [
    '/it/', '/en/', '/fr/', '/en/about/', '/en/projects/', '/en/experience/',
    '/en/contact/', '/en/projects/governance/', '/en/404.html'
  ];
  const widths = [320, 375, 390, 768, 1024, 1440, 1920];
  for (const route of routes) {
    await navigate(route);
    for (const width of widths) {
      await setWidth(width);
      const state = await evaluate(geometry);
      assert(state.scroll <= width + 1, `horizontal overflow ${route} @${width}`, state);
      assert(state.header <= 100, `oversized header ${route} @${width}`, state.header);
      assert(state.overlaps.length === 0, `overlapping header controls ${route} @${width}`, state.overlaps);
      assert(state.controls.every((r) => r.left >= -1 && r.right <= width + 1), `offscreen controls ${route} @${width}`, state.controls);
      assert(state.icons.every((r) => r.width >= 18 && r.width <= 22 && r.height >= 18 && r.height <= 22), `icon size ${route} @${width}`, state.icons);
    }
    await setWidth(320);
    await evaluate('document.documentElement.style.fontSize = "200%"');
    const zoom = await evaluate(geometry);
    assert(zoom.scroll <= 321 && zoom.header <= 100 && zoom.overlaps.length === 0,
      `200% text zoom ${route}`, zoom);
    await evaluate('document.documentElement.style.fontSize = ""');
  }

  await navigate('/en/');
  await setWidth(320);
  for (const id of ['languageSwitch', 'navPanel']) {
    const opened = await evaluate(`(() => { const menu=document.getElementById('${id}');menu.querySelector('summary').click(); const r=menu.querySelector('${id === 'navPanel' ? 'nav' : '.language-switch__panel'}').getBoundingClientRect(); return {open:menu.open,left:r.left,right:r.right,width:r.width}; })()`);
    assert(opened.open && opened.width > 0 && opened.left >= -1 && opened.right <= 321, `dropdown ${id}`, opened);
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
    assert(await evaluate(`!document.getElementById('${id}').open && document.activeElement === document.querySelector('#${id} summary')`), `Escape ${id}`);
  }
  await evaluate('document.documentElement.style.fontSize = "200%"');
  const zoomMenu = await evaluate(`(() => { const menu=document.querySelector('#languageSwitch');menu.querySelector('summary').click();const r=menu.querySelector('.language-switch__panel').getBoundingClientRect();return {left:r.left,right:r.right,open:menu.open}; })()`);
  assert(zoomMenu.open && zoomMenu.left >= -1 && zoomMenu.right <= 321, 'language dropdown at 200% text', zoomMenu);
  await evaluate('document.documentElement.style.fontSize = ""');
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await evaluate(`document.querySelector('#languageSwitch summary').focus()`);
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: ' ', code: 'Space', windowsVirtualKeyCode: 32 });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: ' ', code: 'Space', windowsVirtualKeyCode: 32 });
  assert(await evaluate(`document.querySelector('#languageSwitch').open`), 'language keyboard Space');
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 1 });
  const touch = await evaluate(`(() => { const r=document.querySelector('#navPanel summary').getBoundingClientRect();return {x:Math.round((r.left+r.right)/2),y:Math.round((r.top+r.bottom)/2)}; })()`);
  await send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: touch.x, y: touch.y }] });
  await send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  assert(await evaluate(`document.querySelector('#navPanel').open`), 'mobile touch menu');
  await send('Emulation.setTouchEmulationEnabled', { enabled: false });
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  assert(await evaluate(`(() => { document.querySelector('#searchOpen').click(); return document.querySelector('#commandPalette').open; })()`), 'command palette');
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  assert(await evaluate(`!document.querySelector('#commandPalette').open`), 'command palette Escape');
  for (const theme of ['light', 'dark']) {
    const color = await evaluate(`(() => { document.documentElement.dataset.theme='${theme}'; return getComputedStyle(document.body).backgroundColor; })()`);
    assert(color === (theme === 'light' ? 'rgb(247, 246, 242)' : 'rgb(17, 25, 22)'), `theme ${theme}`, color);
  }
  const luminance = (value) => {
    const components = value.match(/[0-9.]+/g).slice(0, 3).map(Number).map((part) => {
      const channel = part / 255;
      return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return components[0] * 0.2126 + components[1] * 0.7152 + components[2] * 0.0722;
  };
  const contrast = (a, b) => {
    const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x);
    return (light + 0.05) / (dark + 0.05);
  };
  await navigate('/en/projects/');
  await setWidth(390);
  for (const theme of ['light', 'dark']) {
    const colors = await evaluate(`(() => {
      document.documentElement.dataset.theme = '${theme}';
      const card = document.querySelector('#project-bike-sharing');
      const copy = card.querySelector('.project-card__copy');
      return {background:getComputedStyle(copy).backgroundColor,
        text:['h2','.project-teaser','.project-category','.tech-line','.project-link']
          .map((selector) => [selector, getComputedStyle(copy.querySelector(selector)).color])};
    })()`);
    for (const [selector, color] of colors.text) {
      assert(contrast(color, colors.background) >= 4.5, `Bike card contrast ${theme} ${selector}`, colors);
    }
  }
  await evaluate('delete document.documentElement.dataset.theme');
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'dark' }, { name: 'prefers-reduced-motion', value: 'reduce' }] });
  await navigate('/en/');
  const automaticTheme = await evaluate(`(() => ({
    requestedDark: matchMedia('(prefers-color-scheme: dark)').matches,
    selectedTheme: document.documentElement.getAttribute('data-theme'),
    background: getComputedStyle(document.body).backgroundColor
  }))()`);
  assert(automaticTheme.requestedDark && automaticTheme.selectedTheme !== 'light'
    && automaticTheme.background === 'rgb(17, 25, 22)', 'automatic dark theme', automaticTheme);
  assert(await evaluate(`getComputedStyle(document.querySelector('.home-hero__flow i'), '::after').animationDuration !== '1.2s'`), 'reduced motion');
  await send('Emulation.setEmulatedMedia', { features: [] });

  if (process.env.PORTFOLIO_SCREENSHOT_DIR) {
    await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
    for (const [route, name, width] of [['/en/', 'home-mobile', 390], ['/en/', 'home-desktop', 1440], ['/en/projects/', 'projects-mobile', 390]]) {
      await navigate(route);
      await setWidth(width);
      await evaluate(`document.documentElement.dataset.theme = 'light'`);
      await evaluate(`(async () => {
        for (let y = 0; y < document.documentElement.scrollHeight; y += 700) {
          window.scrollTo(0, y);
          await new Promise((resolve) => setTimeout(resolve, 30));
        }
        window.scrollTo(0, 0);
        await new Promise((resolve) => setTimeout(resolve, 100));
        return true;
      })()`);
      const { data } = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
      writeFileSync(join(process.env.PORTFOLIO_SCREENSHOT_DIR, `${name}.png`), Buffer.from(data, 'base64'));
    }
    await evaluate(`document.getElementById('project-bike-sharing').scrollIntoView()`);
    await pause(150);
    const bikeCard = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    writeFileSync(join(process.env.PORTFOLIO_SCREENSHOT_DIR, 'bike-card-mobile.png'), Buffer.from(bikeCard.data, 'base64'));
    await send('Emulation.setEmulatedMedia', { features: [] });
  }

  await send('Emulation.setScriptExecutionDisabled', { value: true });
  await navigate('/en/contact/');
  await send('Emulation.setScriptExecutionDisabled', { value: false });
  assert(await evaluate(`document.querySelector('.contact-email').getAttribute('href') === 'mailto:samuel.okotako.work@gmail.com'`), 'no-JS contact mailto');
  await send('Emulation.setScriptExecutionDisabled', { value: true });
  await navigate('/en/');
  await send('Emulation.setScriptExecutionDisabled', { value: false });
  assert(await evaluate(`document.querySelector('.home-contact__email').getAttribute('href') === 'mailto:samuel.okotako.work@gmail.com'`), 'no-JS homepage mailto');
  assert(await evaluate(`document.querySelector('.site-help a[href^="mailto:"]') !== null`), 'no-JS help mailto');
  assert(await evaluate(`(() => { const menu=document.querySelector('#navPanel');menu.querySelector('summary').click();return menu.open && menu.querySelectorAll('a').length > 0; })()`), 'no-JS navigation');
  assert(exceptions.length === 0, 'JavaScript exceptions', exceptions);
  console.log(`browser_layout=PASS; routes=${routes.length}; widths=${widths.length}; checks=${checks}; exceptions=0`);
} finally {
  socket?.close();
  if (chrome.exitCode === null) {
    const exited = new Promise((resolve) => chrome.once('exit', resolve));
    chrome.kill();
    await Promise.race([exited, pause(2000)]);
  }
  rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
}
