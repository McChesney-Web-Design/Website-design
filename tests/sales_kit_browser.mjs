// Isolated fictional rendering test; no customer sites or external requests.
import {createRequire} from 'node:module';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../examples/practice-deployment/package.json',import.meta.url));
const {chromium}=require('playwright');
const root=resolve(new URL('..',import.meta.url).pathname);
const dir=await mkdtemp(join(tmpdir(),'sales-kit-fixture-'));
const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
try {
  const context=await browser.newContext();
  await context.route('**/*',r=>['file:','data:'].includes(new URL(r.request().url()).protocol)?r.continue():r.abort());
  const page=await context.newPage();
  const d=JSON.parse(await readFile(join(root,'templates/sales-evidence.json'),'utf8'));
  d.business='Fictional garden service';d.release='fixture';
  for(const [width,height] of [[1440,900],[390,844]]) {
    await page.setViewportSize({width,height});
    for(const [variant,color] of [['before','#ddd'],['after','#e9ffe8']]){
      await page.setContent(`<main style="background:${color};padding:30px"><h1>Fictional ${variant} garden website</h1><p>Local testing only</p></main>`);
      await page.screenshot({path:join(dir,`${variant}-${width}.png`)});
    }
    d.comparisons.push({title:`Fictional ${width}`,before:`before-${width}.png`,after:`after-${width}.png`,viewport:`${width}x${height}`,captured_on:'fixture',before_url:'https://example.com/',after_url:'https://example.org/'});
  }
  await writeFile(join(dir,'evidence.json'),JSON.stringify(d));
  execFileSync('python3',[join(root,'scripts/sales_kit.py'),join(dir,'evidence.json'),join(dir,'output')]);
  for(const [width,height] of [[1440,900],[390,844]]){
    await page.setViewportSize({width,height});
    await page.goto(pathToFileURL(join(dir,'output','index.html')).href);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert(await page.locator('img').evaluateAll(imgs=>imgs.every(i=>i.complete&&i.naturalWidth>0)));
    await page.locator('input[type=range]').first().press('End');
    assert.equal(await page.locator('.overlay').first().evaluate(el=>el.style.getPropertyValue('--reveal')),'100%');
    for(const [id,v] of Object.entries({investment:2000,care:99,inquiries:10,conversion:20,revenue:3000,profit:500})) await page.locator('#'+id).fill(String(v));
    assert.match(await page.locator('#result').innerText(),/8812\.00/);
    await page.getByRole('link',{name:'Draft proposal'}).click();
    assert.match(await page.locator('h1').innerText(),/Fictional/);
    console.log(`PASS ${width}x${height}: responsive layout, image decode, slider, ROI, proposal navigation`);
  }
}finally{await browser.close();await rm(dir,{recursive:true,force:true});}
