// Isolated fictional rendering test; no customer sites or external requests.
import {createRequire} from 'node:module';
import {mkdtemp, readFile, writeFile, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {createServer} from 'node:http';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
const require=createRequire(new URL('../examples/practice-deployment/package.json',import.meta.url));
const {chromium}=require('playwright');
const root=resolve(new URL('..',import.meta.url).pathname);
const dir=await mkdtemp(join(tmpdir(),'sales-kit-fixture-'));
const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
const server=createServer(async (request,response)=>{
  const pathname=new URL(request.url,'http://127.0.0.1').pathname;
  // This server serves only the generated HTML and raster evidence under the
  // temporary fixture. Managed Chromium can forbid file:// navigation.
  if(!/^\/(?:index\.html|proposal\.html|capture-[a-f0-9]+\.png)$/.test(pathname)){
    response.writeHead(404).end();return;
  }
  try{
    const bytes=await readFile(join(dir,'output',pathname.slice(1)));
    response.writeHead(200,{'Content-Type':pathname.endsWith('.png')?'image/png':'text/html; charset=utf-8'}).end(bytes);
  }catch{response.writeHead(404).end();}
});
try {
  await new Promise((listen,reject)=>server.once('error',reject).listen(0,'127.0.0.1',listen));
  const origin=`http://127.0.0.1:${server.address().port}`;
  const context=await browser.newContext();
  await context.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
  const page=await context.newPage();
  const d=JSON.parse(await readFile(join(root,'templates/sales-evidence.json'),'utf8'));
  d.business='Fictional garden service';d.release='fixture';
  d.improvements=[{category:'Navigation',finding:'Fixture finding',change:'Clearer service links',benefit:'Easier discovery',evidence:'Fixture only',status:'observed',verification:'Fictional'}];
  d.business_evidence=[{change:'Clearer service links',source_title:'Fictional survey',source_url:'https://example.com/research',year:'2026',population:'Synthetic fixture',finding:'Fixture research finding',application:'Easier discovery for fictional customers',limitation:'Test only'}];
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
    await page.goto(origin+'/index.html');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert(await page.locator('img').evaluateAll(imgs=>imgs.every(i=>i.complete&&i.naturalWidth>0)));
    await page.locator('input[type=range]').first().press('End');
    assert.equal(await page.locator('.overlay').first().evaluate(el=>el.style.getPropertyValue('--reveal')),'100%');
    assert.equal(await page.getByRole('heading',{name:'Why these changes can help win customers'}).count(),0);
    assert.equal(await page.getByRole('link',{name:'Fictional survey'}).count(),0);
    assert.equal(await page.getByText('Fixture research finding',{exact:false}).count(),0);
    assert(await page.getByRole('heading',{name:'Clearer service links'}).isVisible());
    const internalReport=await readFile(join(dir,'output','report.md'),'utf8');
    assert.match(internalReport,/Fixture research finding/);
    assert(internalReport.includes('[Fictional survey](https://example.com/research)'));
    assert.equal(await page.locator('#roi').count(),0);
    await page.getByRole('link',{name:'Draft proposal'}).click();
    assert.match(await page.locator('h1').innerText(),/Fictional/);
    console.log(`PASS ${width}x${height}: responsive layout, image decode, slider, research kept internal, proposal navigation`);
  }
}finally{await browser.close();await new Promise(done=>server.close(done));await rm(dir,{recursive:true,force:true});}
