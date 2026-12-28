export type Signals={text:string,t:number,r:number,s:number,q:number,ok:number,wrong:number,hidden:boolean}
export type Arm={yes:number,no:number}
export type Policy=Record<string,Arm[]>
export type Outcome={strategy:number,correct:boolean,source:string,at:number}
export function complexity(text:string){
 const long=text.split(/[。！？.!?]/).some(sentence=>sentence.length>55)
 const technical=/[=∑∫α-ω]|[A-Z]{3,}|[0-9]+(?:\.\d+)?%/.test(text)
 return 1+(long?.2:0)+(technical?.15:0)
}
export function expected(text:string,speed:number){
 return Math.max(3,text.length*60*complexity(text)/speed)
}
// Only use a clean first pass. Clamp outliers before exponential smoothing.
export function baseline(p:Signals,speed:number){
 const ratio=p.t/expected(p.text,speed)
 if(p.text.length<35||p.t<5||p.r||p.q||p.s||p.hidden||p.ok+p.wrong||ratio<.55||ratio>1.65)return null
 const observed=p.text.length*60*complexity(p.text)/p.t
 return Math.max(60,Math.min(1000,Math.round(.85*speed+.15*observed)))
}
export function assess(p:Signals,speed:number){
 const over=Math.min(1,Math.max(0,p.t/expected(p.text,speed)-1))
 const n=p.ok+p.wrong
 const weighted:[string,number][]=[
  ['停留较长',.35*over],['返回重读',.25*Math.min(1,p.r/2)],
  ['划选词句',.15*Math.min(1,p.s/2)],['主动求助',.1*Math.min(1,p.q/2)],
  ['自测错题',n?.15*p.wrong/n:0]
 ]
 const signals=weighted.filter(([,x])=>x>0)
 const score=signals.reduce((a,b)=>a+b[1],0)/(n?1:.85)
 return {score,reasons:signals.map(([k])=>k),prompt:!p.hidden&&signals.length>=2&&score>=.5}
}
export function context(level:string,text:string,selected:boolean){
 return level+'/'+(selected?'划词':complexity(text)>1?'复杂段':'普通段')
}
export function record(policy:Policy,key:string,i:number,success:boolean){
 const arms=policy[key]??=Array.from({length:4},()=>({yes:0,no:0}))
 arms[i][success?'yes':'no']++
}
// Gamma(k,1) is a sum of k independent exponential samples for integer k.
function gamma(k:number,rng:()=>number){
 let sum=0
 for(let i=0;i<k;i++)sum-=Math.log(Math.max(Number.MIN_VALUE,1-rng()))
 return sum
}
export function recommend(arms:Arm[]|undefined,key:string,skip=-1,rng=Math.random){
 const order=key.endsWith('划词')?[3,0,1,2]:key.endsWith('复杂段')?[1,0,2,3]:[0,1,2,3]
 const candidates=order.filter(i=>i!==skip)
 if(!arms||arms.reduce((n,a)=>n+a.yes+a.no,0)<2){
  return candidates.find(i=>!arms?.[i].no)??candidates[0]
 }
 let best=candidates[0],max=-1
 for(const i of candidates){
  const a=gamma(1+arms[i].yes,rng),b=gamma(1+arms[i].no,rng)
  const sample=a/(a+b)
  if(sample>max){max=sample;best=i}
 }
 return best
}
