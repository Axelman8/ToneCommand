// Shipped UI and mocked APIs only. No native MIDI, selected AI or account calls.
const {chromium}=require(process.env.TC_PLAYWRIGHT_MODULE||'playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.TC_BROWSER_EXECUTABLE?{executablePath:process.env.TC_BROWSER_EXECUTABLE}:{})});
 try{
  const page=await browser.newPage();const errors=[],plans=[],sends=[],revisions=[],stores=[];let blocked=false,refuseRevision=false,profileMode='official',connected=true,preset=324,storePreviews=0,discards=0,dynacabEnabled=false;
  page.on('pageerror',e=>errors.push(e.message));
  const routeNames=['Input 1','Wah 1','Drive 1','Compressor 1','Amp 1','Cab 1','Chorus 1','Delay 1','Reverb 1','Graphic EQ 1','Parametric EQ 1','Pitch 1','Volume/Pan 1','Output 1'];
  const reference={blocks:[{family:'REVERB',instance:2,effect_id:67,channel:'A',bypassed_in_current_scene:false}],
    edges:[{source:[4,9],target:[5,10]}],split_points:[[4,8]],merge_points:[[4,11]],custom_modifier_count:3};
  const design={voices:Array.from({length:4},(_,n)=>({amp_model:'Test Amp '+n,amp:{gain:4+n,bass:4,mid:6,treble:5,master:5,depth:2,presence:4,level:-18},wah:{frequency_min:350,frequency_max:2200},delay:{time_ms:350,feedback:24,mix:18},reverb:{time_s:1.2,mix:8}})),
   scenes:Array.from({length:8},(_,n)=>({name:'Scene '+(n+1),voice:n%4,effects:['reverb',...(n%2?['wah','delay']:[])],intent:'Different role '+n})),controllers:[{target:'wah',source:'External 2',auto_engage:'Fast Pos'}]};
  const proposal={mode:'official33',name:'AI-Test',summary:'Settings, not a listening claim.',target:{preset:324,name:'<EMPTY>',scene:1},token:'test-only-reviewed-token',design,output_level_db:-6,output_staging_level_db:-18,required_route:routeNames,scenes:design.scenes.map(s=>s.name),cab_choices:design.voices.map(()=>({name:'Factory test cabinet'})),warnings:['No Store'],actions:[{kind:'param',eid:58,pid:1,value:5}]};
  proposal.amp_details=[{voice:0,parameter:'DISTORT_TRIM',label:'Input Trim',value:1.1,unit:''},
   {voice:1,parameter:'DISTORT_HITREBLE',label:'High Treble',value:1.5,unit:'dB'}];
  design.voices[0].drive={model:'Rat Distortion',gain:2.3,tone:4.1,level:1.1,mix:67};
  design.scenes[0].effects.push('drive');
  proposal.drive_models=[{voice:0,model:'Rat Distortion',gain_label:'Distortion',tone_label:'Filter'}];
  await page.route('**/*',async route=>{
   const req=route.request(),u=new URL(req.url()),name=u.pathname.split('/').pop();
   if(u.pathname.startsWith('/language/'))return route.fulfill({contentType:name.endsWith('.json')?'application/json':'text/javascript',body:fs.readFileSync(path.join(__dirname,'../ui/languages',name))});
   if(u.pathname==='/axefx3'||u.pathname==='/axefx3.js')return route.fulfill({contentType:name.endsWith('.js')?'text/javascript':'text/html',body:fs.readFileSync(path.join(__dirname,'../ui',name==='axefx3'?'axefx3.html':name))});
   if(u.pathname==='/axefx3.css')return route.fulfill({contentType:'text/css',body:fs.readFileSync(path.join(__dirname,'../ui/index.html'),'utf8').split('<style>')[1].split('</style>')[0]});
   if(u.pathname==='/api/device')return route.fulfill({json:{detected:[{kind:'axefx3'}],active:'axefx3'}});
   if(u.pathname==='/api/axefx3/state')return route.fulfill({json:{connected,preset,name:'<EMPTY>',scene:1,firmware:dynacabEnabled?'33.02.20261113':'33.01.20261031',profile:{variant:'mk2',preset_count:1024},official33_supported:profileMode==='official',official_store_supported:profileMode==='official',beta5_core_supported:profileMode==='beta5',scene_contract_supported:profileMode==='official',ai_clarification_supported:true,request_scene_limit:8,route:[],cab_count:0,dynacab_supported:dynacabEnabled,dynacab_catalog:dynacabEnabled?{cabinets:['4x12 1960TV','1x12 Blankenship'],microphones:['Condenser','Ribbon','Dynamic 1','Dynamic 2']}:null,route_problem:blocked?'Existing graph is read-only':null,existing_reference:blocked?reference:null}});
   if(u.pathname==='/api/axefx3/store/prepare'){
    storePreviews++;return route.fulfill({json:{token:'store-token-'+storePreviews,preset:req.postDataJSON().expected_preset,name:'Current buffer',replaces:'Previous stored tone',permanent:true,readonly:true}});
   }
   if(u.pathname==='/api/axefx3/store'){stores.push(req.postDataJSON());return route.fulfill({json:{stored:true,preset,name:'Current buffer',reloaded:false}});}
   if(u.pathname==='/api/axefx3/plan'){plans.push(req.postDataJSON());return route.fulfill({json:proposal});}
   if(u.pathname==='/api/axefx3/plan/controllers'){
    const body=req.postDataJSON();revisions.push(body);
    if(refuseRevision)return route.fulfill({status:409,json:{detail:'Auto Engage uses one shared wah voicing. Choose Off.'}});
    const updated=structuredClone(design);updated.controllers=body.choices.filter(c=>c.source);
    return route.fulfill({json:{...proposal,design:updated,token:'revised-reviewed-token-'+revisions.length,controllers_updated:true,
      controller_decisions:Object.fromEntries(body.choices.map(c=>[c.target,c.source||'keep']))}});
   }
   if(u.pathname==='/api/axefx3/send'){sends.push(req.postDataJSON());return route.fulfill({json:{ok:true,stored:false,results:[{ok:true}],skipped:0,detail:'Mocked verification only'}});}
   if(u.pathname==='/api/axefx3/discard'){discards++;return route.fulfill({json:{ok:true}});}
   return route.fulfill({status:404,body:''});
  });
  await page.goto('http://tc.local/axefx3');await page.waitForFunction(()=>!busy&&state?.connected);
  assert(!(await page.locator('#requestNext').innerText()).includes('Import an available cab'));
  assert.match(await page.locator('#capabilityProfile').textContent(),/33\.01.*up to 8 scenes/);
  assert.match(await page.locator('#capabilityControllers').textContent(),/PLAN or REVIEW/);
  assert.match(await page.locator('#capabilityLimits').textContent(),/does not enable NAM/);
  assert(!(await page.locator('#capabilitiesPanel').textContent()).includes('FW32.06'));
  await page.locator('#workspaceSettings>summary').click();await page.selectOption('#tc-language-select','nl');
  await page.waitForFunction(()=>el('capabilityProfile').textContent.includes('maximaal 8 scenes'));
  assert.match(await page.locator('#cabinetSourceLabel').textContent(),/Cabinetbron/);
  assert.equal(await page.locator('#cabinetSourcePreference option[value="factory"]').textContent(),'Fabrieks-IR');
  await page.selectOption('#tc-language-select','en');await page.waitForFunction(()=>el('capabilityProfile').textContent.includes('up to 8 scenes'));
  await page.locator('#workspaceSettings>summary').click();assert.equal(plans.length+sends.length+revisions.length,0);
  // A separately confirmed Store is available without a new AI plan.
  const beforeStoreDiscards=discards;
  await page.locator('#workspaceSettings>summary').click();await page.click('#openStore');
  assert(await page.locator('#storeDialog').isVisible());
  const storeBounds=await page.locator('#storeDialog').boundingBox();
  assert(Math.abs(storeBounds.x+storeBounds.width/2-page.viewportSize().width/2)<2);
  assert(Math.abs(storeBounds.y+storeBounds.height/2-page.viewportSize().height/2)<2);
  assert.equal(await page.locator('#storeDialog').evaluate(e=>getComputedStyle(e).backgroundColor),'rgb(13, 22, 34)');
  const storeMuteRow=await page.locator('#storeMute').locator('..').boundingBox();
  const storeFlashRow=await page.locator('#storeFlash').locator('..').boundingBox();
  assert(storeFlashRow.y>=storeMuteRow.y+storeMuteRow.height+8);
  assert(!(await page.locator('#storeMute').isChecked()));assert(!(await page.locator('#storeFlash').isChecked()));
  await page.click('#storePrepare');await page.waitForFunction(()=>!busy&&storePreview);
  assert.equal(storePreviews,1);assert(await page.locator('#storeCommit').isDisabled());
  await page.check('#storeMute');assert(await page.locator('#storeCommit').isDisabled());
  await page.check('#storeFlash');assert(!(await page.locator('#storeCommit').isDisabled()));
  preset=325;await page.evaluate(async()=>{state=await api('state');controls();});
  assert(await page.evaluate(()=>storePreview===null));
  assert(!(await page.locator('#storeMute').isChecked()));assert(!(await page.locator('#storeFlash').isChecked()));
  assert(await page.locator('#storeCommit').isDisabled());assert.equal(stores.length,0);
  await page.click('#storePrepare');await page.waitForFunction(()=>!busy&&storePreview);
  await page.check('#storeMute');await page.check('#storeFlash');await page.click('#storeCommit');
  await page.waitForFunction(()=>!busy&&el('storeSummary').textContent.startsWith('Stored:'));
  assert.equal(stores.length,1);assert(stores[0].external_audio_muted&&stores[0].confirm_permanent_write);
  assert.equal(discards,beforeStoreDiscards);assert.equal(plans.length+sends.length,0);
  await page.locator('#storeDialog>button').click();assert(await page.locator('#storeDialog').isHidden());
  await page.waitForFunction(()=>el('storePanel').parentElement.id!=='storeDialog');
  await page.locator('#workspaceSettings>summary').click();preset=324;
  await page.evaluate(async()=>{state=await api('state');controls();});
  await page.locator('#requestOptions').evaluate(e=>e.open=true);await page.selectOption('#scenes','8');
  await page.selectOption('#volumeSource','External 1');await page.selectOption('#pitchSource','External 2');
  await page.fill('#prompt','Create an eight-scene preset. Each voice serves two scenes. Wah on External 2.');
  assert(await page.evaluate(()=>intakeResolution.scene_count_override&&intakeSceneCount===8));
  await page.click('#engage');await page.waitForFunction(()=>!busy&&currentStage===1);
  assert.equal(plans.length,1);assert.equal(plans[0].scenes,8);assert.equal(plans[0].resolution.scene_count_override,true);
  assert.equal(plans[0].scene_contract,true);
  assert.equal(plans[0].volume_source,'External 1');assert.equal(plans[0].pitch_source,'External 2');
  assert.equal(await page.locator('#sceneRows tr').count(),8);assert.match(await page.locator('#controllerChoice').innerText(),/External 2/);
  assert.match(await page.locator('#sceneRows').innerText(),/Output A -6 dB \(construction -18 dB\)/);
  assert.match(await page.locator('#sceneRows tr').nth(0).innerText(),/Drive: Rat Distortion \| Distortion 2.3\/10 \| Filter 4.1\/10 \| Level 1.1\/10 \| Mix 67%/);
  assert.equal(await page.locator('#sceneRows tr').nth(0).locator('details[open]').count(),0);
  assert.equal(await page.locator('#sceneRows tr').nth(0).locator('summary').textContent(),'Amp 1 / A (1)');
  assert.match(await page.locator('#sceneRows tr').nth(0).textContent(),/Input Trim \(DISTORT_TRIM\): 1.1/);
  assert.match(await page.locator('#sceneRows tr').nth(4).textContent(),/Input Trim \(DISTORT_TRIM\): 1.1/);
  assert.match(await page.locator('#sceneRows tr').nth(1).textContent(),/High Treble \(DISTORT_HITREBLE\): 1.5 dB/);
  assert(!(await page.locator('#sceneRows tr').nth(2).innerText()).includes('DISTORT_TRIM'));
  assert(await page.locator('#storePanel').isHidden());
  assert.equal(sends.length,0);await page.click('#reviewbtn');
  const ampWidget=page.locator('#sceneRows tr').nth(0).locator('details');
  await ampWidget.locator('summary').click();assert(await ampWidget.locator('div').isVisible());
  assert.match(await ampWidget.innerText(),/Input Trim \(DISTORT_TRIM\): 1.1/);
  await ampWidget.locator('summary').click();assert(!(await ampWidget.locator('div').isVisible()));assert.equal(sends.length,0);
  await page.click('#toconfirm');
  assert(await page.locator('#apply').isDisabled());await page.check('#confirmed');assert(await page.locator('#apply').isDisabled());await page.check('#muted');await page.click('#apply');
  await page.waitForFunction(()=>!busy&&currentStage===4);assert.equal(sends.length,1);assert(sends[0].external_audio_muted&&sends[0].target_confirmed);
  // Pedal decisions are visible and required only for active pedal effects.
  design.controllers=[];design.scenes[0].effects.push('wah','volume','pitch');
  await page.reload();await page.waitForFunction(()=>!busy&&state?.connected);
  await page.fill('#prompt','Eight scenes with wah, volume and octave pedal.');await page.click('#engage');
  await page.waitForFunction(()=>!busy&&currentStage===1);
  assert(await page.locator('#pedalPlan').isVisible());assert.equal(await page.locator('#pedal-0-wah').inputValue(),'');
  assert(await page.locator('#rail [data-step="3"]').isDisabled());
  await page.click('#reviewbtn');assert(await page.locator('#toconfirm').isDisabled());
  await page.selectOption('#pedal-1-wah','External 2');await page.selectOption('#pedal-1-wah-auto','Fast Pos');
  await page.selectOption('#pedal-1-volume','External 1');await page.selectOption('#pedal-1-pitch','keep');
  assert.equal(await page.locator('#pedal-0-wah').inputValue(),'External 2');assert.equal(sends.length,1);
  assert(await page.locator('#toconfirm').isDisabled());
  await page.locator('#pedalReview button').click();await page.waitForFunction(()=>!busy&&proposal.controllers_updated);
  assert.equal(plans.length,2);assert.equal(revisions.length,1);
  assert.deepEqual(revisions[0].choices,[{target:'wah',source:'External 2',auto_engage:'Fast Pos'},
   {target:'volume',source:'External 1',auto_engage:'Off'},{target:'pitch',source:null,auto_engage:'Off'}]);
  assert.deepEqual(await page.evaluate(()=>proposal.design.voices),design.voices);
  assert.equal(await page.locator('#volumeSource').inputValue(),'External 1');
  assert.equal(await page.locator('#pedal-1-pitch').inputValue(),'keep');
  for(const width of [1180,1280,1440]){
   await page.setViewportSize({width,height:900});
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   for(const select of await page.locator('#pedalReview select').all()){
    const box=await select.boundingBox();assert(box.x>=0&&box.x+box.width<=width);
   }
  }
  if(process.env.TC_PEDAL_UX_SCREENSHOT){await page.locator('#pedalReview h3').scrollIntoViewIfNeeded();await page.screenshot({path:process.env.TC_PEDAL_UX_SCREENSHOT});}
  await page.click('#toconfirm');await page.check('#confirmed');await page.check('#muted');
  await page.click('#backReview');await page.selectOption('#pedal-1-wah','External 1');
  assert(!(await page.locator('#confirmed').isChecked()));assert(!(await page.locator('#muted').isChecked()));
  await page.evaluate(()=>navigate(3));assert.equal(await page.evaluate(()=>currentStage),2);assert(await page.locator('#apply').isDisabled());
  refuseRevision=true;await page.locator('#pedalReview button').click();await page.waitForFunction(()=>!busy&&!el('workflowError').hidden);
  assert(await page.evaluate(()=>!!proposal));assert(await page.locator('#toconfirm').isDisabled());
  refuseRevision=false;await page.selectOption('#pedal-1-wah-auto','Off');await page.locator('#pedalReview button').click();
  await page.waitForFunction(()=>!busy&&proposal.token==='revised-reviewed-token-3');
  assert.equal(sends.length,1);await page.click('#toconfirm');assert(await page.locator('#apply').isDisabled());
  await page.check('#confirmed');await page.check('#muted');await page.click('#apply');
  await page.waitForFunction(()=>!busy&&currentStage===4);assert.equal(sends[1].token,'revised-reviewed-token-3');
  // A preset without an active pedal effect offers an explanation, not phantom bindings.
  design.controllers=[];for(const scene of design.scenes)scene.effects=['delay','reverb'];
  await page.reload();await page.waitForFunction(()=>!busy&&state?.connected);
  await page.fill('#prompt','Dark blues with eight scenes, no pedals.');await page.click('#engage');await page.waitForFunction(()=>!busy&&currentStage===1);
  assert.match(await page.locator('#pedalPlan').innerText(),/No Wah, Volume or Pitch effect is active/);
  assert.equal(await page.locator('#pedalPlan select').count(),0);await page.click('#reviewbtn');assert(!(await page.locator('#toconfirm').isDisabled()));
  blocked=true;await page.reload();await page.waitForFunction(()=>!busy&&state?.route_problem);assert(await page.locator('#engage').isDisabled());
  assert.match(await page.locator('#capabilityLimits').textContent(),/Existing graph is read-only/);
  assert(await page.locator('#existingReference').isVisible());
  await page.locator('#existingReference summary').click();
  assert.match(await page.locator('#existingReference').textContent(),/REVERB 2 \| A \| ACTIVE/);
  assert.match(await page.locator('#existingReference').textContent(),/3 active modifiers/);
  assert.equal(await page.locator('#existingReference button').count(),0);
  blocked=false;dynacabEnabled=true;
  const dyna={source:'dynacab',name:'4x12 1960TV',channel:'A',microphone:'Dynamic 1',mic_position:3,distance_cm:4.8};
  proposal.dynacab=dyna;proposal.cab_choices=design.voices.map(()=>({...dyna}));
  proposal.rig_evidence={artist:'Test artist',work:'Test record',claims:[{certainty:'reported',text:'Reported equipment, not device commands.'}],
    sources:[{title:'Reviewed interview',url:'https://example.com/recording'}],
    adaptation:{amp_basis:'A supported amp approximation.',cabinet_adaptation:'A supported shared Dyna cabinet.',
      microphone_adaptation:'A generic Dynamic mic, not an exact historical model.',effects_adaptation:'Requested live effects.',uncertainties:['No recorded listening proof.']}};
  proposal.scene_comparison={notice:'Settings comparison, not listening proof.',rows:[{scene:1,name:'Dyna scene',same_as:[],cab_names:[dyna.name]}]};
  proposal.actions=[{kind:'dynacab',eid:62,pid:31,value:1},{kind:'dynacab',eid:62,pid:85,value:31},
    {kind:'dynacab',eid:62,pid:89,value:2},{kind:'dynacab',eid:62,pid:93,value:3},{kind:'dynacab',eid:62,pid:97,value:4.8}];
  await page.reload();await page.waitForFunction(()=>!busy&&state?.dynacab_supported);
  await page.locator('#requestOptions').evaluate(e=>e.open=true);
  await page.selectOption('#cabinetSourcePreference','dynacab');
  assert.equal(await page.locator('#cabinetSourcePreference').inputValue(),'dynacab');
  await page.fill('#prompt','An original eight-scene guitar preset with one shared Dyna-Cab A setup.');
  await page.click('#engage');await page.waitForFunction(()=>!busy&&currentStage===1);
  assert.equal(plans.at(-1).cabinet_source,'dynacab');
  assert.match(await page.locator('#sceneRows').innerText(),/4x12 1960TV.*Dyna-Cab A.*Dynamic 1.*3\/10.*4.8 cm/);
  assert.match(await page.locator('#actions').textContent(),/Microphone position: 3\/10/);
  assert.match(await page.locator('#actions').textContent(),/Microphone distance: 4.8 cm/);
  assert.match(await page.locator('#pane-plan').textContent(),/Dyna-Cab: 4x12 1960TV/);
  assert(!(await page.locator('#pane-plan').textContent()).includes('Active IR: 4x12 1960TV'));
  assert(await page.locator('#rigEvidence0').isVisible());assert(!(await page.locator('#rigEvidence0').evaluate(e=>e.open)));
  await page.locator('#rigEvidence0>summary').click();
  assert.match(await page.locator('#rigEvidence0').innerText(),/Reviewed source library, not live web research/);
  assert.equal(await page.locator('#rigEvidence0 a').getAttribute('href'),'https://example.com/recording');
  assert.match(await page.locator('#rigEvidence0').innerText(),/generic Dynamic mic/);
  assert(!(await page.locator('#actions').textContent()).includes('"pid":85'));
  assert.match(await page.locator('#capabilityLimits').textContent(),/One Dyna-Cab A/);
  assert(!(await page.locator('#capabilityLimits').textContent()).includes('does not enable NAM, Dyna-Cabs'));
  const beforeSourceChange=plans.length;
  await page.evaluate(()=>navigate(0));await page.locator('#requestPanel').evaluate(e=>e.open=true);
  await page.locator('#requestOptions').evaluate(e=>e.open=true);
  await page.selectOption('#cabinetSourcePreference','factory');
  assert(await page.evaluate(()=>proposal===null));assert.equal(plans.length,beforeSourceChange);
  dynacabEnabled=false;await page.reload();await page.waitForFunction(()=>!busy&&state?.connected);
  assert(await page.locator('#cabinetSourcePreference option[value="dynacab"]').evaluate(e=>e.hidden));
  assert.equal(await page.locator('#cabinetSourcePreference').inputValue(),'auto');
  profileMode='beta5';await page.reload();await page.waitForFunction(()=>!busy&&state?.beta5_core_supported);
  assert(await page.locator('#existingReference').isHidden());
  assert.match(await page.locator('#capabilityProfile').textContent(),/one AMP\/CAB scene/);assert(await page.locator('#capabilityControllers').isHidden());
  profileMode='unknown';await page.reload();await page.waitForFunction(()=>!busy&&state?.connected);
  assert.match(await page.locator('#capabilityProfile').textContent(),/depend on the verified build route/);
  connected=false;await page.reload();await page.waitForFunction(()=>!busy&&state&&!state.connected);
  assert.match(await page.locator('#capabilityProfile').textContent(),/Connect the Fractal/);assert(await page.locator('#capabilityLimits').isHidden());
  assert.deepEqual(errors,[]);console.log('PASS official33 pedal choices, fresh review, separate Store consent/target invalidation without AI or silent discard, and SEND gates; all APIs mocked');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
