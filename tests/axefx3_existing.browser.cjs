// Shipped application, fake APIs only. Never native MIDI or an AI account.
const {chromium}=require(process.env.TC_PLAYWRIGHT_MODULE||'playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
(async()=>{const browser=await chromium.launch({headless:true,...(process.env.TC_BROWSER_EXECUTABLE?{executablePath:process.env.TC_BROWSER_EXECUTABLE}:{})});
try{
 const page=await browser.newPage({viewport:{width:1440,height:1000}}),errors=[],posts=[];
 page.on('pageerror',e=>errors.push(e.message));let ask=false,failSend=false,preset=323,scene=2,scanCount=0;
 const scenes=Array.from({length:8},(_,i)=>'Original '+(i+1));
 const proposal={mode:'existing33',name:'Original reference',summary:'A scalar delta, not a rebuild.',target:{preset:323,name:'Original reference',scene:2},
  token:'existing-proposal-token-for-tests',scenes,target_scenes:[1,2,3,4,5,6,7,8],required_route:['Original routing preserved'],design:{},
  scene_goals:scenes.map((_,i)=>({scene:i+1,target:'Warm bluesrock body, original role preserved.'})),
  changes:[{effect_id:58,channel:'A',parameter:'DISTORT_DRIVE',model:'Plexi',current:5,value:4.8,affected_scenes:[1,3,5,7],reason:'Retain attack and warm breakup.'},
   {effect_id:67,channel:'A',parameter:'REVERB_LEVEL',model:'Medium Plate',current:-11.6,value:-10,affected_scenes:[1,2,3,4,5,6,7,8],reason:'More parallel ambience, dry path preserved.'},
   {effect_id:58,channel:'A',parameter:'DISTORT_HITREBLE',label:'High Treble',unit:'dB',model:'59 Bassguy Bright',current:0,value:1,affected_scenes:[1,2,3,4,5,6,7,8],reason:'A modest upper-frequency lift.'}],
  preserved:['Original grid','All controller records','All scene channels and bypass states','All other values'],warnings:['No Store or limiter'],actions:[{kind:'existing_param'},{kind:'existing_param'},{kind:'existing_param'}]};
 await page.route('**/*',route=>{
  const req=route.request(),u=new URL(req.url()),name=u.pathname.split('/').pop();
  if(req.method()==='POST')posts.push({path:u.pathname,body:req.postDataJSON()});
  if(u.pathname.startsWith('/language/'))return route.fulfill({contentType:name.endsWith('.json')?'application/json':'text/javascript',body:fs.readFileSync(path.join(__dirname,'../ui/languages',name))});
  if(u.pathname==='/axefx3'||u.pathname==='/axefx3.js')return route.fulfill({contentType:name.endsWith('.js')?'text/javascript':'text/html',body:fs.readFileSync(path.join(__dirname,'../ui',name==='axefx3'?'axefx3.html':name))});
  if(u.pathname==='/axefx3.css')return route.fulfill({contentType:'text/css',body:fs.readFileSync(path.join(__dirname,'../ui/index.html'),'utf8').split('<style>')[1].split('</style>')[0]});
  if(u.pathname==='/api/device')return route.fulfill({json:{detected:[{kind:'axefx3'}],active:'axefx3'}});
  if(u.pathname==='/api/axefx3/state')return route.fulfill({json:{connected:true,preset,name:'Original reference',scene,firmware:'33.01.20261031',profile:{variant:'mk2',preset_count:1024},official33_supported:true,existing_edit_supported:true,ai_clarification_supported:true,navigation_supported:true,scene_names:scenes.map((n,i)=>[i+1,n]),route:[],cab_count:0,route_problem:'Original chain is outside the NEW builder'}});
  if(u.pathname==='/api/axefx3/existing/scan')return route.fulfill({json:{token:'scan-token-'+(++scanCount),preset:[323,'Original reference'],scene:2,editable_parameters:[{effect_id:58,channel:'A',parameter:'DISTORT_DRIVE',active_scenes:[1,3,5,7],affected_scenes:[1,3,5,7]}],scene_survey_verified:true}});
  if(u.pathname==='/api/axefx3/existing/plan'){
   if(ask){ask=false;return route.fulfill({json:{needs_clarification:true,dialogue_token:'question-token-for-existing-tests',dialogue_history:[],intake:{ready:false,scenes:8,message:'Choose a direction.',questions:[{id:'direction',kind:'answer',text:'Darker or brighter?',suggestions:[]}]}}});}
   return route.fulfill({json:proposal});
  }
  if(u.pathname==='/api/axefx3/send')return route.fulfill({json:{ok:!failSend,stored:false,sent:3,skipped:0,results:[{ok:!failSend,detail:failSend?'Readback differs':'Delta verified'}],detail:failSend?'Stopped; no retry':'All original eight scene maps verified'}});
  if(u.pathname==='/api/axefx3/discard')return route.fulfill({json:{ok:true}});
  return route.fulfill({status:404,body:''});
 });
 await page.goto('http://tc.local/axefx3');await page.waitForFunction(()=>!busy&&state?.existing_edit_supported);
 assert(await page.locator('#engage').isDisabled());await page.selectOption('#existingMode','edit');await page.waitForFunction(()=>!busy);
 assert(await page.locator('#engage').isDisabled());assert(await page.locator('#existingScan').isDisabled());
 await page.check('#existingTargetAck');assert(await page.locator('#existingScan').isDisabled());await page.check('#existingScanMute');
 await page.click('#existingScan');await page.waitForFunction(()=>!busy&&existingScan);
 assert.equal(posts.filter(p=>p.path.endsWith('/existing/scan')).length,1);
 assert.equal(posts.at(-1).body.external_audio_muted,true);assert.equal(posts.at(-1).body.target_confirmed,true);
 assert.equal(await page.locator('#scenes').inputValue(),'8');assert(await page.locator('#scenes').isDisabled());
 await page.fill('#prompt','Make all eight existing scenes dark bluesrock; keep every block and controller.');
 ask=true;await page.click('#engage');await page.waitForFunction(()=>!busy&&dialogueQuestions.length);
 await page.locator('[data-ai-answer=direction]').fill('Darker, with pick attack retained.');
 await page.click('#engage');await page.waitForFunction(()=>!busy&&proposal?.mode==='existing33').catch(async error=>{
  error.message+=' / UI status: '+await page.locator('#status').textContent();throw error;
 });
 assert.equal(posts.filter(p=>p.path==='/api/axefx3/plan').length,0);
 const planned=posts.filter(p=>p.path.endsWith('/existing/plan'));
 assert.equal(planned.length,2);assert.deepEqual(planned[1].body.answers,[{id:'direction',text:'Darker, with pick attack retained.'}]);
 assert.match(await page.locator('#existingDelta0').textContent(),/DISTORT_DRIVE: 5 → 4.8/);
 assert.match(await page.locator('#existingDelta0').textContent(),/Affected scenes: 1, 3, 5, 7/);
 assert.match(await page.locator('#existingDelta0').textContent(),/High Treble \(DISTORT_HITREBLE\): 0 dB.*1 dB/);
 await page.click('#reviewbtn');assert(await page.locator('#sceneTable').isHidden());assert(await page.locator('#existingDelta1').isVisible());
 assert(await page.locator('#pedalReview').isHidden());assert.match(await page.locator('#existingDelta1').textContent(),/All controller records/);
 assert.match(await page.locator('#existingDelta1').textContent(),/High Treble \(DISTORT_HITREBLE\): 0 dB.*1 dB/);
 for(const width of [1180,1440]){await page.setViewportSize({width,height:1000});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));}
 await page.click('#toconfirm');assert(await page.locator('#apply').isDisabled());
 await page.check('#confirmed');assert(await page.locator('#apply').isDisabled());await page.check('#muted');await page.click('#apply');
 await page.waitForFunction(()=>!busy&&currentStage===4);
 assert.match(await page.locator('#resultText').textContent(),/eight scene maps verified/);
 assert.equal(posts.filter(p=>p.path==='/api/axefx3/send').length,1);assert.equal(await page.evaluate(()=>existingScan),null);
 await page.click('#returnRequest');assert(await page.locator('#engage').isDisabled());
 await page.evaluate(()=>{state.preset=324;existingControls();});
 assert(!(await page.locator('#existingTargetAck').isChecked()));
 assert(!(await page.locator('#existingScanMute').isChecked()));
 assert(await page.locator('#existingScan').isDisabled());
 assert.deepEqual(errors,[]);console.log('PASS existing-preset explicit survey consent, text clarification, old/new shared-channel deltas, normal confirm/SEND and fresh scan after send; all APIs mocked');
}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
