// Run after npm run build with Playwright and Chromium installed.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve('dist/site');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');

async function check(page, suffix) {
  await page.goto('http://catalog.test/formation' + suffix + '.html');
  const cards = page.locator('.lesson-card');
  const links = await cards.evaluateAll(nodes => nodes.map(a => ({
    url: a.pathname, group: a.dataset.module,
    title: a.querySelector('h3').textContent,
    lead: a.querySelector('.lesson-card__objectif').textContent,
    count: a.querySelectorAll('.outcomes li').length,
    workshop: a.querySelector('.workshop').lastChild.textContent.trim(),
    free: !!a.querySelector('.lesson-card__badge--free')
  })));
  assert.equal(links.length, 62);
  for (const key of ['url', 'lead', 'workshop']) {
    assert.equal(new Set(links.map(l => l[key])).size, 62, key);
  }
  for (const [i, item] of links.entries()) {
    assert.equal(item.count, 3);
    assert.ok(item.workshop && item.lead);
    assert.equal(item.free, i < 10);
    assert.equal(item.url.endsWith('-us.html'), !!suffix);
    const lesson = read(item.url);
    assert.ok(lesson.includes(item.title.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')));
    assert.equal((lesson.match(/id=tab-/g) || []).length, i < 10 ? 5 : 0);
    assert.equal((lesson.match(/data-correct=true/g) || []).length, i < 10 ? 3 : 0);
    assert.equal(lesson.includes('class=formation-access>'), i >= 10);
  }
  const modules = new Set(links.map(l => l.group));
  assert.equal(modules.size, 18);
  for (const group of [...modules, '']) {
    await page.selectOption('#module', group);
    const visible = await page.locator('.lesson-card:visible').evaluateAll(as => as.map(a => a.pathname));
    assert.deepEqual(visible, links.filter(l => !group || l.group === group).map(l => l.url));
  }
  for (const width of [1440, 900, 768, 390, 320]) {
    await page.setViewportSize({width, height: 900});
    const issues = await cards.evaluateAll(nodes => nodes.filter(a => {
      const r = a.getBoundingClientRect();
      return r.left < 0 || r.right > innerWidth + 1 || a.scrollWidth > a.clientWidth + 1 ||
        [...a.querySelectorAll('h3,li,.card-action,.workshop')].some(el => el.scrollWidth > el.clientWidth + 1);
    }).map(a => a.pathname));
    assert.deepEqual(issues, [], 'overflow at ' + width + ': ' + issues);
    if (process.env.QA_DIR && [1440,390].includes(width)) {
      await page.evaluate(() => document.querySelector('#program').scrollIntoView({behavior:'instant'}));
      await page.screenshot({path: path.join(process.env.QA_DIR, 'catalog'+suffix+width+'.png')});
    }
  }
  await page.locator('#module').focus();
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.pathname), links[0].url);
  await page.keyboard.press('Enter');
  await page.waitForURL('**' + links[0].url);
  for (const tab of ['exercise','quiz','errors','resume','theory']) {
    await page.click('.lesson-tabs a[href="#tab-'+tab+'"]');
    await page.waitForSelector('#tab-'+tab+':visible');
    if (tab === 'quiz') {
      await page.locator('[data-correct=false]').first().click();
      assert.equal(await page.locator('.quiz-explanation.is-revealed:visible').count(),1);
    }
  }
  await page.goBack({waitUntil:'domcontentloaded'});
  await page.goto('http://catalog.test/formation' + suffix + '.html');
  await cards.nth(10).click();
  await page.waitForSelector('.formation-access:visible');
  console.log(suffix || 'fr', '62 cards, 18 filters, 5 widths, public and private navigation passed');
}

(async () => {
  assert.ok(!fs.existsSync(path.join(root,'Supports')));
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
  try {
    const page = await browser.newPage({reducedMotion:'reduce'});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => {
      const url = new URL(route.request().url());
      return url.host === 'catalog.test' ? route.fulfill({path:path.join(root,url.pathname)}) : route.abort();
    });
    for (const suffix of ['', '-us']) await check(page, suffix);
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
})();
