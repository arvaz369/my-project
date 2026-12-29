const { chromium } = require('C:/Users/Пользователь/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
const page=await browser.newPage({viewport:{width:390,height:844}});
const errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
await page.goto('file:///D:/Projects/my-project/first-tool/index.html');
const out={};
async function geometry(){return page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('body *')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden').filter(e=>{let r=e.getBoundingClientRect();return r.right>innerWidth+1||r.left< -1}).map(e=>e.id||e.className)}))}
out.initial={disabled:await page.locator('#next-button').isDisabled(),geometry:await geometry()};
await page.screenshot({path:'D:/Projects/my-project/audit-first-tool-step1.png',fullPage:true});
await page.locator('#landing-url').fill('bad link');await page.locator('#audience-business').check();out.urlError=await page.locator('#url-error').innerText();
await page.locator('#landing-url').fill('https://example.com/landing');
out.audiences=[];for(const a of ['business','expert','network']){await page.locator('#audience-'+a).check();out.audiences.push({a,checked:await page.locator('input[name=audience]:checked').count(),nextEnabled:await page.locator('#next-button').isEnabled()});}
await page.locator('#next-button').click();out.empty=await page.locator('#file-status').getAttribute('data-state');
out.services=[];for(const s of ['audit','bot','full']){await page.locator('#service-'+s).check();out.services.push({s,price:await page.locator('#live-price').innerText(),title:await page.locator('#live-service').innerText(),geometry:await geometry()});}
await page.locator('#screenshot-file').setInputFiles({name:'invalid.txt',mimeType:'text/plain',buffer:Buffer.from('test')});out.error={state:await page.locator('#file-status').getAttribute('data-state'),text:await page.locator('#file-status').innerText()};
await page.evaluate(()=>{window.observedStates=[];new MutationObserver(ms=>{for(const m of ms)window.observedStates.push({old:m.oldValue,current:m.target.dataset.state})}).observe(document.querySelector('#file-status'),{attributes:true,attributeFilter:['data-state'],attributeOldValue:true});});
const png=await page.screenshot();await page.locator('#screenshot-file').setInputFiles({name:'test-form.png',mimeType:'image/png',buffer:png});await page.waitForFunction(()=>document.querySelector('#file-status').dataset.state==='success');out.states=await page.evaluate(()=>window.observedStates);
await page.locator('#service-bot').check();out.botBlocked=await page.locator('#next-button').isDisabled();await page.locator('#audit-completed').check();out.botAllowed=await page.locator('#next-button').isEnabled();
await page.screenshot({path:'D:/Projects/my-project/audit-first-tool-step2.png',fullPage:true});
out.results=[];for(const s of ['bot','audit','full']){await page.locator('#service-'+s).check();await page.locator('#next-button').click();out.results.push({s,text:await page.locator('#step-3').innerText(),href:await page.locator('#telegram-link').getAttribute('href'),geometry:await geometry()});if(s==='full')await page.screenshot({path:'D:/Projects/my-project/audit-first-tool-step3.png',fullPage:true});await page.locator('#back-button').click();}
out.errors=errors;console.log(JSON.stringify(out,null,2));await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
