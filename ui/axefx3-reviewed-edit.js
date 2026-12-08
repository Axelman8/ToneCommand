/* One experimental manual edit in the existing stages. SEND is click-only. */
'use strict';
window.AFX3ReviewedEdit = (() => {
  const node=id=>document.getElementById(id);
  const tcText=(key,values={})=>window.TCLanguage?.t(key,values)??key.replace(/\{\{(\w+)\}\}/g,(_,k)=>String(values[k]??''));
  let metadata=null, busy=false, polling=false, dirty=false, generation=0, latestContext='';
  let invalidating=Promise.resolve();
  let controlSchema='';
  const ampControls=[{param:'DISTORT_DRIVE',label:'Gain',minimum:.1,maximum:8,step:.1},
    {param:'DISTORT_MID',label:'Mid',minimum:.1,maximum:8,step:.1}];
  const blockLabel=()=>currentPlan?.change?.block==='Graphic EQ 1'||metadata?.block==='geq'
    ?'Graphic EQ 1/channel A':currentPlan?.change?.block==='Compressor 1'||metadata?.block==='compressor'
    ?'Compressor 1/channel A':currentPlan?.change?.block==='Reverb 1'||metadata?.block==='reverb'
    ?'Reverb 1/channel A':currentPlan?.change?.block==='Delay 1'||metadata?.block==='delay'
    ?'Delay 1/channel A':currentPlan?.change?.block==='Chorus 1'||metadata?.block==='chorus'
      ?'Chorus 1/channel A':currentPlan?.change?.block==='Drive 1'||metadata?.block==='drive'
      ?'Drive 1/channel A':currentPlan?.change?.block==='Phaser 1'||metadata?.block==='phaser'
      ?'Phaser 1/channel A':'Amp 1/channel A';
  function valueBounds(){
    const item=(metadata?.controls??ampControls).find(c=>c.param===node('afx3control').value);
    if(!item)return;
    for(const [key,value] of [['min',item.minimum],['max',item.maximum],['step',item.step]])node('afx3value')[key]=String(value);
    node('afx3valuelabel').textContent=['phaser','drive','chorus','delay','reverb','compressor','geq'].includes(metadata?.block)
      ?tcText("Value ({{minimum}}-{{maximum}})",{minimum:item.minimum,maximum:item.maximum})
      :tcText("Value (0.1-8.0; at most one unit from the current value)");
  }
  function installControls(){
    const geqLabels={GEQ_GAIN1:tcText("31 Hz gain (dB)"),GEQ_GAIN2:tcText("63 Hz gain (dB)"),
      GEQ_GAIN3:tcText("125 Hz gain (dB)"),GEQ_GAIN4:tcText("250 Hz gain (dB)"),
      GEQ_GAIN5:tcText("500 Hz gain (dB)"),GEQ_GAIN6:tcText("1 kHz gain (dB)"),
      GEQ_GAIN7:tcText("2 kHz gain (dB)"),GEQ_GAIN8:tcText("4 kHz gain (dB)"),
      GEQ_GAIN9:tcText("8 kHz gain (dB)"),GEQ_GAIN10:tcText("16 kHz gain (dB)")};
    const items=metadata?.controls??ampControls,key=JSON.stringify(items);
    if(key!==controlSchema){
      const current=node('afx3control').value;
      node('afx3control').replaceChildren(...items.map(item=>{
        const option=document.createElement('option');option.value=item.param;
        option.textContent=geqLabels[item.param]??(item.param==='PHASER_DEPTH'?tcText("Depth")
          :item.param==='CHORUS_DEPTH'?tcText("Depth (%)")
          :item.param==='DELAY_TIME'?tcText("Time (ms)")
          :item.param==='REVERB_TIME'?tcText("Time (s)")
          :item.param==='COMP_THRESH'?tcText("Threshold (dB)")
          :item.param==='DELAY_FEED'?tcText("Feedback (%)")
          :['PHASER_MIX','FUZZ_MIX','CHORUS_MIX','DELAY_MIX','REVERB_MIX','COMP_MIX'].includes(item.param)?tcText("Mix (%)")
          :item.param==='FUZZ_DRIVE'?tcText("Drive")
          :item.param==='FUZZ_TONE'?tcText("Tone"):tcText(item.label));return option;
      }));
      node('afx3control').value=items.some(item=>item.param===current)?current:items[0].param;
      controlSchema=key;dirty=false;
    }
    if(metadata?.block==='geq'){
      node('afx3editheading').textContent=tcText("Experimental reviewed Graphic EQ edit");
      node('afx3editdescription').textContent=tcText("One existing bypassed 10 Band Variable Q Graphic EQ 1/channel A band gain. The effect stays bypassed. Shared scenes may change. No Store or automatic Undo.");
    }else if(metadata?.block==='compressor'){
      node('afx3editheading').textContent=tcText("Experimental reviewed Compressor edit");
      node('afx3editdescription').textContent=tcText("One existing bypassed Modern VCA Compressor 1/channel A Threshold or Mix setting with automatic modes OFF. The effect stays bypassed. Shared scenes may change. No Store or automatic Undo.");
    }else if(metadata?.block==='reverb'){
      node('afx3editheading').textContent=tcText("Experimental reviewed Reverb edit");
      node('afx3editdescription').textContent=tcText("One existing bypassed Room: Small Room Reverb 1/channel A Time or Mix setting. The effect stays bypassed. Shared scenes may change. No Store or automatic Undo.");
    }else if(metadata?.block==='delay'){
      node('afx3editheading').textContent=tcText("Experimental reviewed Delay edit");
      node('afx3editdescription').textContent=tcText("One existing bypassed Digital Mono Delay 1/channel A Time, Feedback or Mix setting with verified Tempo NONE. The effect stays bypassed. Shared scenes may change. No Store or automatic Undo.");
    }else if(metadata?.block==='chorus'){
      node('afx3editheading').textContent=tcText("Experimental reviewed Chorus edit");
      node('afx3editdescription').textContent=tcText("One existing bypassed Analog Stereo Chorus 1/channel A Depth or Mix setting. The effect stays bypassed. Shared scenes may change. No Store or automatic Undo.");
    }else if(metadata?.block==='drive'){
      node('afx3editheading').textContent=tcText("Experimental reviewed Drive edit");
      node('afx3editdescription').textContent=tcText("One existing bypassed T808 Mod Drive 1/channel A Drive, Tone or Mix setting. The effect stays bypassed. Shared scenes may change. No Store or automatic Undo.");
    }else if(metadata?.block==='phaser'){
      node('afx3editheading').textContent=tcText("Experimental reviewed Phaser edit");
      node('afx3editdescription').textContent=tcText("One existing Digital Mono Phaser 1/channel A Depth or Mix setting. Other scenes sharing A may change. No Store or automatic Undo.");
    }else{
      node('afx3editheading').textContent=tcText("Experimental reviewed Amp edit");
      node('afx3editdescription').textContent=tcText("One existing Amp 1/channel A setting only. This is not full preset planning. Other scenes sharing A may change. No Store or automatic Undo.");
    }
    valueBounds();
  }
  const active=()=>!!currentPlan?.afx3_edit;
  const ticket=()=>currentPlan?.afx3_ticket;
  const status=text=>{node('afx3editstatus').textContent=text;};
  function controls(){node('afx3prepare').disabled=busy||!metadata?.available;}
  async function api(path,body){
    const r=await fetch('/api/axefx3/edit/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    const d=await r.json();
    if(!r.ok)throw new Error(typeof d.error==='string'?d.error:typeof d.detail==='string'?d.detail:tcText("Reviewed edit refused. Prepare it again."));
    return d;
  }
  async function transition(path,body,revision=generation){
    await invalidating;
    if(revision!==generation)throw new Error(tcText("The device target changed. Prepare a new reviewed edit."));
    const value=await api(path,body);
    if(revision!==generation)throw new Error(tcText("The device target changed. Prepare a new reviewed edit."));
    return value;
  }
  function payload(consent=false){
    const v=ticket();if(!v)throw new Error(tcText("Prepare a new reviewed edit first."));
    const p={};for(const k of ['token','actions','plan_digest','expected_preset','expected_scene'])p[k]=structuredClone(v[k]);
    if(consent){p.target_confirmed=node('ack').checked;p.external_audio_muted=node('afx3muted').checked;}
    return p;
  }
  function clearConsent(){
    node('ack').checked=false;node('afx3muted').checked=false;disarmSend();node('armbtn').disabled=true;
  }
  async function run(work){
    if(busy)return;busy=true;controls();
    try{await work();}
    catch(e){clearConsent();status(e.message);log(e.message,'err');}
    finally{busy=false;controls();}
  }
  function lockCards(){
    document.querySelectorAll('#plancards input,#plancards select,#plancards button').forEach(n=>n.disabled=true);
    document.querySelectorAll('#plancards .reviewimpact').forEach(n=>n.textContent=tcText("Channel A; shared scenes may change"));
  }
  function display(v){
    const plan={...v,afx3_edit:true,afx3_ticket:structuredClone(v),actions:structuredClone(v.actions)};
    showPlan(plan);setStage('plan',true);lockCards();clearConsent();
    if(typeof renderReadOnlyBlocks==='function')renderReadOnlyBlocks(lastState);
    status(tcText("Proposal ready. Nothing has been sent."));
  }
  async function prepare(){
    return run(async()=>{
      if(!metadata?.available)throw new Error(tcText("This connection cannot prepare a reviewed edit."));
      const raw=String(node('afx3value').value).trim();
      if(!raw||!Number.isFinite(Number(raw)))throw new Error(tcText("Enter a numeric value before preparing the edit."));
      const v=await transition('prepare',{actions:[{kind:'set_param',block:metadata.block??'amp',instance:1,
        param:node('afx3control').value,value:Number(raw)}],
        expected_preset:metadata.preset,expected_scene:metadata.scene,whole_rig:false});
      display(v);if(typeof closeDrawer==='function')closeDrawer();
    });
  }
  async function review(){
    return run(async()=>{
      if(ticket()?.stage==='plan')currentPlan.afx3_ticket=await transition('review',payload());
      if(ticket()?.stage!=='review')throw new Error(tcText("Prepare and review the edit again."));
      stageDone.plan=true;setStage('review');lockCards();
    });
  }
  async function restart(destination){
    return run(async()=>{
      const old=payload();invalidate();
      const v=await transition('prepare',{actions:old.actions,expected_preset:old.expected_preset,expected_scene:old.expected_scene,whole_rig:false});
      display(v);
      if(destination==='review'){
        currentPlan.afx3_ticket=await transition('review',payload());
        stageDone.plan=true;setStage('review');lockCards();
      }
    });
  }
  function renderConfirm(){
    node('cintro').textContent=tcText("One reviewed edit on the Axe-Fx III.");
    node('acklabel').textContent=tcText("I reviewed the target and the shared-channel warning.");
    node('afx3mutewrap').hidden=false;
    node('apply').textContent=tcText("SEND TO AXE-FX III");
    const rows=[[tcText("TARGET"),`Axe-Fx III / Preset ${ticket()?.expected_preset} / Scene ${ticket()?.expected_scene}`],
      [tcText("SCOPE"),tcText("One {{block}} change",{block:blockLabel()})],[tcText("DESTINATION"),tcText("Edit buffer only; not stored")],
      [tcText("RECOVERY"),tcText("No automatic Undo")]];
    node('cfacts').replaceChildren();
    for(const [label,value] of rows){
      const box=document.createElement('div');box.className='cfact';
      const l=document.createElement('div');l.className='cfl';l.textContent=label;
      const v=document.createElement('div');v.className='cfv';v.textContent=value;box.append(l,v);node('cfacts').append(box);
    }
    node('cblast').textContent=tcText("Other scenes sharing this effect channel may change. No measured loudness limit or automatic Undo.");
    renderGigLockWhy();clearConsent();
  }
  function consentChanged(){
    if(!node('ack').checked||!node('afx3muted').checked)disarmSend();
    node('armbtn').disabled=busy||gigOn===true||!ticket()||!node('ack').checked||!node('afx3muted').checked;
  }
  async function arm(){
    return run(async()=>{
      if(gigOn===true||!node('ack').checked||!node('afx3muted').checked)throw new Error(tcText("Confirm the target and external audio mute first."));
      if(ticket()?.stage!=='review')throw new Error(tcText("The review expired. Go back to Review for a fresh proposal."));
      currentPlan.afx3_ticket=await transition('confirm',payload(true));
      node('armbtn').hidden=true;node('apply').hidden=false;node('armhint').hidden=false;
      armLeft=8;node('apply').disabled=false;
      node('apply').textContent=tcText("SEND TO AXE-FX III")+' / '+armLeft;
      armTimer=setInterval(()=>{
        armLeft--;if(armLeft<=0){disarmSend();return;}
        node('apply').textContent=tcText("SEND TO AXE-FX III")+' / '+armLeft;
      },1000);
    });
  }
  async function send(){
    return run(async()=>{
      const body=payload(true);
      if(!body.target_confirmed||!body.external_audio_muted||ticket()?.stage!=='confirm')throw new Error(tcText("Confirm the target and external audio mute first."));
      currentPlan.afx3_ticket=null;disarmSend();node('apply').disabled=true;
      stageDone.send=false;planSending=true;setStage('send',true);renderRail();
      workAnnounce(tcText("Sending one edit and checking its readback."),'busy');
      sendPhase(tcText("Sending one reviewed Axe-Fx III edit"));
      try{
        const out=await transition('send',body);
        if(!out.verified)throw new Error(tcText("The edit was not verified. Keep audio muted."));
        stageDone.send=true;planSent=out.sent?1:0;planTotal=1;
        planResult(esc(out.sent?tcText("Verified in the edit buffer. Nothing stored; no automatic Undo."):tcText("The value already matched. No write was needed.")),'ok');
        sendPhase(tcText("Axe-Fx III edit verified"));
        document.querySelectorAll('#plancards .plan-card').forEach(n=>n.classList.add('done'));
      }catch(e){
        planResult(esc(tcText("Transmission not confirmed. Keep audio muted. No retry or automatic Undo."))+' '+esc(e.message),'bad');
        sendPhase(tcText("Stopped. Inspect the device before continuing."));throw e;
      }finally{
        planSending=false;node('sendfoot').hidden=false;node('storeafter').hidden=true;
        node('auditionbtn').textContent=tcText("Back to live context");
        node('apply').disabled=true;clearConsent();renderRail();
        workAnnounce(stageDone.send
          ?planSent>0?tcText("EDIT VERIFIED in the edit buffer. Nothing stored.")
            :tcText("ALREADY MATCHED. No parameter write was needed; nothing stored.")
          :tcText("TRANSMISSION UNVERIFIED. Keep audio muted and inspect the device."),
          stageDone.send?'ok':'bad');
      }
    });
  }
  function invalidate(){
    if(!active())return;
    generation++;
    currentPlan.afx3_ticket=null;clearConsent();
    // Serialize invalidation before a new proposal. A slow old discard must
    // never delete a newer review or let an in-flight response restore it.
    invalidating=invalidating.catch(()=>{}).then(()=>api('discard',{}));
    void invalidating.catch(e=>status(e.message));
  }
  async function poll(s){
    const nextContext=JSON.stringify([s.device?.active,s.preset?.number,s.scene?.number]);
    if(nextContext!==latestContext){metadata=null;node('afx3editbox').hidden=true;controls();}
    latestContext=nextContext;
    if(active()&&ticket()&&(s.device?.active!=='axefx3'||s.preset?.number!==ticket().expected_preset||s.scene?.number!==ticket().expected_scene)){
      invalidate();status(tcText("The device target changed. Prepare a new reviewed edit."));
    }
    if(polling)return;polling=true;
    const context=latestContext;
    try{
      const previous=metadata;
      const value=s.device?.active==='axefx3'?await api('state'):null;
      if(context!==latestContext)return;  // A late response belongs to the old selection.
      metadata=value;
      if(metadata?.configured)installControls();
      if(metadata?.available&&(!dirty||previous?.preset!==metadata.preset||previous?.scene!==metadata.scene)){
        node('afx3value').value=metadata.values[node('afx3control').value];dirty=false;
      }
      node('afx3editbox').hidden=!metadata?.configured;
      if(metadata?.configured&&!metadata.available)status(metadata.reason||tcText("Reviewed editing is unavailable on this connection."));
      controls();
    }catch(e){metadata=null;controls();status(e.message);}
    finally{polling=false;}
  }
  node('afx3prepare').onclick=prepare;
  node('afx3control').onchange=()=>{
    valueBounds();
    if(metadata?.values)node('afx3value').value=metadata.values[node('afx3control').value];
    dirty=false;invalidate();
  };
  node('afx3value').oninput=()=>{dirty=true;invalidate();};
  node('afx3muted').onchange=consentChanged;
  const railText=confirm=>confirm
    ?tcText("Confirm the exact target and external audio mute. Other scenes may share this effect channel. No automatic Undo or measured loudness limit.")
    :tcText("Review this one edit before continuing. Nothing has been sent; other scenes may share this effect channel.");
  function renderRail(){
    const show=!!currentPlan&&stage!=='request';
    for(const id of ['blastcard','preflightcard','reversecard'])node(id).hidden=!show;
    node('targetbody').textContent=`Axe-Fx III / Preset ${currentPlan?.device?.preset?.number} / Scene ${currentPlan?.device?.scene?.number}`;
    const finished=stage==='send'&&stageDone.send===true;
    node('blastbody').textContent=finished
      ?planSent>0?tcText("This effect channel was edited. Other scenes sharing it use the changed setting.")
        :tcText("The setting already matched; no parameter write was needed.")
      :tcText("Other scenes sharing this effect channel may change.");
    node('preflightbody').textContent=stage!=='send'?railText(stage==='confirm')
      :finished?planSent>0
        ?tcText("The edit was verified in the edit buffer. Nothing was permanently stored.")
        :tcText("The value already matched. No parameter write was needed; nothing was stored.")
      :planSending?tcText("Sending this one edit and checking its readback. Keep external audio muted.")
        :tcText("Transmission was not verified. Keep external audio muted and inspect the device before continuing.");
    node('reversebody').textContent=tcText("Edit buffer only; nothing is permanently stored. No automatic Undo.");
  }
  const readonlyNote=()=>metadata?.block==='geq'
    ?tcText("General controls remain read-only. This opt-in proposal edits only bypassed 10 Band Variable Q Graphic EQ 1/channel A band gains through REVIEW, CONFIRM and SEND. No Store or automatic Undo.")
    :metadata?.block==='compressor'
    ?tcText("General controls remain read-only. This opt-in proposal edits only bypassed Modern VCA Compressor 1/channel A Threshold or Mix through REVIEW, CONFIRM and SEND. No Store or automatic Undo.")
    :metadata?.block==='reverb'
    ?tcText("General controls remain read-only. This opt-in proposal edits only bypassed Room: Small Room Reverb 1/channel A Time or Mix through REVIEW, CONFIRM and SEND. No Store or automatic Undo.")
    :metadata?.block==='delay'
      ?tcText("General controls remain read-only. This opt-in proposal edits only bypassed Digital Mono Delay 1/channel A Time, Feedback or Mix through REVIEW, CONFIRM and SEND. No Store or automatic Undo.")
    :metadata?.block==='chorus'
      ?tcText("General controls remain read-only. This opt-in proposal edits only bypassed Analog Stereo Chorus 1/channel A Depth or Mix through REVIEW, CONFIRM and SEND. No Store or automatic Undo.")
    :metadata?.block==='drive'
      ?tcText("General controls remain read-only. This opt-in proposal edits only bypassed T808 Mod Drive 1/channel A Drive, Tone or Mix through REVIEW, CONFIRM and SEND. No Store or automatic Undo.")
    :metadata?.block==='phaser'
      ?tcText("General controls remain read-only. This opt-in proposal edits only Phaser 1/channel A Depth or Mix through REVIEW, CONFIRM and SEND. No Store or automatic Undo.")
      :tcText("General controls remain read-only. This opt-in proposal edits only Amp 1/channel A Gain or Mid through REVIEW, CONFIRM and SEND. No Store or automatic Undo.");
  const completionNote=()=>tcText(". This edit stays unsaved. There is no automatic Undo.");
  return {active,prepare,review,restart,renderConfirm,consentChanged,arm,send,invalidate,poll,lockCards,renderRail,readonlyNote,completionNote};
})();
