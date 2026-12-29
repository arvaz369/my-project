const {chromium}=require('playwright');
const fs=require('fs');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:390,height:844}});
 const errors=[];const results=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 const check=(name,ok,details)=>{results.push({name,ok,details});if(!ok) console.log('FAIL',name,details)};
 const layout=async(name)=>{
  const data=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth,bad:[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height&&(r.right>innerWidth+1||r.left< -1||(e.tagName!=='INPUT'&&e.clientWidth>0&&e.scrollWidth>e.clientWidth+1))}).map(e=>({tag:e.tagName,id:e.id,text:e.textContent.slice(0,100),w:e.clientWidth,sw:e.scrollWidth}))}));
  check(name,data.width===data.scroll&&data.bad.length===0,data);
 };
 await page.goto('file:///D:/Projects/my-project/first-tool/index.html');
 check('initial disabled',await page.locator('#next-button').isDisabled());
 await layout('390 step1 empty');
 await page.screenshot({path:'audit-first-tool-step1.png',fullPage:true});
 await page.locator('#landing-url').fill('incorrect');await page.locator('#landing-url').blur();await page.locator('#audience-business').check();
 check('url error',await page.locator('#url-error').isVisible()&&await page.locator('#next-button').isDisabled());
 await page.locator('#landing-url').fill('https://example.com/landing');
 for(const a of ['business','expert','network']){
  await page.locator('#audience-'+a).check();
  check('audience '+a,await page.locator('input[name=audience]:checked').count()===1&&await page.locator('#next-button').isEnabled(),await page.locator('#live-audience').textContent());
 }
 await page.locator('#next-button').click();
 check('empty state',await page.locator('#file-status').getAttribute('data-state')==='empty');
 await layout('390 step2 empty');
 await page.locator('#screenshot-file').setInputFiles({name:'invalid.txt',mimeType:'text/plain',buffer:Buffer.from('test')});
 check('error state',await page.locator('#file-status').getAttribute('data-state')==='error'&&await page.locator('#next-button').isDisabled());
 await layout('390 step2 error');
 await page.evaluate(()=>{window.auditStates=[];new MutationObserver(records=>{for(const r of records)window.auditStates.push({old:r.oldValue,current:r.target.dataset.state})}).observe(document.querySelector('#file-status'),{attributes:true,attributeFilter:['data-state'],attributeOldValue:true});});
 const shot=await page.screenshot();
 await page.locator('#screenshot-file').setInputFiles({name:'form.png',mimeType:'image/png',buffer:shot});
 await page.waitForFunction(()=>document.querySelector('#file-status').dataset.state==='success');
 const states=await page.evaluate(()=>window.auditStates);
 check('loading state',states.some(x=>x.old==='loading'||x.current==='loading'),states);
 check('success state',await page.locator('#screenshot-preview').isVisible());
 for(const [s,price] of [['audit','3 900'],['bot','6 000'],['full','9 900']]){
  await page.locator('#service-'+s).check();
  check('live price '+s,(await page.locator('#live-price').textContent()).replace(/\s/g,' ').includes(price),await page.locator('#live-service').textContent());
  if(s==='bot'){
   check('bot requires prior audit',await page.locator('#next-button').isDisabled());
   await page.locator('#audit-completed').check();
  }
  await layout('390 step2 '+s);
  if(s==='full')await page.screenshot({path:'audit-first-tool-step2.png',fullPage:true});
  await page.locator('#next-button').click();
  const href=await page.locator('#telegram-link').getAttribute('href');const u=new URL(href);
  check('result '+s,await page.locator('#step-3').isVisible()&&await page.locator('#telegram-link').isVisible(),await page.locator('#summary-service').textContent());
  check('telegram '+s,u.origin+u.pathname==='https://telegram.me/pavplotnikov'&&u.searchParams.get('text').includes('Сетевой предприниматель')&&u.searchParams.get('text').includes('https://example.com/landing')&&u.searchParams.get('text').includes('form.png'),u.searchParams.get('text'));
  await layout('390 step3 '+s);
  if(s==='full')await page.screenshot({path:'audit-first-tool-step3.png',fullPage:true});
  await page.locator('#back-button').click();
 }
 await page.locator('#screenshot-file').setInputFiles({name:'очень-длинное-имя-скриншота-'.repeat(8)+'.png',mimeType:'image/png',buffer:shot});
 await page.waitForFunction(()=>document.querySelector('#file-status').dataset.state==='success');
 await layout('390 long filename');
 await page.locator('#next-button').click();await layout('390 result long filename');
 await page.setViewportSize({width:1280,height:900});await layout('1280 result');
 const edgeCases=[];
 await page.setViewportSize({width:390,height:844});
 for(let i=0;i<3;i++){
  await page.reload();
  await page.locator('#landing-url').fill('incorrect');
  await page.locator('#audience-business').click();
  edgeCases.push({selected:await page.locator('#audience-business').isChecked(),errorVisible:await page.locator('#url-error').isVisible()});
 }
 check('first audience click after invalid URL',edgeCases.every(x=>x.selected),edgeCases);
 check('console clean',errors.length===0,errors);
 fs.writeFileSync('audit-first-tool-2026-12-23.json',JSON.stringify({results,errors},null,2));
 console.log(JSON.stringify({results,errors},null,2));
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
