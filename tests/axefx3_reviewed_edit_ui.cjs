/* Shipped controller, independent fake DOM/HTTP/clock, no browser or MIDI. */
'use strict';
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(process.argv[2],'utf8'),scenario=process.argv[3];
const nodes={},calls=[],timers=[];
function element(){return {hidden:false,disabled:false,checked:false,value:'',textContent:'',children:[],
  classList:{add(){}},append(...items){this.children.push(...items);},replaceChildren(...items){this.children=items;}};}
const node=id=>nodes[id]??(nodes[id]=element());
node('afx3control').value='DISTORT_DRIVE';node('afx3value').value='3.3';node('afx3editbox').hidden=true;
let hold=null,sequence=0,sendError=false;
const context={console,structuredClone,JSON,Promise,Error,Number,String,document:{getElementById:node,
  querySelectorAll:()=>[],createElement:()=>element()},currentPlan:null,stage:'request',stageDone:{},
  gigOn:false,armTimer:null,armLeft:0,planSending:false,planSent:0,planTotal:0,
  esc:String,log(){},renderGigLockWhy(){},planResult(){},sendPhase(){},closeDrawer(){},
  workAnnounce(text,cls){context.workAnnouncement={text,cls};},
  setStage(name){context.stage=name;},showPlan(plan){context.currentPlan=plan;},
  disarmSend(){node('apply').hidden=true;node('armbtn').hidden=false;},
  setInterval(fn){timers.push(fn);return timers.length;},clearInterval(){},
  async fetch(url,options={}){
    const path=url.split('/').pop(),body=options.body?JSON.parse(options.body):null;
    calls.push({path,body});
    if(hold?.path===path){const current=hold;hold=null;await current.promise;}
    if(path==='state')return {ok:true,json:async()=>scenario==='geq'
      ?{configured:true,available:true,preset:321,scene:1,block:'geq',label:'Graphic EQ 1/channel A',
        values:Object.fromEntries(Array.from({length:10},(_,i)=>['GEQ_GAIN'+(i+1),0])),
        controls:Array.from({length:10},(_,i)=>({param:'GEQ_GAIN'+(i+1),label:'Gain (dB)',minimum:-12,maximum:12,step:.1}))}
      :scenario==='compressor'
      ?{configured:true,available:true,preset:321,scene:1,block:'compressor',label:'Compressor 1/channel A',
        values:{COMP_THRESH:-36,COMP_MIX:100},controls:[
          {param:'COMP_THRESH',label:'Threshold (dB)',minimum:-60,maximum:0,step:.1},
          {param:'COMP_MIX',label:'Mix (%)',minimum:0,maximum:100,step:.1}]}
      :scenario==='reverb'
      ?{configured:true,available:true,preset:321,scene:1,block:'reverb',label:'Reverb 1/channel A',
        values:{REVERB_TIME:1.8,REVERB_MIX:15},controls:[
          {param:'REVERB_TIME',label:'Time (s)',minimum:.1,maximum:10,step:.1},
          {param:'REVERB_MIX',label:'Mix (%)',minimum:0,maximum:50,step:.1}]}
      :scenario==='delay'
      ?{configured:true,available:true,preset:321,scene:1,block:'delay',label:'Delay 1/channel A',
        values:{DELAY_TIME:320,DELAY_FEED:0,DELAY_MIX:15},controls:[
          {param:'DELAY_TIME',label:'Time (ms)',minimum:1,maximum:2000,step:1},
          {param:'DELAY_FEED',label:'Feedback (%)',minimum:0,maximum:35,step:.1},
          {param:'DELAY_MIX',label:'Mix (%)',minimum:0,maximum:50,step:.1}]}
      :scenario==='chorus'
      ?{configured:true,available:true,preset:321,scene:1,block:'chorus',label:'Chorus 1/channel A',
        values:{CHORUS_DEPTH:35,CHORUS_MIX:20},controls:[
          {param:'CHORUS_DEPTH',label:'Depth (%)',minimum:0,maximum:100,step:.1},
          {param:'CHORUS_MIX',label:'Mix (%)',minimum:0,maximum:50,step:.1}]}
      :scenario==='drive'
      ?{configured:true,available:true,preset:321,scene:1,block:'drive',label:'Drive 1/channel A',
        values:{FUZZ_DRIVE:0,FUZZ_TONE:5,FUZZ_MIX:100},controls:[
          {param:'FUZZ_DRIVE',label:'Drive',minimum:0,maximum:10,step:.1},
          {param:'FUZZ_TONE',label:'Tone',minimum:0,maximum:10,step:.1},
          {param:'FUZZ_MIX',label:'Mix (%)',minimum:0,maximum:100,step:.1}]}
      :scenario==='phaser'
      ?{configured:true,available:true,preset:321,scene:1,block:'phaser',label:'Phaser 1/channel A',
        values:{PHASER_DEPTH:5,PHASER_MIX:50},controls:[
          {param:'PHASER_DEPTH',label:'Depth',minimum:.1,maximum:9.9,step:.1},
          {param:'PHASER_MIX',label:'Mix (%)',minimum:1,maximum:99,step:.1}]}
      :{configured:true,available:true,preset:321,scene:1,values:{DISTORT_DRIVE:3,DISTORT_MID:5}}};
    if(path==='discard')return {ok:true,json:async()=>({stage:'request'})};
    if(path==='send')return {ok:!sendError,json:async()=>sendError
      ?{error:'Uncertain: keep external audio muted; no retry'}:{verified:true,sent:scenario!=='noop',stored:false}};
    const value={...body,stage:{prepare:'plan',review:'review',confirm:'confirm'}[path]};
    if(path==='prepare')Object.assign(value,{token:'token'+(++sequence),plan_digest:'digest',
      device:{preset:{number:321},scene:{number:1}}});
    return {ok:true,json:async()=>value};
  }};
context.window=context;vm.createContext(context);vm.runInContext(source,context);
const ui=context.AFX3ReviewedEdit;
const III={device:{active:'axefx3'},preset:{number:321},scene:{number:1}};
const count=path=>calls.filter(c=>c.path===path).length;
const wait=()=>new Promise(resolve=>setImmediate(resolve));
function suspend(path){let release;const promise=new Promise(resolve=>{release=resolve;});hold={path,promise};return release;}
async function prepared(){await ui.poll(III);node('afx3value').value='3.3';await ui.prepare();}
async function reviewed(){await prepared();await ui.review();ui.renderConfirm();}
async function armed(){await reviewed();node('ack').checked=true;node('afx3muted').checked=true;await ui.arm();}

(async()=>{
  if(scenario==='lifecycle'){
    await armed();assert.equal(count('send'),0);assert.equal(node('apply').hidden,false);
    await ui.send();assert.equal(count('send'),1);assert.equal(context.currentPlan.afx3_ticket,null);
    assert.equal(node('storeafter').hidden,true);await ui.send();assert.equal(count('send'),1);
    assert.match(node('preflightbody').textContent,/was verified/);
    assert.doesNotMatch(node('preflightbody').textContent,/Nothing has been sent/);
    assert.match(context.workAnnouncement.text,/EDIT VERIFIED/);assert.equal(context.workAnnouncement.cls,'ok');
  }else if(scenario==='noop'){
    await armed();await ui.send();
    assert.equal(context.planSent,0);assert.equal(context.stageDone.send,true);
    assert.match(node('preflightbody').textContent,/No parameter write was needed/);
    assert.match(node('blastbody').textContent,/already matched/);
    assert.doesNotMatch(node('preflightbody').textContent,/Nothing has been sent/);
    assert.match(context.workAnnouncement.text,/ALREADY MATCHED/);assert.equal(context.workAnnouncement.cls,'ok');
  }else if(scenario==='sending'){
    await armed();context.stageDone.send=true;
    const release=suspend('send'),pending=ui.send();await wait();
    assert.equal(context.stageDone.send,false);
    assert.match(node('preflightbody').textContent,/checking its readback/);
    assert.match(context.workAnnouncement.text,/checking its readback/);assert.equal(context.workAnnouncement.cls,'busy');
    assert.doesNotMatch(node('preflightbody').textContent,/was verified/);
    release();await pending;
    assert.match(node('preflightbody').textContent,/was verified/);
  }else if(scenario==='consent'){
    await reviewed();node('ack').checked=true;await ui.arm();assert.equal(count('confirm'),0);
    node('ack').checked=true;node('afx3muted').checked=true;await ui.arm();assert.equal(count('confirm'),1);
    node('afx3muted').checked=false;ui.consentChanged();assert.equal(node('apply').hidden,true);
    assert.equal(node('armbtn').disabled,true);await ui.send();assert.equal(count('send'),0);
  }else if(scenario==='timeout'){
    await armed();for(let i=0;i<8;i++)timers.at(-1)();assert.equal(node('apply').hidden,true);
    await ui.arm();assert.equal(count('confirm'),1);assert.equal(count('send'),0);
    await ui.restart('review');assert.equal(context.currentPlan.afx3_ticket.stage,'review');
    assert.equal(node('ack').checked,false);assert.equal(node('afx3muted').checked,false);
  }else if(scenario==='queued-discard'){
    await armed();const old=context.currentPlan.afx3_ticket.token;
    const release=suspend('discard');ui.invalidate();await wait();
    const pending=ui.prepare();await wait();assert.equal(count('prepare'),1);
    release();await pending;assert.equal(count('prepare'),2);
    assert.notEqual(context.currentPlan.afx3_ticket.token,old);assert.equal(count('send'),0);
  }else if(scenario==='late-proposal'){
    await prepared();const release=suspend('prepare'),pending=ui.prepare();await wait();
    ui.invalidate();release();await pending;await wait();assert.equal(context.currentPlan.afx3_ticket,null);
    assert.equal(count('send'),0);
  }else if(scenario==='late-state'){
    const release=suspend('state'),pending=ui.poll(III);await wait();
    await ui.poll({device:{active:'fm9'}});release();await pending;
    assert.equal(node('afx3editbox').hidden,true);assert.equal(node('afx3prepare').disabled,true);
    await ui.prepare();assert.equal(count('prepare'),0);
  }else if(scenario==='target'){
    await armed();await ui.poll({...III,preset:{number:322}});
    assert.equal(context.currentPlan.afx3_ticket,null);assert.equal(node('apply').hidden,true);
    await ui.send();assert.equal(count('send'),0);
  }else if(scenario==='uncertain'){
    await armed();sendError=true;await ui.send();await ui.send();
    assert.equal(count('send'),1);assert.equal(context.currentPlan.afx3_ticket,null);
    assert.equal(node('apply').hidden,true);assert.equal(node('storeafter').hidden,true);
    assert.match(node('preflightbody').textContent,/Transmission was not verified/);
    assert.doesNotMatch(node('preflightbody').textContent,/Nothing has been sent/);
    assert.match(context.workAnnouncement.text,/TRANSMISSION UNVERIFIED/);assert.equal(context.workAnnouncement.cls,'bad');
  }else if(scenario==='dirty-input'){
    await ui.poll(III);node('afx3value').value='3.7';node('afx3value').oninput();
    await ui.poll(III);assert.equal(node('afx3value').value,'3.7');
    node('afx3control').value='DISTORT_MID';node('afx3control').onchange();
    assert.equal(node('afx3value').value,5);
  }else if(scenario==='phaser'){
    await ui.poll(III);
    assert.equal(node('afx3control').value,'PHASER_DEPTH');
    assert.deepEqual(node('afx3control').children.map(c=>c.value),['PHASER_DEPTH','PHASER_MIX']);
    assert.equal(node('afx3value').max,'9.9');
    node('afx3control').value='PHASER_MIX';node('afx3control').onchange();
    assert.equal(node('afx3value').value,50);assert.equal(node('afx3value').max,'99');
    node('afx3value').value='35';node('afx3value').oninput();await ui.prepare();
    const action=calls.find(c=>c.path==='prepare').body.actions[0];
    assert.equal(action.block,'phaser');assert.equal(action.param,'PHASER_MIX');
    assert.equal(action.value,35);assert.equal(count('send'),0);
    await ui.review();ui.renderConfirm();
    assert.match(node('afx3editheading').textContent,/Phaser/);
    assert.match(node('cfacts').children[1].children[1].textContent,/Phaser/);
    assert.doesNotMatch(node('cblast').textContent,/Amp/);
    assert.match(ui.readonlyNote(),/Phaser/);
    node('ack').checked=true;node('afx3muted').checked=true;await ui.arm();
    await ui.send();assert.equal(count('send'),1);
  }else if(scenario==='geq'){
    await ui.poll(III);
    assert.equal(node('afx3control').value,'GEQ_GAIN1');
    assert.equal(node('afx3control').children.length,10);
    assert.equal(node('afx3control').children[0].textContent,'31 Hz gain (dB)');
    assert.equal(node('afx3control').children[9].textContent,'16 kHz gain (dB)');
    assert.equal(node('afx3value').value,0);assert.equal(node('afx3value').min,'-12');
    assert.equal(node('afx3value').max,'12');assert.equal(node('afx3value').step,'0.1');
    node('afx3value').value='';node('afx3value').oninput();await ui.prepare();
    assert.equal(count('prepare'),0,'Blank is not a request for zero');
    node('afx3value').value='-3.2';await ui.prepare();
    const action=calls.find(c=>c.path==='prepare').body.actions[0];
    assert.equal(action.block,'geq');assert.equal(action.param,'GEQ_GAIN1');assert.equal(action.value,-3.2);
    await ui.review();ui.renderConfirm();
    assert.match(node('afx3editheading').textContent,/Graphic EQ/);
    assert.match(node('afx3editdescription').textContent,/stays bypassed/);
    assert.match(node('cfacts').children[1].children[1].textContent,/Graphic EQ/);
    assert.match(ui.readonlyNote(),/bypassed 10 Band Variable Q/);
    node('ack').checked=true;node('afx3muted').checked=true;
    await ui.arm();await ui.send();assert.equal(count('send'),1);
    assert.match(node('preflightbody').textContent,/was verified/);
    node('afx3control').value='GEQ_GAIN10';node('afx3control').onchange();
    assert.equal(node('afx3value').value,0);node('afx3value').value='0';await ui.prepare();
    const zero=calls.filter(c=>c.path==='prepare').at(-1).body.actions[0];
    assert.equal(zero.param,'GEQ_GAIN10');assert.equal(zero.value,0);
  }else if(scenario==='compressor'){
    await ui.poll(III);
    assert.equal(node('afx3control').value,'COMP_THRESH');
    assert.deepEqual(node('afx3control').children.map(c=>c.value),['COMP_THRESH','COMP_MIX']);
    assert.equal(node('afx3control').children[0].textContent,'Threshold (dB)');
    assert.equal(node('afx3value').value,-36);assert.equal(node('afx3value').min,'-60');
    assert.equal(node('afx3value').max,'0');assert.equal(node('afx3value').step,'0.1');
    node('afx3value').value='';node('afx3value').oninput();await ui.prepare();
    assert.equal(count('prepare'),0,'Blank is not a request for zero');
    node('afx3value').value='-32';await ui.prepare();
    const action=calls.find(c=>c.path==='prepare').body.actions[0];
    assert.equal(action.block,'compressor');assert.equal(action.param,'COMP_THRESH');assert.equal(action.value,-32);
    await ui.review();ui.renderConfirm();
    assert.match(node('afx3editheading').textContent,/Compressor/);
    assert.match(node('afx3editdescription').textContent,/automatic modes OFF/);
    assert.match(node('cfacts').children[1].children[1].textContent,/Compressor/);
    assert.match(ui.readonlyNote(),/bypassed Modern VCA/);
    node('ack').checked=true;node('afx3muted').checked=true;
    await ui.arm();await ui.send();assert.equal(count('send'),1);
    assert.match(node('preflightbody').textContent,/was verified/);
    node('afx3control').value='COMP_MIX';node('afx3control').onchange();
    assert.equal(node('afx3value').value,100);assert.equal(node('afx3value').max,'100');
    node('afx3value').value='0';await ui.prepare();
    const zero=calls.filter(c=>c.path==='prepare').at(-1).body.actions[0];
    assert.equal(zero.param,'COMP_MIX');assert.equal(zero.value,0);
  }else if(scenario==='reverb'){
    await ui.poll(III);
    assert.equal(node('afx3control').value,'REVERB_TIME');
    assert.deepEqual(node('afx3control').children.map(c=>c.value),['REVERB_TIME','REVERB_MIX']);
    assert.equal(node('afx3control').children[0].textContent,'Time (s)');
    assert.equal(node('afx3value').value,1.8);assert.equal(node('afx3value').min,'0.1');
    assert.equal(node('afx3value').max,'10');assert.equal(node('afx3value').step,'0.1');
    node('afx3value').value='';node('afx3value').oninput();await ui.prepare();
    assert.equal(count('prepare'),0,'Blank is not a request for zero');
    node('afx3value').value='2.4';await ui.prepare();
    const action=calls.find(c=>c.path==='prepare').body.actions[0];
    assert.equal(action.block,'reverb');assert.equal(action.param,'REVERB_TIME');assert.equal(action.value,2.4);
    await ui.review();ui.renderConfirm();
    assert.match(node('afx3editheading').textContent,/Reverb/);
    assert.match(node('afx3editdescription').textContent,/stays bypassed/);
    assert.match(node('cfacts').children[1].children[1].textContent,/Reverb/);
    assert.match(ui.readonlyNote(),/bypassed Room: Small Room/);
    node('ack').checked=true;node('afx3muted').checked=true;
    await ui.arm();await ui.send();assert.equal(count('send'),1);
    assert.match(node('preflightbody').textContent,/was verified/);
    node('afx3control').value='REVERB_MIX';node('afx3control').onchange();
    assert.equal(node('afx3value').value,15);assert.equal(node('afx3value').max,'50');
    node('afx3value').value='0';await ui.prepare();
    const zero=calls.filter(c=>c.path==='prepare').at(-1).body.actions[0];
    assert.equal(zero.param,'REVERB_MIX');assert.equal(zero.value,0);
  }else if(scenario==='delay'){
    await ui.poll(III);
    assert.equal(node('afx3control').value,'DELAY_TIME');
    assert.deepEqual(node('afx3control').children.map(c=>c.value),['DELAY_TIME','DELAY_FEED','DELAY_MIX']);
    assert.equal(node('afx3value').value,320);assert.equal(node('afx3value').min,'1');
    assert.equal(node('afx3value').max,'2000');assert.equal(node('afx3value').step,'1');
    node('afx3value').value='';node('afx3value').oninput();await ui.prepare();
    assert.equal(count('prepare'),0,'Blank is not a request for zero');
    node('afx3value').value='450';await ui.prepare();
    const action=calls.find(c=>c.path==='prepare').body.actions[0];
    assert.equal(action.block,'delay');assert.equal(action.param,'DELAY_TIME');assert.equal(action.value,450);
    await ui.review();ui.renderConfirm();
    assert.match(node('afx3editheading').textContent,/Delay/);
    assert.match(node('afx3editdescription').textContent,/stays bypassed/);
    assert.match(node('cfacts').children[1].children[1].textContent,/Delay/);
    assert.match(ui.readonlyNote(),/bypassed Digital Mono/);
    node('ack').checked=true;node('afx3muted').checked=true;
    await ui.arm();await ui.send();assert.equal(count('send'),1);
    node('afx3control').value='DELAY_FEED';node('afx3control').onchange();
    assert.equal(node('afx3value').value,0);assert.equal(node('afx3value').max,'35');
    node('afx3value').value='0';await ui.prepare();
    const zero=calls.filter(c=>c.path==='prepare').at(-1).body.actions[0];
    assert.equal(zero.param,'DELAY_FEED');assert.equal(zero.value,0);
    node('afx3control').value='DELAY_MIX';node('afx3control').onchange();
    assert.equal(node('afx3value').value,15);assert.equal(node('afx3value').max,'50');
  }else if(scenario==='chorus'){
    await ui.poll(III);
    assert.equal(node('afx3control').value,'CHORUS_DEPTH');
    assert.deepEqual(node('afx3control').children.map(c=>c.value),['CHORUS_DEPTH','CHORUS_MIX']);
    assert.equal(node('afx3value').value,35);assert.equal(node('afx3value').min,'0');
    assert.equal(node('afx3value').max,'100');
    node('afx3value').value='';node('afx3value').oninput();await ui.prepare();
    assert.equal(count('prepare'),0,'Blank is not a request for zero');
    node('afx3value').value='0';await ui.prepare();
    const action=calls.find(c=>c.path==='prepare').body.actions[0];
    assert.equal(action.block,'chorus');assert.equal(action.param,'CHORUS_DEPTH');assert.equal(action.value,0);
    await ui.review();ui.renderConfirm();
    assert.match(node('afx3editheading').textContent,/Chorus/);
    assert.match(node('afx3editdescription').textContent,/stays bypassed/);
    assert.match(node('cfacts').children[1].children[1].textContent,/Chorus/);
    assert.match(ui.readonlyNote(),/bypassed Analog Stereo/);
    assert.equal(count('send'),0);node('ack').checked=true;node('afx3muted').checked=true;
    await ui.arm();await ui.send();assert.equal(count('send'),1);
    node('afx3control').value='CHORUS_MIX';node('afx3control').onchange();
    assert.equal(node('afx3value').value,20);assert.equal(node('afx3value').max,'50');
  }else if(scenario==='drive'){
    await ui.poll(III);
    assert.equal(node('afx3control').value,'FUZZ_DRIVE');
    assert.deepEqual(node('afx3control').children.map(c=>c.value),['FUZZ_DRIVE','FUZZ_TONE','FUZZ_MIX']);
    assert.equal(node('afx3value').value,0);assert.equal(node('afx3value').min,'0');
    node('afx3value').value='';node('afx3value').oninput();await ui.prepare();
    assert.equal(count('prepare'),0,'Blank is not a request for zero');
    node('afx3value').value='0';await ui.prepare();
    const action=calls.find(c=>c.path==='prepare').body.actions[0];
    assert.equal(action.block,'drive');assert.equal(action.param,'FUZZ_DRIVE');assert.equal(action.value,0);
    await ui.review();ui.renderConfirm();
    assert.match(node('afx3editheading').textContent,/Drive/);
    assert.match(node('afx3editdescription').textContent,/stays bypassed/);
    assert.match(node('cfacts').children[1].children[1].textContent,/Drive/);
    assert.match(ui.readonlyNote(),/bypassed T808 Mod/);
    assert.equal(count('send'),0);node('ack').checked=true;node('afx3muted').checked=true;
    await ui.arm();await ui.send();assert.equal(count('send'),1);
    node('afx3control').value='FUZZ_MIX';node('afx3control').onchange();
    assert.equal(node('afx3value').value,100);assert.equal(node('afx3value').max,'100');
  }else throw Error('Unknown scenario');
  console.log(JSON.stringify({passed:true,scenario,requests:calls.map(c=>c.path)}));
})().catch(error=>{console.error(error);process.exitCode=1;});
