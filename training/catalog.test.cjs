// Run after npm run build with Playwright and Chromium installed.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve('dist/site');
const read = file => fs.readFileSync(path.join(root, file), 'utf8');

async function checkStudy(page, links, suffix) {
  let total = 0;
  const keys = new Set();
  for (const {url} of links.filter(l => l.free)) {
    await page.goto('http://catalog.test' + url + '#tab-theory');
    const theory = page.locator('#tab-theory');
    assert.ok(await theory.locator('h3.topic').count() >= 2, url);
    assert.equal(await theory.locator('.outline a').count(), await theory.locator('h3.topic').count());
    assert.equal(await theory.locator('.concept li').count(), 3);
    const diagram = theory.locator('.tf-diagram.dv-ready');
    await diagram.waitFor({state:'visible'});
    const switches = diagram.locator('.dv-switch button');
    const count = await switches.count();
    assert.ok(count >= 2);
    assert.equal(await diagram.locator('.dv-scene').count(), count);
    for (let i=0; i<count; i++) {
      await switches.nth(i).click();
      assert.equal(await switches.nth(i).getAttribute('aria-pressed'),'true');
      assert.equal(await diagram.locator('.dv-scene:visible').count(),1);
      assert.ok(await diagram.locator('.dv-scene').nth(i).isVisible());
    }
    await page.keyboard.press('ArrowRight');
    assert.equal(await switches.first().getAttribute('aria-pressed'),'true');
    assert.ok(await diagram.locator('.dv-scene').first().isVisible());
    assert.equal(await theory.locator('.prereq').count(), 1, url);
    const lessonDuration = parseInt(await page.locator('.lesson-hero-meta__value').first().textContent());
    const steps = page.locator('.practice-step');
    const durations = await steps.locator('.step-time').allTextContents();
    assert.equal(durations.reduce((sum, t) => sum + parseInt(t), 0), lessonDuration, url);
    total += durations.length;
    const blocks = await page.locator('.study pre code').allTextContents();
    for (const block of blocks) {
      assert.equal(block.split('{').length, block.split('}').length, url + ' incomplete snippet');
    }
    for (const tab of ['theory', 'exercise']) {
      if (tab === 'exercise') {
        await theory.locator('.lesson-next').click();
        await page.waitForSelector('#tab-exercise:visible');
        const details = page.locator('#tab-exercise details');
        const detailCount = url.includes('0-2-2') ? 6 : 5;
        assert.equal(await details.count(), detailCount);
        assert.equal(await page.locator('details[open]').count(), 1);
        for (const summary of await page.locator('#tab-exercise details:not(.starter) summary').all()) {
          await summary.click();
        }
        assert.equal(await page.locator('details[open]').count(), detailCount);
        if (url.includes('1-1-1')) assert.ok(await page.locator('.setup-list input').count() >= 15);
        if (url.includes('0-2-2')) assert.equal(await page.locator('.prediction tbody tr').count(), 4);
      }
      for (const width of [320, 390, 1280]) {
        await page.setViewportSize({width, height: 900});
        const issue = await page.locator('#tab-'+tab+' .study').evaluate(panel => {
          return [panel, ...panel.querySelectorAll('h2,h3,h4,h5,li,p,pre,details,summary,.step-time')].find(
            el => el.scrollWidth > el.clientWidth + 2 || el.getBoundingClientRect().right > innerWidth + 1
          )?.textContent.slice(0,100);
        });
        assert.ok(!issue, url + ' ' + tab + ' ' + width + ' ' + issue);
        if (process.env.QA_DIR && url.includes('1-1-4') && width !== 320) {
          const target = tab === 'theory' ? '#tab-theory' : '.practice-plan';
          await page.locator(target).evaluate(el => {
            scrollBy({top:el.getBoundingClientRect().top-165,behavior:'instant'});
          });
          await page.screenshot({path:path.join(process.env.QA_DIR,tab+suffix+width+'.png')});
        }
      }
    }
    await page.locator('#tab-exercise .lesson-next').click();
    await page.waitForSelector('#tab-quiz:visible');
    const questions = page.locator('#tab-quiz .quiz-question');
    assert.equal(await questions.count(), 3);
    for (const [i, question] of (await questions.all()).entries()) {
      assert.equal(await question.locator('button').count(), 4);
      assert.equal(await question.locator('[data-correct=true]').count(), 1);
      const shouldPass = i !== 1;
      await question.locator('[data-correct='+shouldPass+']').first().click();
      assert.equal(await question.locator('button:disabled').count(), 4);
      assert.equal(await question.locator('.quiz-option.is-correct').count(), 1);
      assert.equal(await question.locator('.quiz-option.is-wrong').count(), shouldPass ? 0 : 1);
      assert.ok((await question.locator('.quiz-explanation.is-revealed').innerText()).trim());
      if (!shouldPass) {
        const letter = await question.locator('.is-correct .quiz-option-letter').innerText();
        assert.ok((await question.locator('.quiz-explanation strong').innerText()).endsWith(letter+'.'));
      }
    }
    keys.add((await questions.locator('[data-correct=true] .quiz-option-letter').allTextContents()).join(''));
    const score = page.locator('.quiz-result [role=status]');
    assert.match(await score.innerText(), /2 \/ 3/);
    for (const tab of ['quiz', 'errors', 'resume']) {
      if (tab !== 'quiz') await page.click('.lesson-tabs a[href="#tab-'+tab+'"]');
      await page.waitForSelector('#tab-'+tab+':visible');
      if (tab === 'errors') {
        assert.equal(await page.locator('.lesson-error:visible').count(), 3);
        assert.equal(await page.locator('.comparison code:visible').count(), 6);
      }
      assert.equal(await page.locator('.lesson-panel:visible').count(), 1);
      for (const width of [320, 1280]) {
        await page.setViewportSize({width, height: 900});
        const overflow = await page.locator('#tab-'+tab).evaluate(el =>
          [el,...el.querySelectorAll('h4,button,p,code')].some(node => node.scrollWidth > node.clientWidth+2));
        assert.ok(!overflow, url+' '+tab+' overflow at '+width);
      }
      if (tab === 'quiz') {
        const answers = await questions.locator('[data-correct=true] span:last-child').allTextContents();
        await page.locator('.quiz-result button').click();
        assert.equal(await questions.locator('button:disabled, .quiz-explanation:visible').count(), 0);
        assert.deepEqual(await questions.locator('[data-correct=true] span:last-child').allTextContents(), answers);
        for (const q of await questions.all()) {
          assert.deepEqual(await q.locator('.quiz-option-letter').allTextContents(), ['A','B','C','D']);
          await q.locator('[data-correct=true]').click();
        }
        assert.match(await score.innerText(), /3 \/ 3/);
      }
    }
    await page.locator('.self-check summary').click();
    assert.ok(await page.locator('.self-check p').isVisible());
    assert.equal(await page.locator('.checklist input').count(), 3);
    const summary = await page.locator('.lesson-resume').innerText();
    assert.equal(await page.locator('.lesson-resume li').count(), 3);
    assert.ok(summary.trim());
    if (url.includes('0-1-3')) assert.ok(summary.includes('||'));
    const next = links[links.findIndex(l => l.url === url)+1];
    assert.equal(await page.locator('#tab-resume .lesson-next').getAttribute('href'), next.url);
  }
  assert.equal(total, 66);
  assert.equal(keys.size, 10);
  console.log(suffix || 'fr', '10 lessons, 66 step timings, hints, code and layout passed');
}

async function checkLearningTools(page, links, suffix) {
  const url = 'http://catalog.test/formation' + suffix + '.html';
  await page.goto(url + '#program');
  await page.fill('#search', 'no-such-lesson');
  assert.equal(await page.locator('.lesson-card:visible').count(), 0);
  await page.locator('.filter-status button').click();
  await page.selectOption('#module', '1.1');
  await page.fill('#search', '1.1.4');
  const match = page.locator('.lesson-card:visible');
  assert.equal(await match.count(), 1);
  await match.click();
  assert.equal(await page.locator('.language').evaluate(a => a.hash), '');
  await page.locator('.outline summary').click();
  await page.locator('.outline a').last().click();
  await page.waitForSelector('h3.topic:target');
  const top = await page.locator('h3.topic:target').evaluate(el => el.getBoundingClientRect().top);
  assert.ok(top >= await page.locator('.lesson-tabs').evaluate(el => el.getBoundingClientRect().bottom));
  await page.click('[href="#tab-exercise"].lesson-tabs__btn');
  const code = page.locator('.starter pre code').first();
  assert.ok(await code.locator('.keyword').count() > 0);
  await page.locator('.starter .code-tools button').first().click();
  assert.equal(await page.evaluate(() => window.copied), await code.textContent());
  await page.click('[href="#tab-resume"].lesson-tabs__btn');
  const checks = page.locator('.checklist input');
  for (const box of await checks.all()) await box.check();
  await page.click('.language');
  await page.waitForSelector('#tab-resume:visible');
  assert.equal(await page.locator('.checklist input:checked').count(), 3);
  await page.click('.language');
  await page.waitForSelector('#tab-resume:visible');
  await page.click('.back-program');
  await page.waitForSelector('.progress-panel:visible');
  assert.equal(await match.count(), 1);
  assert.equal(await page.inputValue('#module'), '1.1');
  assert.equal(await page.inputValue('#search'), '1.1.4');
  assert.match(await page.locator('.progress-panel span').innerText(), /1 \/ 10/);
  await page.locator('.progress-panel a').click();
  await page.waitForSelector('#tab-resume:visible');
  assert.ok(page.url().endsWith(links[9].url+'#tab-resume'));
  for (const box of await checks.all()) await box.uncheck();
  await page.click('.back-program');
  await page.waitForSelector('.progress-panel:visible');
  assert.match(await page.locator('.progress-panel span').innerText(), /0 \/ 10/);
  await page.locator('.filter-status button').click();
  assert.equal(await match.count(), 62);
  console.log(suffix || 'fr', 'search, outline, copy, language, progress and resume passed');
}

async function check(page, suffix) {
  await page.goto('http://catalog.test/formation' + suffix + '.html');
  const cards = page.locator('.lesson-card');
  const links = await cards.evaluateAll(nodes => nodes.map(a => ({
    url: a.pathname, group: a.dataset.module,
    duration: a.querySelector('.lesson-card__duration').textContent.trim(),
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
    assert.ok(lesson.includes('class=lesson-hero-meta__value>'+item.duration+'</span>'), item.url);
    if (!item.free) {
      assert.doesNotMatch(lesson, /class=(study|solution|starter|quiz-question|lesson-resume)|data-correct|Supports\//);
      assert.ok(lesson.includes('/index'+suffix+'.html#contact'));
      assert.ok(decodeURIComponent(lesson.match(/mailto:[^"]+\?subject=([^"]+)/)[1]).includes(item.title));
    }
    assert.ok(lesson.includes(item.title.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')));
    assert.equal((lesson.match(/id=tab-/g) || []).length, i < 10 ? 5 : 0);
    assert.equal((lesson.match(/data-correct=true/g) || []).length, i < 10 ? 3 : 0);
    assert.equal(lesson.includes('class=formation-access>'), i >= 10);
    assert.equal(lesson.includes('class="tf-diagram"'), i < 10);
    assert.equal(lesson.includes('lesson-diagrams.js'), i < 10);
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
  await checkStudy(page, links, suffix);
  await checkLearningTools(page, links, suffix);
  console.log(suffix || 'fr', '62 cards, 18 filters, 5 widths, public and private navigation passed');
}

(async () => {
  assert.ok(!fs.existsSync(path.join(root,'Supports')));
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
  try {
    const page = await browser.newPage({reducedMotion:'reduce'});
    await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', {
      value: {writeText: async text => {window.copied = text;}}
    }));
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
