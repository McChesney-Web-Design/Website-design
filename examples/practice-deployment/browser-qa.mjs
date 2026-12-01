import {createRequire} from "node:module";
const {chromium} = createRequire(import.meta.url)("playwright");
const {AxeBuilder} = createRequire(import.meta.url)("@axe-core/playwright");
import assert from "node:assert/strict";
const url = process.argv[2] || "http://127.0.0.1:8765";
assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
const browser = await chromium.launch({headless:true, ...(process.env.CHROMIUM_PATH ? {executablePath:process.env.CHROMIUM_PATH} : {})});
try {
  const context = await browser.newContext();
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", e=>errors.push(e.message));
  let checks = 0;
  for (const width of [360,768,1440]) {
    await page.setViewportSize({width,height:900});
    for (const path of ["/","/services/","/contact/"]) {
      const response = await page.goto(url+path);
      assert.equal(response.status(),200);
      assert.equal(await page.locator("h1").count(),1);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
      assert.equal(await page.locator("nav a").count(),3);
      const result = await new AxeBuilder({page}).analyze();
      assert.deepEqual(result.violations.map(v=>v.id), [], "Accessibility violations");
      checks++;
    }
  }
  await page.goto(url);
  await page.keyboard.press("Tab");
  assert.equal(await page.locator(":focus").textContent(),"Skip to content");
  await page.getByRole("link",{name:"Services",exact:true}).click();
  assert.match(page.url(),/services\/$/);
  await page.getByRole("link",{name:"Contact",exact:true}).click();
  await page.getByLabel("Name",{exact:true}).fill("Synthetic Test");
  await page.getByLabel("Email",{exact:true}).fill("test@example.com");
  await page.getByLabel("Project description").fill("Practice only.");
  await page.getByRole("checkbox").check();
  await page.getByRole("button",{name:"Test inquiry"}).click();
  assert.match(await page.getByRole("status").textContent(),/No inquiry was sent/);
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({viewport_page_checks:checks,keyboard:true,navigation:true,synthetic_form_ui:true,page_errors:errors,performance:"not measured",axe:"passed automated checks"},null,2));
} finally {await browser.close();}
