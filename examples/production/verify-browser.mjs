import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';

const require = createRequire(new URL('../practice-deployment/package.json', import.meta.url));
const { chromium } = require('playwright');
const base = new URL(process.argv[2]);
if (base.protocol !== 'http:' || base.hostname !== '127.0.0.1' || !base.port || base.pathname !== '/'
    || base.username || base.password || base.search || base.hash) throw new Error('Use a loopback fixture only');
const output = process.argv[3];
if (!output) throw new Error('Provide a private screenshot output directory');
await mkdir(output, { recursive: true });

const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH
  ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
try {
  const context = await browser.newContext({ reducedMotion: 'no-preference' });
  await context.route('**/*', route => new URL(route.request().url()).origin === base.origin ? route.continue() : route.abort());
  const page = await context.newPage();
  for (const width of [320, 375, 390, 430, 768, 1024, 1440]) {
    const height = width === 390 ? 844 : 900;
    await page.setViewportSize({ width, height });
    await page.goto(base.href, { waitUntil: 'domcontentloaded' });
    const title = page.locator('h1 .mwd-unit');
    await title.waitFor({ state: 'attached' });
    await page.waitForFunction(() => {
      const opacity = +getComputedStyle(document.querySelector('h1 .mwd-unit')).opacity;
      return opacity > 0 && opacity < 1;
    });
    await page.waitForFunction(() => +getComputedStyle(document.querySelector('h1 .mwd-unit')).opacity === 1);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    if (width === 390 || width === 1440) {
      await page.evaluate(() => document.fonts.ready);
      assert(await page.locator('img').evaluateAll(images => images.every(image => image.complete && image.naturalWidth)));
      await page.screenshot({ path: join(output, width === 390 ? 'mobile.png' : 'desktop.png'), animations: 'disabled' });
    }
  }
  const comparison = await page.goto(new URL('/projects/', base).href);
  if (comparison.status() === 200) {
    const slider = page.getByRole('slider', { name: /comparison position/i });
    const layers = page.locator('.mwd-compare');
    await slider.press('End');
    assert.equal(await layers.evaluate(el => el.style.getPropertyValue('--mwd-position')), '100%');
    await slider.press('Home');
    assert.equal(await layers.evaluate(el => el.style.getPropertyValue('--mwd-position')), '0%');
  }
  await context.close();

  const reduced = await browser.newPage({ reducedMotion: 'reduce' });
  await reduced.goto(base.href);
  assert.equal(await reduced.locator('h1 .mwd-unit').evaluate(el => el.getAnimations().length), 0);
  await reduced.close();

  const noJs = await browser.newPage({ javaScriptEnabled: false });
  await noJs.goto(base.href);
  assert(await noJs.getByRole('heading', { level: 1 }).isVisible());
  if (comparison.status() === 200) {
    await noJs.goto(new URL('/projects/', base).href);
    assert.equal(await noJs.locator('.assembly-compare-fallback img:visible').count(), 2);
    assert.equal(await noJs.getByRole('slider').count(), 0);
  }
  console.log('PASS temporal headline at seven widths, reduced motion, no-JS, and comparison controls when present');
} finally {
  await browser.close();
}
