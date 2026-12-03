// Chrome with shipped assets and mocked APIs only; no device, model or server.
const {chromium}=require(process.env.TC_PLAYWRIGHT_MODULE||'playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.TC_BROWSER_EXECUTABLE?{executablePath:process.env.TC_BROWSER_EXECUTABLE}:{})});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[],posts=[];let acknowledged=false;
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',async route=>{
   const req=route.request(),u=new URL(req.url()),name=u.pathname.split('/').pop();
   if(req.method()==='POST')posts.push({path:u.pathname,body:req.postDataJSON()});
   if(u.pathname==='/axefx3')return route.fulfill({contentType:'text/html',body:fs.readFileSync(path.join(__dirname,'../ui/axefx3.html'),'utf8')});
   if(u.pathname==='/axefx3.js')return route.fulfill({contentType:'text/javascript',body:fs.readFileSync(path.join(__dirname,'../ui/axefx3.js'),'utf8')});
   if(u.pathname==='/axefx3.css')return route.fulfill({contentType:'text/css',body:fs.readFileSync(path.join(__dirname,'../ui/index.html'),'utf8').split('<style>')[1].split('</style>')[0]});
   if(u.pathname.startsWith('/language/'))return route.fulfill({contentType:name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'application/json',body:fs.readFileSync(path.join(__dirname,'../ui/languages',name))});
   if(u.pathname==='/api/device')return route.fulfill({json:{active:'axefx3',detected:[{kind:'axefx3'}]}});
   if(u.pathname==='/api/axefx3/compatibility'){
    assert.deepEqual(req.postDataJSON(),{firmware:'33.02.20261113',variant:'mk2',acknowledged:true});
    acknowledged=true;return route.fulfill({json:{acknowledged:true,hardware_written:false}});
   }
   if(u.pathname==='/api/axefx3/state')return route.fulfill({json:{connected:true,firmware:'33.02.20261113',preset:329,name:'<EMPTY>',scene:1,
    profile:{variant:'mk2',write_supported:false},workspace:{pid:321,revision:'test'},cab_count:2048,route:[],
    scene_names:Array.from({length:8},(_,i)=>[i+1,'Scene '+(i+1)]),request_scene_limit:8,
    official33_supported:acknowledged,controller_bindings_supported:false,
    route_problem:acknowledged?null:'Firmware differs; confirmation required',
    planning:{backend:'codex',service:'Codex',problem:''},
    compatibility:{available:true,acknowledged,firmware:'33.02.20261113',baseline:'33.01.20261031',variant:'mk2'},
    firmware_inheritance:{inherited:Array(100).fill('approved'),test_required:['changed'],information_required:['unknown']},
    firmware_comparison:{status:'compared',unchanged_controls:2881,changes:[{family:'NAM',parameter_id:18,change:'added',tc_status:'not_enabled_by_this_comparison'}]}}});
   if(u.pathname.endsWith('/tone3000/status'))return route.fulfill({json:{configured:false,connected:false}});
   return route.fulfill({json:{}});
  });
  await page.goto('http://127.0.0.1:8909/axefx3');
  await page.locator('#firmwareCompatibilityAck').waitFor({state:'visible'});
  assert(await page.locator('#firmwareCompatibilityConfirm').isDisabled());assert.equal(posts.length,0);
  assert((await page.locator('#firmwareCompatibility').innerText()).includes('2881'));
  assert((await page.locator('#firmwareCompatibility').innerText()).includes('100 unchanged control scopes; 1 require delta tests; 1 need information'));
  await page.locator('#prompt').fill('Preserve my eight-scene request');
  await page.locator('#firmwareCompatibilityAck').check();await page.locator('#firmwareCompatibilityConfirm').click();
  await page.waitForFunction(()=>document.querySelector('#firmwareCompatibilityConfirm').hidden);
  assert.equal(posts.length,1);assert.equal(await page.locator('#prompt').inputValue(),'Preserve my eight-scene request');
  assert(await page.locator('#wah').isDisabled());
  assert(posts.every(p=>!p.path.includes('send')&&!p.path.includes('store')));assert.deepEqual(errors,[]);
  console.log('PASS: explicit firmware consent, no automatic consent/SEND/Store, retained request, visible metadata differences, separate controller gate. Mock APIs only.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
