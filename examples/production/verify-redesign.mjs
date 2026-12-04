import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { mkdir } from 'node:fs/promises';
import { join } from 'node:path';

const require = createRequire(new URL('../practice-deployment/package.json', import.meta.url));
const { chromium } = require('playwright');
const sites = process.argv.slice(2,4).map(value => new URL(value));
assert(sites.every(url => url.protocol === 'http:' && url.hostname === '127.0.0.1' && url.port
  && url.pathname === '/' && !url.username && !url.password && !url.search && !url.hash));
const output = process.argv[4];
await mkdir(output);

const browser = await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH
  ? {executablePath:process.env.CHROMIUM_PATH} : {})});
const verified = [];
try {
  for (const [name,url] of [['original',sites[0]],['revised',sites[1]]]) {
    for (const viewport of [{width:1440,height:900},{width:390,height:844}]) {
      const context = await browser.newContext({viewport,serviceWorkers:'block',reducedMotion:'reduce'});
      try {
        await context.route('**/*', route => new URL(route.request().url()).origin === url.origin ? route.continue() : route.abort());
        const page = await context.newPage();
        await page.goto(url.href);
        assert(await page.getByText('Cedarbank Garden Studio', {exact:true}).isVisible());
        await page.screenshot({path:join(output,name+'-'+viewport.width+'.png')});
        await page.getByRole('link',{name:'See estimate information'}).click();
        assert.equal(new URL(page.url()).pathname,'/services/');
        assert.equal(new URL(page.url()).hash,'#estimate');
        const summary = page.getByText('Estimate information',{exact:true});
        await summary.focus();
        await page.keyboard.press('Enter');
        assert(await page.getByText('Choose the type of work to discuss before planning your next step.').isVisible());
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        if (name === 'revised') {
          const response = await page.goto(new URL('/legacy-tips/',url).href);
          assert.equal(response.status(),200);
          assert.equal(new URL(page.url()).pathname,'/guide/');
          assert.equal(await (await response.request().redirectedFrom().response()).status(),301);
        }
        verified.push({version:name,...viewport,identity:true,inquiry_disclosure:true,redirect:name==='revised'?'fixture-301':'original-path'});
      } finally {
        await context.close();
      }
    }
  }
  console.log(JSON.stringify({mode:'fictional-loopback',checks:verified}));
} finally {
  await browser.close();
}
