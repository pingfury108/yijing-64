#!/usr/bin/env node
// One-shot review against the existing public mdBook. No replacement web server.
// Uses installed Chrome, an isolated temporary profile and Node's WebSocket.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const base = process.argv[2] || 'https://pingfury108.github.io/yijing-64/';
const out = fs.mkdtempSync('/tmp/yijing-browser-');
const profile = path.join(out, 'profile');
fs.mkdirSync(profile);
const chrome = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
  '--headless=new', '--disable-gpu', '--disable-background-networking',
  '--disable-extensions', '--no-first-run', '--no-default-browser-check',
  `--user-data-dir=${profile}`, '--remote-debugging-port=0', 'about:blank',
], { stdio: ['ignore', 'ignore', 'pipe'] });
let ws;
const pending = new Map();
const listeners = new Set();
let nextId = 1;
const deadline = (promise, ms, message) => new Promise((resolve, reject) => {
  const timer = setTimeout(() => reject(new Error(message)), ms);
  promise.then(v => { clearTimeout(timer); resolve(v); }, e => { clearTimeout(timer); reject(e); });
});
const cmd = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  const id = nextId++;
  const timer = setTimeout(() => {
    pending.delete(id);
    reject(new Error(`CDP command timed out: ${method}; Chrome exit=${chrome.exitCode}; ${stderr.slice(-1200)}`));
  }, 12000);
  pending.set(id, {
    resolve: value => { clearTimeout(timer); resolve(value); },
    reject: error => { clearTimeout(timer); reject(error); },
  });
  ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
});
function event(method, sessionId) {
  return new Promise(resolve => {
    const listener = msg => {
      if (msg.method === method && msg.sessionId === sessionId) {
        listeners.delete(listener); resolve(msg.params);
      }
    };
    listeners.add(listener);
  });
}
let stderr = '';
const endpoint = new Promise((resolve, reject) => {
  chrome.stderr.on('data', data => {
    stderr += data.toString();
    const m = stderr.match(/DevTools listening on (ws:\/\/[^\s]+)/);
    if (m) resolve(m[1]);
  });
  chrome.once('exit', code => reject(new Error(`Chrome exited before ready: ${code}\n${stderr.slice(-1500)}`)));
});

try {
  const url = await deadline(endpoint, 12000, 'Chrome startup timed out');
  ws = new WebSocket(url);
  await deadline(new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, { once: true });
    ws.addEventListener('error', reject, { once: true });
  }), 5000, 'CDP connection timed out');
  ws.addEventListener('close', () => {
    for (const p of pending.values()) p.reject(new Error(`CDP closed; Chrome exit=${chrome.exitCode}; ${stderr.slice(-1200)}`));
    pending.clear();
  });
  ws.addEventListener('message', message => {
    const msg = JSON.parse(message.data);
    if (msg.id && pending.has(msg.id)) {
      const p = pending.get(msg.id); pending.delete(msg.id);
      if (msg.error) p.reject(new Error(JSON.stringify(msg.error))); else p.resolve(msg.result);
    }
    for (const listener of [...listeners]) listener(msg);
  });
  const { targetId } = await cmd('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await cmd('Target.attachToTarget', { targetId, flatten: true });
  await cmd('Page.enable', {}, sessionId);
  await cmd('Network.enable', {}, sessionId);
  await cmd('Network.setCacheDisabled', { cacheDisabled: true }, sessionId);
  const cases = [
    ['home-mobile', 'index.html', 390, 844, false, ''],
    ['yao-mobile', '03-一卦的解剖.html', 390, 844, false, 'main img'],
    ['table-mobile', '27-六十四卦速查总表.html', 390, 844, false, 'main table'],
    ['table-desktop', '27-六十四卦速查总表.html', 1280, 900, false, 'main table'],
    ['yao-dark', '03-一卦的解剖.html', 1280, 900, true, 'main img'],
  ];
  const reports = [];
  for (const [name, file, width, height, dark, focus] of cases) {
    await cmd('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 600 }, sessionId);
    const loaded = event('Page.loadEventFired', sessionId);
    const nav = await cmd('Page.navigate', { url: new URL(encodeURI(file), base).href }, sessionId);
    if (nav.errorText) throw new Error(nav.errorText);
    await deadline(loaded, 20000, `Page load timed out: ${file}`);
    await deadline(cmd('Runtime.evaluate', {
      expression: `(async()=>{await document.fonts.ready;await Promise.all([...document.querySelectorAll('main img')].map(i=>i.complete?Promise.resolve():new Promise(r=>{i.onload=r;i.onerror=r})));document.documentElement.classList.remove('light','rust','coal','navy','ayu');document.documentElement.classList.add('${dark ? 'navy' : 'light'}');const e=document.querySelector(${JSON.stringify(focus || 'main')});if(e&&${!!focus})scrollTo(0,e.getBoundingClientRect().top+scrollY-90);return true})()`,
      awaitPromise: true, returnByValue: true,
    }, sessionId), 20000, `Images/font load timed out: ${file}`);
    const result = await cmd('Runtime.evaluate', { expression: `(()=>({url:location.href,title:document.title,viewport:innerWidth,pageWidth:document.documentElement.scrollWidth,main:!!document.querySelector('main h1'),broken:[...document.querySelectorAll('main img')].filter(i=>!i.naturalWidth).map(i=>i.src),table:[...document.querySelectorAll('main table')].slice(0,1).map(t=>({client:t.clientWidth,scroll:t.scrollWidth,overflow:getComputedStyle(t).overflowX})),theme:document.documentElement.className}))()`, returnByValue: true }, sessionId);
    const report = result.result.value;
    if (!report?.main || report.broken.length || report.pageWidth > width + 1) throw new Error(`${name}: ${JSON.stringify(report)}`);
    const { data } = await cmd('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false }, sessionId);
    fs.writeFileSync(path.join(out, `${name}.png`), Buffer.from(data, 'base64'));
    reports.push({ name, ...report });
    console.log(JSON.stringify({ name, ...report }));
  }
  // Optional: search is outside the user's final-review scope unless requested.
  if (process.argv.includes('--search')) {
  await cmd('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true }, sessionId);
  const searchLoaded = event('Page.loadEventFired', sessionId);
  await cmd('Page.navigate', { url: new URL('index.html', base).href }, sessionId);
  await deadline(searchLoaded, 20000, 'Search page load timed out');
  const searchSetup = await cmd('Runtime.evaluate', { expression: `(()=>{const toggle=document.getElementById('mdbook-search-toggle')||document.getElementById('search-toggle');const input=document.getElementById('mdbook-searchbar')||document.getElementById('searchbar');if(!toggle||!input)throw Error('search UI missing');toggle.click();input.focus();return true})()`, returnByValue: true }, sessionId);
  if (searchSetup.exceptionDetails || searchSetup.result.value !== true) throw new Error('Search UI setup failed: ' + JSON.stringify(searchSetup));
  await cmd('Input.insertText', { text: '不远复' }, sessionId);
  await cmd('Input.dispatchKeyEvent', { type: 'keyUp', key: 'End', code: 'End', windowsVirtualKeyCode: 35 }, sessionId);
  const searchResult = await deadline(cmd('Runtime.evaluate', {
    expression: `new Promise(resolve=>{const read=()=>[...document.querySelectorAll('#mdbook-searchresults a, #searchresults a')].map(a=>({title:a.textContent,url:a.href}));if(read().length)return resolve(read());const observer=new MutationObserver(()=>{const results=read();if(results.length){observer.disconnect();resolve(results)}});observer.observe(document.body,{childList:true,subtree:true})})`,
    awaitPromise: true, returnByValue: true,
  }, sessionId), 15000, 'Chinese search returned no visible results');
  if (searchResult.exceptionDetails || !searchResult.result.value?.length) throw new Error('Chinese search failed');
  console.log(JSON.stringify({ name: 'search-mobile', query: '不远复', results: searchResult.result.value.slice(0, 3) }));
  reports.push({ name: 'search-mobile', query: '不远复', results: searchResult.result.value });
  const searchShot = await cmd('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false }, sessionId);
  fs.writeFileSync(path.join(out, 'search-mobile.png'), Buffer.from(searchShot.data, 'base64'));
  }
  fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify(reports, null, 2));
  console.log(`Review output: ${fs.realpathSync(out)}`);
} catch (error) {
  console.error(error.stack || error); process.exitCode = 1;
} finally {
  if (ws?.readyState === WebSocket.OPEN) {
    try { await deadline(cmd('Browser.close'), 3000, 'Browser close timeout'); } catch {}
    ws.close();
  }
  if (chrome.exitCode === null && chrome.signalCode === null) {
    try { await deadline(new Promise(resolve => chrome.once('exit', resolve)), 3000, 'Chrome exit timeout'); }
    catch {
      const stopped = new Promise(resolve => chrome.once('exit', resolve));
      chrome.kill('SIGTERM');
      await deadline(stopped, 3000, 'Chrome did not stop');
    }
  }
  // Verify the freshly-created isolated profile, never the user's real profile.
  if ((chrome.exitCode !== null || chrome.signalCode !== null) && fs.existsSync(profile)) {
    const resolved = fs.realpathSync(profile);
    const expected = path.join(fs.realpathSync(out), 'profile');
    if (resolved !== expected || !fs.realpathSync(out).startsWith('/private/tmp/yijing-browser-')) throw new Error('Unexpected temporary profile path');
    console.log(`Remove isolated review profile: ${resolved}`);
    fs.rmSync(resolved, { recursive: true });
  }
}
