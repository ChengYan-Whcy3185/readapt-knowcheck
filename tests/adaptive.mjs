import assert from 'node:assert/strict'
import {assess,baseline,context,record,recommend,expected} from '../frontend/adaptive.ts'
const p={text:'读'.repeat(50),r:0,s:0,q:0,ok:0,wrong:0,hidden:false,t:12}
assert.equal(expected(p.text,300),10)
assert.equal(baseline(p,300),293)
for(const alter of [{t:1},{t:99},{q:1},{s:2},{r:1},{wrong:1},{hidden:true}]){
 assert.equal(baseline({...p,...alter},300),null)
}
assert.equal(assess({...p,t:90},300).prompt,false)
assert.equal(assess({...p,t:22,r:1},300).prompt,true)
assert.equal(assess({...p,t:22,r:1,hidden:true},300).prompt,false)
const key=context('本科导读',p.text,false),policy={}
assert.equal(recommend(undefined,key),0)
record(policy,key,0,false)
assert.equal(recommend(policy[key],key),1)
assert.equal(policy[context('研究生精读',p.text,false)],undefined)
assert.equal(recommend(undefined,context('本科导读',p.text,true)),3)
let seed=123
function draw(){
 seed=(Math.imul(1664525,seed)+1013904223)>>>0
 return seed/4294967296
}
for(let i=0;i<10;i++)record(policy,key,2,true)
const counts=[0,0,0,0]
for(let i=0;i<2000;i++){
 counts[recommend(policy[key],key,-1,draw)]++
 assert.notEqual(recommend(policy[key],key,2,draw),2)
}
assert(counts[2]>1400&&counts.every(n=>n>0))
console.log('Synthetic sampling check (2000 draws):',counts)
