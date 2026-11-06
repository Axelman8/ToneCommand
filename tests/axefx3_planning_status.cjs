// Actual shipped renderer, no account, browser, network or MIDI.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(path.join(__dirname,'../ui/axefx3.js'),'utf8');
const start=source.indexOf('function updatePlannerStatus(){'),end=source.indexOf('let state=null',start);
assert(start>=0&&end>start);
const nodes=Object.fromEntries(['generate','exploreRoutes','namSuggest','requestNext','send','prompt'].map(k=>[k,{disabled:false,textContent:''}]));
const ctx={state:null,plannerNotice:{},el:id=>nodes[id],tcText:(key,v)=>key.replace('{{service}}',v.service)};
vm.createContext(ctx);vm.runInContext(source.slice(start,end)+'\nthis.render=updatePlannerStatus;',ctx);
ctx.render();assert(ctx.plannerNotice.hidden);
ctx.state={connected:true,planning:{backend:'codex',service:'ChatGPT via Codex CLI',problem:'Tool-free hold'}};
ctx.render();assert(!ctx.plannerNotice.hidden);assert(ctx.plannerNotice.textContent.includes('Tool-free hold'));
for(const id of ['generate','exploreRoutes','namSuggest'])assert(nodes[id].disabled);
assert.equal(nodes.requestNext.textContent,'Tool-free hold');
assert(!nodes.send.disabled&&!nodes.prompt.disabled); // A held planner is not a hardware lock or loss of draft.
ctx.state.planning={backend:'api',service:'Explicitly chosen backend',problem:''};
for(const id of ['generate','exploreRoutes','namSuggest'])nodes[id].disabled=false;
ctx.render();assert.equal(ctx.plannerNotice.className,'hint');assert(!nodes.generate.disabled);
assert(/existingControls\(\);\s+updatePlannerStatus\(\);/.test(source));
console.log('PASS selected planner status/hold in the actual FX3 request renderer');
