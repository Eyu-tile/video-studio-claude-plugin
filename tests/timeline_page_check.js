// Browser check of a timeline page (local.html): hook tabs switch, a shot dragged onto another shot records a swap,
// clicking an on-screen text edits it, a sound dropped on the music track records a music change, the 9:16 monitor
// keeps its shape at desktop and phone width, and no script error happens.
// Usage: node tests/timeline_page_check.js <timeline dir>   (prints JSON with the recorded changes; exit 1 on failure)
const { chromium } = require('playwright');

(async () => {
  const dir = process.argv[2];
  const fails = [];
  const b = await chromium.launch();
  const out = {};
  for (const [name, vp] of [['desktop', { width: 1360, height: 900 }], ['phone', { width: 400, height: 860 }]]) {
    const p = await b.newPage({ viewport: vp });
    const errs = [];
    p.on('pageerror', (e) => errs.push(e.message));
    await p.goto('file://' + dir + '/local.html');
    await p.waitForTimeout(600);
    const shape = await p.evaluate(() => { const r = document.querySelector('.screen').getBoundingClientRect(); return r.width / r.height; });
    if (Math.abs(shape - 9 / 16) > 0.02) fails.push(`${name}: monitor ratio ${shape.toFixed(3)}`);
    if (await p.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1)) fails.push(`${name}: sideways scroll`);
    if (name === 'desktop') {
      // V1: each shot shows its own frames only (a long shot must not run on into the next clip's frames)
      const bad = await p.$$eval('.shot', (els) => els.filter((e) => getComputedStyle(e).backgroundImage !== 'none'
        || !e.querySelector('.fr') || e.querySelectorAll('.fr').length > 3).length);
      if (bad) fails.push(`${bad} shot(s) show frames that are not their own`);
      if ((await p.$$('.tab')).length > 1) {   // the tab bar is redrawn on every switch: look the tab up each time
        await p.click('.tab[data-k="1"]');
        await p.waitForTimeout(300);
        if (!(await p.evaluate(() => document.querySelector('.tab[aria-selected="true"]').dataset.k === '1'))) fails.push('tab did not switch');
        await p.click('.tab[data-k="0"]');
        await p.waitForTimeout(200);
      }
      // swap: drag the last body shot onto the one before it
      const n = await p.$$eval('.shot', (x) => x.length);
      await p.dragAndDrop(`.shot[data-i="${n - 1}"]`, `.shot[data-i="${n - 2}"]`);
      await p.waitForTimeout(200);
      // text: click the first on-screen text, type, save
      if (await p.$('.it[data-kind="text"]')) {
        await p.click('.it[data-kind="text"]');
        await p.fill('#tx', 'Edited on the page');
        await p.click('#txok');
        await p.waitForTimeout(200);
      }
      // music: drop the first sound card on the music lane
      if (await p.$('.card .thumb.wave') && await p.$('.musiclane')) {
        const k = await p.$eval('.card .thumb.wave', (el) => el.dataset.k);
        await p.dragAndDrop(`.card[data-k="${k}"]`, '.musiclane');
        await p.waitForTimeout(200);
        await p.click('#muall');
        await p.waitForTimeout(200);
      }
      out.changes = await p.evaluate(() => JSON.parse(localStorage.getItem(Object.keys(localStorage).find((k) => k.startsWith('vs-timeline:'))) || '[]'));
      const acts = out.changes.map((c) => c.action);
      for (const want of ['swap', 'text', 'music']) if (!acts.includes(want)) fails.push(`no ${want} change recorded`);
      out.changeList = await p.$eval('#chg', (el) => el.innerText);
    }
    if (errs.length) fails.push(`${name}: ${errs.join('; ')}`);
    await p.close();
  }
  await b.close();
  console.log(JSON.stringify({ ok: !fails.length, fails, ...out }, null, 1));
  process.exit(fails.length ? 1 : 0);
})();
