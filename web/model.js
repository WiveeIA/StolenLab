(function(global){ "use strict";
const MAX=9999, own=(v,k)=>Object.prototype.hasOwnProperty.call(v,k);
const sizes=['small','large','normal'], stages=4, lim=80, range=(v,a,b)=>Number.isInteger(v)&&v>=a&&v<=b;
function fresh(){return {schema:1,lang:'ru',fx:true,taught:false,stock:[0,0,0],active:null,history:[]};}
const counts=a=>Array.isArray(a)&&(a.length===2||a.length===3)&&a.every(v=>range(v,0,MAX));
const migrate=a=>a.length===2?[a[0],a[1],0]:a.slice();
const validTime=t=>Number.isSafeInteger(t)&&t>=0&&t<=8640000000000000;
function batch(b,finished){return b&&typeof b==='object'&&counts(b.stock)&&b.stock.some(v=>v>0)&&range(b.step,0,finished?stages:stages-1)&&validTime(b.start)&&(!finished||(b.step===stages&&validTime(b.end)&&b.end>=b.start));}
function clean(b,done){const o={stock:migrate(b.stock),step:b.step,start:b.start};if(done)o.end=b.end;return o;}
function decode(raw){if(typeof raw!=='string'||raw.length>65536)throw Error('size');let s=JSON.parse(raw);
if(!s||s.schema!==1||!['ru','en'].includes(s.lang)||typeof s.fx!=='boolean'||typeof s.taught!=='boolean'||!counts(s.stock)||!own(s,'active')||(s.active!==null&&!batch(s.active,false))||!Array.isArray(s.history)||s.history.length>lim||!s.history.every(b=>batch(b,true)))throw Error('schema');
return {schema:1,lang:s.lang,fx:s.fx,taught:s.taught,stock:migrate(s.stock),active:s.active?clean(s.active,false):null,history:s.history.map(b=>clean(b,true))};}
function adjust(s,i,n){if(!range(i,0,2)||!Number.isInteger(n))return false;s.stock[i]=Math.max(0,Math.min(MAX,s.stock[i]+n));return true;}
function start(s,now){if(s.active||!s.stock.some(Boolean)||!validTime(now))return false;s.active={stock:migrate(s.stock),step:0,start:now};s.stock=[0,0,0];return true;}
function next(s,now){if(!s.active||!validTime(now))return false;s.active.step++;if(s.active.step===stages){s.active.end=Math.max(s.active.start,now);s.history.unshift(clean(s.active,true));s.history=s.history.slice(0,lim);s.active=null;}return true;}
function undo(s){if(!s.active||s.active.step<1)return false;s.active.step--;return true;}
function cancel(s){if(!s.active||s.stock.some((v,i)=>v+s.active.stock[i]>MAX))return false;s.stock=s.stock.map((v,i)=>v+s.active.stock[i]);s.active=null;return true;}
const api={fresh,sizes,stages,MAX,lim,decode,adjust,start,next,undo,cancel};global.FieldKit=api;if(typeof module==='object')module.exports=api;
})(typeof globalThis==='undefined'?window:globalThis);
