// Exercise the shipped pure formatter in Node; no browser, API, account or MIDI.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'../ui/axefx3.js'),'utf8');
const start=source.indexOf('function existingValue('),end=source.indexOf('\nfunction showDesign(',start);
assert(start>=0&&end>start);
const format=vm.runInNewContext(source.slice(start,end)+'\nexistingValue;');
assert.equal(format({},5.123456,true),'5.123');
assert.equal(format({},5.123456),'5.123456');
assert.equal(format({},5,true),'5');
assert.equal(format({},5.000305),'5.000305');
assert.notEqual(format({},5,true),format({},5.000305));
assert.equal(format({unit:'dB'},-12.5),'-12.5 dB');
assert.equal(format({unit:'pF',display_decimals:1},100.003514),'100 pF');
assert.equal(format({unit:'pF',display_decimals:1},250.17),'250.2 pF');
assert.equal(format({unit:'pF',display_decimals:1},250.17,true),'250.2 pF');
assert.equal(format({display_decimals:2},7.00003),'7');
assert.equal(format({display_decimals:2},7.00003,true),'7');
const binary={value_labels:{0:'Off',1:'On'}};
assert.equal(format(binary,0),'Off');assert.equal(format(binary,1),'On');
assert.equal(format(binary,0.5),'0.5');
for(const invalid of [-1,20,Infinity,'2']){
  assert.equal(format({display_decimals:invalid},1.23456,true),'1.235');
  assert.equal(format({display_decimals:invalid},1.23456),'1.23456');
}
console.log('PASS shipped existing-value formatter: units, precision, binary labels and old numeric fallback; no browser');
