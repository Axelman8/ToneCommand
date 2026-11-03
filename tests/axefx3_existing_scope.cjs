// Test the shipped selection fragment without a browser or hardware.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'../ui/axefx3.js'),'utf8');
const begin=source.indexOf('const existingScope=document.createElement('),end=source.indexOf('\nconst existingDeltas=',begin);
assert(begin>=0&&end>begin);
class Element{
  constructor(tag){this.tag=tag;this.children=[];}
  append(...items){this.children.push(...items);}
  after(item){this.afterElement=item;}
}
const calls=[],context={document:{createElement:tag=>new Element(tag)},
  tcText:(key,args={})=>key.replace(/\{\{(\w+)\}\}/g,(_,k)=>String(args[k])),
  api:async(...args)=>calls.push(args),run:fn=>fn(),existingScan:{token:'old'},
  resetIntake:()=>calls.push('reset'),invalidate:()=>calls.push('invalidate')};
for(const name of ['existingScanPanel','existingScanTarget','existingMuteLabel','existingScanButton','existingScanStatus','existingModeLabel'])context[name]=new Element('section');
vm.createContext(context);vm.runInContext(source.slice(begin,end)+'\nthis.choices=existingSceneChoices;this.selected=selectedExistingScenes;this.scope=existingScope;',context);
assert.deepEqual(Array.from(context.selected()),[1,2,3,4,5,6,7,8]);
assert.equal(context.scope.tag,'fieldset');assert.equal(context.scope.id,'existingSceneScope');
assert(context.choices.every((c,i)=>c.input.type==='checkbox'&&c.input.id==='existingScene'+(i+1)));
for(const c of context.choices)c.input.checked=Number(c.input.value)%2===1;
assert.deepEqual(Array.from(context.selected()),[1,3,5,7]);
(async()=>{
  await context.choices[0].input.onchange();
  assert.equal(calls[0][0],'discard');assert.equal(context.existingScan,null);
  assert.deepEqual(calls.slice(1),['reset','invalidate']);
  for(const c of context.choices)c.input.checked=false;
  assert.deepEqual(Array.from(context.selected()),[]);
  assert(source.includes('target_scenes:selectedExistingScenes()'));
  assert(source.includes('existingScope.disabled=busy'));
  assert(source.includes('||!targets.length'));
  console.log('PASS shipped scope selection, discard and payload; no browser');
})().catch(error=>{console.error(error);process.exitCode=1;});
