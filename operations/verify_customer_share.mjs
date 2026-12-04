import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';
import { createHash } from 'node:crypto';

const require = createRequire(new URL('../examples/practice-deployment/package.json', import.meta.url));
const { chromium } = require('playwright');
const plan = JSON.parse(readFileSync(0, 'utf8'));
const url = new URL(plan.url);
const target = /^[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev$/;
const fixture = process.argv[3] === '--fixture';
assert((fixture && url.protocol === 'http:' && url.hostname === '127.0.0.1' && url.port)
  || (!fixture && url.protocol === 'https:' && target.test(url.hostname) && !url.port), 'Unexpected verification host');
assert(url.pathname === '/' && !url.username && !url.password && !url.search && !url.hash);
const output = process.argv[2];
assert(output, 'Provide a fresh private evidence directory');

const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH
  ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
try {
  await mkdir(output);
  const screenshots = [];
  for (const viewport of [{width:1440,height:900}, {width:390,height:844}]) {
    const context = await browser.newContext({ viewport, reducedMotion: 'reduce', serviceWorkers: 'block' });
    try {
      const unexpected = [];
      await context.route('**/*', route => {
        const request = route.request();
        const requested = new URL(request.url());
        if (requested.origin === url.origin && (!request.isNavigationRequest() || requested.href === url.href)) {
          return route.continue();
        }
        unexpected.push(request.resourceType());
        return route.abort();
      });
      const page = await context.newPage();
      const failures = [];
      page.on('pageerror', () => failures.push('script error'));
      page.on('response', response => {
        if (response.status() >= 400 && response.url().startsWith(url.origin + '/')) failures.push('resource HTTP failure');
      });
      const response = await page.goto(url.href, { waitUntil:'load', timeout:15000 });
      assert.equal(response.status(), 200);
      assert.equal(page.url(), url.href);
      assert.equal(createHash('sha256').update(await response.body()).digest('hex'), plan.homepage_sha256);
      assert.equal(await page.title(), plan.expected.title);
      assert(await page.getByRole('heading', {level:1,name:plan.expected.heading,exact:true}).isVisible());
      const robots = await page.locator('meta[name="robots"]').getAttribute('content');
      assert(robots.toLowerCase().split(/[\s,]+/).includes('noindex'));
      assert.equal(await page.locator('input[type="password"]').count(), 0);
      await page.evaluate(() => document.fonts.ready);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      assert(await page.locator('img:not([loading="lazy"])').evaluateAll(imgs =>
        imgs.every(img => img.complete && img.naturalWidth > 0)));
      assert.deepEqual(unexpected, []);
      assert.deepEqual(failures, []);
      const file = viewport.width === 1440 ? 'desktop.png' : 'mobile.png';
      const bytes = await page.screenshot({path:join(output,file),animations:'disabled',timeout:10000});
      screenshots.push({file,...viewport,sha256:createHash('sha256').update(bytes).digest('hex')});
    } finally {
      await context.close();
    }
  }
  console.log(JSON.stringify({verified:true,mode:fixture?'fictional-loopback':'live-signed-out',url:url.href,screenshots}));
} finally {
  await browser.close();
}
