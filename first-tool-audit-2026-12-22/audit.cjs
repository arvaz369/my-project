const fs = require('fs');
const path = require('path');
const { chromium } = require('C:/Users/Пользователь/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async () => {
 const out = __dirname;
 const browser = await chromium.launch({headless:true, executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 const report = {browser:await browser.version(), cases:[]};
 for (const width of [1280,390]) {
  const page = await browser.newPage({viewport:{width,height:844}, deviceScaleFactor:1});
  const errors = [], requests=[];
  page.on('pageerror',e=>errors.push({type:'pageerror',message:e.message}));
  page.on('console',m=>{if(m.type()==='error')errors.push({type:'console',message:m.text()})});
  page.on('request',r=>requests.push(r.url()));
  await page.goto('file:///D:/Projects/my-project/first-tool/index.html');
  const result={width,checks:[],errors,requests};
  async function check(name) {
   const data=await page.evaluate(()=>{
    const shown=el=>!!(el.getClientRects().length && getComputedStyle(el).visibility!=='hidden');
    const overflow=[...document.querySelectorAll('body *')].filter(shown).filter(e=>{const r=e.getBoundingClientRect();return r.left < -1 || r.right>innerWidth+1}).map(e=>({tag:e.tagName,id:e.id,text:e.textContent.slice(0,100)}));
    const clipped=[...document.querySelectorAll('p,h1,h2,h3,button,a,dd,dt,strong,span')].filter(shown).filter(e=>e.scrollWidth>e.clientWidth+1 && e.clientWidth>0).map(e=>({id:e.id,tag:e.tagName,text:e.textContent}));
    return {viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,overflow,clipped,step:[...document.querySelectorAll('.step')].filter(shown).map(e=>e.id),nextDisabled:document.querySelector('#next-button').disabled,fileState:document.querySelector('#file-status').dataset.state,text:document.body.innerText};
   });
   result.checks.push({name,...data});
  }
  await check('initial');
  await page.screenshot({path:path.join(out,`${width}-step1.png`),fullPage:true});
  const image = await page.screenshot();
  await page.locator('#landing-url').fill('bad input');
  await page.locator('#landing-url').blur();
  await check('invalid-url');
  await page.locator('#landing-url').fill('example.com/landing');
  await page.locator('#next-button').click();
  await page.evaluate(()=>{
   window.auditStates=['empty'];
   new MutationObserver(records=>{for(const r of records)if(r.attributeName==='data-state')window.auditStates.push(r.target.dataset.state)}).observe(document.querySelector('#file-status'),{attributes:true});
  });
  await check('step2-empty');
  await page.locator('#screenshot-file').setInputFiles({name:'invalid.txt',mimeType:'text/plain',buffer:Buffer.from('test')});
  await check('invalid-file');
  await page.locator('#screenshot-file').setInputFiles({name:'broken.png',mimeType:'image/png',buffer:Buffer.from('broken image')});
  await page.waitForFunction(()=>document.querySelector('#file-status').dataset.state==='error');
  await check('broken-image');
  await page.locator('#screenshot-file').setInputFiles({name:'form.png',mimeType:'image/png',buffer:image});
  await page.waitForFunction(()=>document.querySelector('#file-status').dataset.state==='success');
  await check('valid-image');
  await page.screenshot({path:path.join(out,`${width}-step2.png`),fullPage:true});
  await page.locator('#screenshot-file').setInputFiles({name:'very-long-form-screenshot-name-for-checking-layout-on-mobile-device-0123456789.png',mimeType:'image/png',buffer:image});
  await page.waitForFunction(()=>document.querySelector('#file-status').dataset.state==='success');
  await check('replace-image');
  await page.locator('#next-button').click();
  await check('step3');
  result.telegram=await page.locator('#telegram-link').getAttribute('href');
  result.fileStates=await page.evaluate(()=>window.auditStates);
  await page.screenshot({path:path.join(out,`${width}-step3.png`),fullPage:true});
  await page.locator('#back-button').click();
  await page.locator('#back-button').click();
  await page.locator('#landing-url').fill('https://example.org/'+ 'long-path-'.repeat(20));
  await page.locator('#next-button').click();
  await check('changed-url-step2');
  await page.locator('#next-button').click();
  await check('changed-url-step3');
  result.changedTelegram=await page.locator('#telegram-link').getAttribute('href');
  report.cases.push(result);
  await page.close();
 }
 await browser.close();
 fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2));
 console.log(JSON.stringify(report.cases.map(c=>({width:c.width,errors:c.errors,requests:c.requests,fileStates:c.fileStates,telegram:c.telegram,checks:c.checks.map(({text,...x})=>x)})),null,2));
})().catch(e=>{console.error(e);process.exit(1)});
