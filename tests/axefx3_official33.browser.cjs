// Shipped UI and mocked APIs only. No native MIDI, selected AI or account calls.
const {chromium}=require(process.env.TC_PLAYWRIGHT_MODULE||'playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.TC_BROWSER_EXECUTABLE?{executablePath:process.env.TC_BROWSER_EXECUTABLE}:{})});
 try{
  const page=await browser.newPage();const errors=[],plans=[],sends=[];let blocked=false;
  page.on('pageerror',e=>errors.push(e.message));
  const routeNames=['Input 1','Wah 1','Drive 1','Compressor 1','Amp 1','Cab 1','Chorus 1','Delay 1','Reverb 1','Graphic EQ 1','Parametric EQ 1','Pitch 1','Volume/Pan 1','Output 1'];
  const design={voices:Array.from({length:4},(_,n)=>({amp_model:'Test Amp '+n,amp:{gain:4+n,bass:4,mid:6,treble:5,master:5,depth:2,presence:4,level:-18},wah:{frequency_min:350,frequency_max:2200},delay:{time_ms:350,feedback:24,mix:18},reverb:{time_s:1.2,mix:8}})),
   scenes:Array.from({length:8},(_,n)=>({name:'Scene '+(n+1),voice:n%4,effects:['reverb',...(n%2?['wah','delay']:[])],intent:'Different role '+n})),controllers:[{target:'wah',source:'External 2',auto_engage:'Fast Pos'}]};
  const proposal={mode:'official33',name:'AI-Test',summary:'Settings, not a listening claim.',target:{preset:324,name:'<EMPTY>',scene:1},token:'test-only-reviewed-token',design,required_route:routeNames,scenes:design.scenes.map(s=>s.name),cab_choices:design.voices.map(()=>({name:'Factory test cabinet'})),warnings:['No Store'],actions:[{kind:'param',eid:58,pid:1,value:5}]};
  await page.route('**/*',async route=>{
   const req=route.request(),u=new URL(req.url()),name=u.pathname.split('/').pop();
   if(u.pathname.startsWith('/language/'))return route.fulfill({contentType:name.endsWith('.json')?'application/json':'text/javascript',body:fs.readFileSync(path.join(__dirname,'../ui/languages',name))});
   if(u.pathname==='/axefx3'||u.pathname==='/axefx3.js')return route.fulfill({contentType:name.endsWith('.js')?'text/javascript':'text/html',body:fs.readFileSync(path.join(__dirname,'../ui',name==='axefx3'?'axefx3.html':name))});
   if(u.pathname==='/axefx3.css')return route.fulfill({contentType:'text/css',body:fs.readFileSync(path.join(__dirname,'../ui/index.html'),'utf8').split('<style>')[1].split('</style>')[0]});
   if(u.pathname==='/api/device')return route.fulfill({json:{detected:[{kind:'axefx3'}],active:'axefx3'}});
   if(u.pathname==='/api/axefx3/state')return route.fulfill({json:{connected:true,preset:324,name:'<EMPTY>',scene:1,firmware:'33.01.20261031',profile:{variant:'mk2',preset_count:1024},official33_supported:true,ai_clarification_supported:true,request_scene_limit:8,route:[],cab_count:0,route_problem:blocked?'Existing graph is read-only':null}});
   if(u.pathname==='/api/axefx3/plan'){plans.push(req.postDataJSON());return route.fulfill({json:proposal});}
   if(u.pathname==='/api/axefx3/send'){sends.push(req.postDataJSON());return route.fulfill({json:{ok:true,stored:false,results:[{ok:true}],skipped:0,detail:'Mocked verification only'}});}
   if(u.pathname==='/api/axefx3/discard')return route.fulfill({json:{ok:true}});
   return route.fulfill({status:404,body:''});
  });
  await page.goto('http://tc.local/axefx3');await page.waitForFunction(()=>!busy&&state?.connected);
  assert(!(await page.locator('#requestNext').innerText()).includes('Import an available cab'));
  await page.locator('#requestOptions').evaluate(e=>e.open=true);await page.selectOption('#scenes','8');
  await page.selectOption('#volumeSource','External 1');await page.selectOption('#pitchSource','External 2');
  await page.fill('#prompt','Create an eight-scene preset. Each voice serves two scenes. Wah on External 2.');
  assert(await page.evaluate(()=>intakeResolution.scene_count_override&&intakeSceneCount===8));
  await page.click('#engage');await page.waitForFunction(()=>!busy&&currentStage===1);
  assert.equal(plans.length,1);assert.equal(plans[0].scenes,8);assert.equal(plans[0].resolution.scene_count_override,true);
  assert.equal(plans[0].volume_source,'External 1');assert.equal(plans[0].pitch_source,'External 2');
  assert.equal(await page.locator('#sceneRows tr').count(),8);assert.match(await page.locator('#controllerChoice').innerText(),/External 2/);
  assert(await page.locator('#storePanel').isHidden());
  assert.equal(sends.length,0);await page.click('#reviewbtn');await page.click('#toconfirm');
  assert(await page.locator('#apply').isDisabled());await page.check('#confirmed');assert(await page.locator('#apply').isDisabled());await page.check('#muted');await page.click('#apply');
  await page.waitForFunction(()=>!busy&&currentStage===4);assert.equal(sends.length,1);assert(sends[0].external_audio_muted&&sends[0].target_confirmed);
  blocked=true;await page.reload();await page.waitForFunction(()=>!busy&&state?.route_problem);assert(await page.locator('#engage').isDisabled());
  assert.deepEqual(errors,[]);console.log('PASS official33 eight-scene review, explicit form count, two acknowledgements, blocked graph; all APIs mocked');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
