// Shipped consent functions, no browser or hardware.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(path.join(__dirname,'../ui/axefx3.js'),'utf8');
const start=source.indexOf("let existingConsentTarget='';"),end=source.indexOf('function existingControls(){',start);
assert(start>=0&&end>start);
function make(){
 const ctx={JSON,state:{connected:true,existing_edit_supported:true,preset:329,scene:1,firmware:'33.01.20261031',profile:{variant:'mk2'}},
  existingTargetAck:{checked:false},existingMute:{checked:false},controls(){}};
 vm.createContext(ctx);vm.runInContext(source.slice(start,end)+'\nthis.valid=existingScanConsentValid;this.changed=existingScanConsentChanged;',ctx);
 return ctx;
}
function consent(ctx){ctx.existingTargetAck.checked=true;ctx.existingMute.checked=true;ctx.changed();assert(ctx.valid());}
for(const change of [c=>c.state.preset=328,c=>c.state.scene=2,c=>c.state.firmware='33.02',
 c=>c.state.profile.variant='mk1',c=>c.state.connected=false,c=>c.state=null]){
 const c=make();assert(!c.valid());consent(c);change(c);
 assert(!c.valid());assert(!c.existingTargetAck.checked);assert(!c.existingMute.checked);
}
const same=make();consent(same);same.state={...same.state};assert(same.valid());
same.existingMute.checked=false;same.changed();assert(!same.valid());
assert(source.includes('||!scanConfirmed||!targets.length'));
assert(source.includes('if(!existingScanConsentValid())throw new Error'));
console.log('PASS fresh target-bound survey consent before any scan token');
