import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

const require = createRequire(new URL('../practice-deployment/package.json', import.meta.url));
const { chromium } = require('playwright');
const [directory, target] = process.argv.slice(2);
assert(directory && /^https:\/\/fixture-(starter|professional|signature)\.invalid\/$/.test(target));
const imageUrl = target + 'banner-email.png';
const image = await readFile(join(directory, 'banner', 'banner-email.png'));
const fragment = await readFile(join(directory, 'simulated-email', 'email.html'), 'utf-8');
const document = '<!doctype html><html lang="en"><meta charset="utf-8">'
  + '<meta name="viewport" content="width=device-width, initial-scale=1"><title>Fictional email rehearsal</title>'
  + `<body>${fragment}</body></html>`;

const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_PATH
  ? { executablePath: process.env.CHROMIUM_PATH } : {}) });
const screenshots = [];
try {
  for (const width of [390, 600]) {
    const page = await browser.newPage({ viewport: { width, height: 844 } });
    const requests = [];
    await page.route('**/*', async route => {
      const url = route.request().url();
      requests.push(url);
      if (url === imageUrl) await route.fulfill({ contentType: 'image/png', body: image });
      else await route.abort();
    });
    await page.setContent(document, { waitUntil: 'load' });
    const banner = page.getByRole('img', { name: /Explore your new website/ });
    assert(await banner.evaluate(element => element.complete && element.naturalWidth > 0));
    assert.equal(await banner.locator('..').getAttribute('href'), target);
    assert.equal(await page.getByRole('link', { name: 'Open the interactive website preview' }).getAttribute('href'), target);
    assert(await page.evaluate(() => window.document.documentElement.scrollWidth <= window.innerWidth));
    assert.deepEqual(requests, [imageUrl]);
    const file = `simulated-email-${width}.png`;
    await page.screenshot({ path: join(directory, file), fullPage: true });
    screenshots.push(file);
    await page.close();
  }
  const noImages = await browser.newPage();
  await noImages.route('**/*', route => route.abort());
  await noImages.setContent(document, { waitUntil: 'load' });
  assert(await noImages.getByRole('link', { name: 'Open the interactive website preview' }).isVisible());
  console.log(JSON.stringify(screenshots));
} finally {
  await browser.close();
}
