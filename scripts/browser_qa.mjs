// Batched functional/rendered QA for an explicitly local built site.
// Reuses the existing pinned Playwright/axe dependencies and never contacts a live client.
import {createRequire} from "node:module";
import {readFile, mkdir, writeFile} from "node:fs/promises";
import {resolve, join} from "node:path";
import {createHash} from "node:crypto";
import {parseArgs} from "node:util";

const args = parseArgs({options:{
  url:{type:"string"}, routes:{type:"string"}, output:{type:"string"},
  visual:{type:"string",multiple:true}, compare:{type:"string"},
  "demo-inquiry":{type:"string"}, widths:{type:"string",default:"360,768,1440"}
}}).values;
const base = new URL(args.url || "");
if (base.protocol !== "http:" || base.hostname !== "127.0.0.1" || !base.port || base.pathname !== "/" || base.search || base.hash)
  throw new Error("Use a loopback HTTP origin only; no external probing.");
const requireLocal = createRequire(join(process.cwd(), "package.json"));
const requirePractice = createRequire(new URL("../examples/practice-deployment/package.json",import.meta.url));
function get(name) {
  try {return requireLocal(name);} catch {return requirePractice(name);}
}
const {chromium} = get("playwright");
const {AxeBuilder} = get("@axe-core/playwright");
const routes = JSON.parse(await readFile(args.routes,"utf8"));
if (!Array.isArray(routes) || !routes.length || routes.some(r=>typeof r!=="string" || !r.startsWith("/") || r.startsWith("//") || r.includes("..") || r.includes("\\") || new URL(r,base).origin!==base.origin)) throw new Error("Expected local absolute page paths");
const widths=args.widths.split(",").map(Number);
if (!widths.length || widths.some(n=>!Number.isInteger(n)||n<320||n>2560)) throw new Error("Invalid viewport");
const output=resolve(args.output);
await mkdir(output,{recursive:true});
const browser=await chromium.launch({headless:true,...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{})});
const result={browser:browser.version(),mode:"headless desktop Chromium resized, not physical devices",widths,pages:[],issues:[],screenshots:[],navigation:false,keyboard:false,inquiry:"not requested",performance:"not measured"};
const fail = (route,width,message)=>result.issues.push({route,width,message});
let current="/",width=widths[0], outbound=[];
try{
  const context=await browser.newContext({reducedMotion:"reduce"});
  await context.route("**/*",async route=>{
    const url=new URL(route.request().url());
    if(url.origin===base.origin || url.protocol==="data:") return route.continue();
    outbound.push(url.origin);
    return route.abort();
  });
  const page=await context.newPage();
  page.on("pageerror",e=>fail(current,width,"Page error: "+e.message));
  page.on("console",msg=>{if(msg.type()==="error")fail(current,width,"Console error: "+msg.text());});
  page.on("response",res=>{if(res.url().startsWith(base.origin)&&res.status()>=400)fail(current,width,"Local resource HTTP "+res.status()+": "+new URL(res.url()).pathname);});
  for(width of widths){
    await page.setViewportSize({width,height:900});
    for(current of routes){
      const response=await page.goto(new URL(current,base).href,{waitUntil:"networkidle"});
      if(!response || response.status()!==200){fail(current,width,"Page did not return 200");continue;}
      if(await page.locator("h1").count()!==1)fail(current,width,"Expected one H1");
      if(!await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))fail(current,width,"Horizontal overflow");
      if(!await page.locator("nav a").count())fail(current,width,"Missing navigation");
      const broken=await page.locator("img").evaluateAll(images=>images.filter(i=>!i.complete||!i.naturalWidth).map(i=>i.getAttribute("src")));
      if(broken.length)fail(current,width,"Broken image: "+broken.join(", "));
      const axe=await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]).analyze();
      for(const violation of axe.violations)fail(current,width, "axe "+violation.id+" ("+violation.impact+") "+violation.nodes.map(n=>n.target.join(" ")).join(", "));
      result.pages.push({route:current,width,axe_violations:axe.violations.length});
      if((args.visual||[routes[0]]).includes(current)){
        await page.evaluate(()=>document.fonts.ready);
        const name=(current==="/"?"home":current.replace(/^\/|\/$/g,"").replaceAll("/","-"))+"-"+width+".png";
        const bytes=await page.screenshot({path:join(output,name),animations:"disabled",fullPage:true});
        result.screenshots.push({route:current,width,height:900,file:name,sha256:createHash("sha256").update(bytes).digest("hex")});
      }
    }
  }
  width=widths[0];current=routes[0];
  await page.setViewportSize({width,height:900});
  await page.goto(new URL(current,base).href);
  await page.keyboard.press("Tab");
  result.keyboard=await page.locator(":focus").evaluate(el=>el.textContent.toLowerCase().includes("skip")&&el.getAttribute("href")==="#main").catch(()=>false);
  if(!result.keyboard)fail(current,width,"First keyboard focus is not a skip link");
  const links=await page.locator("nav[aria-label=Primary] a").evaluateAll(els=>els.map(e=>({href:e.href,text:e.textContent})));
  const next=links.find(e=>new URL(e.href).origin===base.origin && e.href!==page.url());
  if(next){
    await page.locator("nav[aria-label=Primary] a").filter({hasText:next.text}).first().click();
    result.navigation=page.url()===next.href;
  }else result.navigation=links.length>0;
  if(!result.navigation)fail(current,width,"Representative navigation failed");
  if(args["demo-inquiry"]){
    current=args["demo-inquiry"];
    if(new URL(current,base).origin!==base.origin)throw new Error("Inquiry route is not local");
    await page.goto(new URL(current,base).href,{waitUntil:"networkidle"});
    const guided = page.locator("[data-preview-estimate]");
    const submitted = [];
    const observe = request => {
      if (request.isNavigationRequest() || request.method() !== "GET"
          || ["fetch","xhr"].includes(request.resourceType())) submitted.push(request.resourceType());
    };
    page.on("request",observe);
    if(await guided.count()){
      await guided.getByRole("button",{name:"Next"}).click();
      if(!await guided.getByLabel("Example project type",{exact:true}).isVisible()) fail(current,width,"Guided inquiry skipped required example");
      await guided.getByLabel("Example project type",{exact:true}).selectOption({index:1});
      await guided.getByRole("button",{name:"Next"}).click();
      await guided.getByLabel("Example timeframe",{exact:true}).selectOption({index:1});
      const budget = guided.getByLabel("Example budget range",{exact:true});
      if(await budget.count()){
        await guided.getByRole("button",{name:"Next"}).click();
        await budget.selectOption({index:1});
      }
      await guided.getByRole("button",{name:"Finish example"}).click();
      if(await page.locator("form").count()) fail(current,width,"Guided preview contains a form");
    }else{
      await page.getByLabel("Example project type").selectOption({index:1});
      await page.getByRole("button",{name:"Preview next step"}).click();
    }
    const status=await page.getByRole("status").textContent();
    page.off("request",observe);
    result.inquiry=/No (?:inquiry|request) was sent(?: or stored)?\./.test(status) && !submitted.length?"passed":"failed";
    if(result.inquiry!=="passed")fail(current,width,"Demo inquiry did not confirm non-delivery");
  }
  if(outbound.length)fail(current,width,"Blocked unexpected external requests: "+[...new Set(outbound)].join(", "));
}finally{
  await browser.close();
}
if(args.compare){
  const prior=JSON.parse(await readFile(args.compare,"utf8"));
  result.visual_comparison=prior.browser===result.browser?result.screenshots.map(item=>{
    const old=prior.screenshots.find(p=>p.route===item.route&&p.width===item.width&&p.height===item.height);
    return {route:item.route,width:item.width,status:!old?"not captured":old.sha256===item.sha256?"unchanged bytes":"review changed capture"};
  }):"Different browser versions; not comparable";
}
result.passed=result.issues.length===0;
await writeFile(join(output,"browser-report.json"),JSON.stringify(result,null,2)+"\n");
console.log(JSON.stringify({passed:result.passed,page_viewport_checks:result.pages.length,screenshots:result.screenshots.length,keyboard:result.keyboard,navigation:result.navigation,inquiry:result.inquiry,issues:result.issues},null,2));
process.exitCode=result.passed?0:1;
