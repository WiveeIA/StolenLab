const assert=require('node:assert/strict'),M=require('../web/model.js');let n=0;
const ok=x=>{assert.ok(x);n++};function cycle(s,i,a,b){M.adjust(s,0,a);M.adjust(s,1,b);ok(M.start(s,i));ok(!M.start(s,i));ok(s.stock.every(x=>x===0));for(let j=0;j<4;j++)ok(M.next(s,i+j));ok(s.history[0].stock[0]===a&&s.history[0].stock[1]===b);ok(!s.active);ok(JSON.stringify(M.decode(JSON.stringify(s)))===JSON.stringify(s));}
let s=M.fresh();ok(!M.start(s,0));for(let i=0;i<120;i++)cycle(s,i,1+(i%17),i%13);ok(s.history.length===80);
for(let i=0;i<50;i++){s=M.fresh();M.adjust(s,0,i+1);ok(M.start(s,0));ok(M.next(s,1));ok(M.undo(s));ok(s.active.step===0);ok(!M.undo(s));ok(M.cancel(s));ok(s.stock[0]===i+1);}
for(const big of [1e30,99999]){M.adjust(s,1,big);ok(s.stock[1]===M.MAX)}M.adjust(s,1,-999999);ok(s.stock[1]===0);
for(const raw of ['x','null','{}',JSON.stringify({...s,schema:2}),JSON.stringify({...s,stock:[-1,2]}),JSON.stringify({...s,stock:[1.2,0]}),JSON.stringify({...s,active:{stock:[0,0],step:0,start:0}}),' '.repeat(65537)]){assert.throws(()=>M.decode(raw));n++}
s=M.fresh();ok(M.adjust(s,2,4));ok(M.start(s,9));ok(s.active.stock[2]===4);ok(M.cancel(s));ok(s.stock[2]===4);
ok(M.decode(JSON.stringify({...s,stock:[2,3]})).stock.join()==='2,3,0');
console.log(n+' model assertions passed');
