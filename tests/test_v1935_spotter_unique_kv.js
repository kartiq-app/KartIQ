const fs=require('fs');const vm=require('vm');const assert=require('assert');
const src=fs.readFileSync('static/js/spotter/spotter.js','utf8');
function extract(start,end){const a=src.indexOf(`function ${start}(`);assert(a>=0,start);const b=src.indexOf(`function ${end}(`,a);assert(b>a,end);return src.slice(a,b)}
const methods=extract('spotterOccupiedKvIds','launchSpotterFoundation')+extract('spotterAllocateKv','spotterFindDriver');
const ctx={Set, Object, Number, Math, String, console,
 spotterState:{kartRegistry:{},queue:[],maintenance:[],incoming:[],assignments:{},nextKvNumber:1},
 window:{velocitySharedSpotterState:{}},
 spotterKvFromNumber:n=>`KV${String(n).padStart(2,'0')}`,
 spotterLiveState:()=>({drivers:[]}),spotterDriverKey:d=>d.key,
 spotterMetricsForDriver:()=>({score:null,confidence:null}),
 spotterCardId:()=>`card-${Math.random()}`,
 spotterStableTeamLabel:d=>d.key,spotterStableTeamNumber:()=>null,
 velocityKartIdentityForDriver:d=>d.kv?{kv:d.kv}:null};
vm.createContext(ctx);vm.runInContext(methods,ctx);
// Already seeded 20 physical KVs from current SQL run: keep their numbers.
for(let i=1;i<=20;i++)ctx.spotterState.kartRegistry[`KV${String(i).padStart(2,'0')}`]={history:[]};
const drivers=Array.from({length:20},(_,i)=>({key:`team${i+1}`,kv:`KV${String(i+1).padStart(2,'0')}`,pos:i+1,kart:i+1}));
ctx.spotterLiveState=()=>({drivers});
const used=ctx.spotterOccupiedKvIds();const seeded=ctx.spotterSeedGridAssignments(used,1);
assert.strictEqual(Object.keys(seeded.assignments).length,20);
assert.strictEqual(seeded.assignments.team1.kv,'KV01');
assert.strictEqual(seeded.assignments.team20.kv,'KV20');
let next=seeded.next,queue=[];
for(let i=0;i<4;i++){const a=ctx.spotterNextUnusedKv(used,next);next=a.next;queue.push(a.kv)}
assert.deepStrictEqual(queue,['KV21','KV22','KV23','KV24']);
assert.strictEqual(new Set([...Object.values(seeded.assignments).map(a=>a.kv),...queue]).size,24);
ctx.spotterState.queue=queue.map(kv=>({kv}));ctx.spotterState.assignments=seeded.assignments;ctx.spotterState.nextKvNumber=next;
assert.strictEqual(ctx.spotterAllocateKv(),'KV25');
// A new unidentified live driver also gets a fresh KV, not an already registered KV.
ctx.spotterLiveState=()=>({drivers:[...drivers,{key:'additional',pos:21,kart:21}]});
const seeded2=ctx.spotterSeedGridAssignments(ctx.spotterOccupiedKvIds(),ctx.spotterState.nextKvNumber);
assert.strictEqual(seeded2.assignments.additional.kv,'KV26');
console.log('PASS: 20 preserved on track; 4 unused quick change KV21-24; next KV25; new live driver KV26');
