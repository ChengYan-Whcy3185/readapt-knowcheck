<script setup lang="ts">
import {computed,ref,onMounted,nextTick,watch} from 'vue'
import {initial,article,modes,paper} from './reader'
import {keywords,cloze,example,verification} from './local'
import {assess,baseline,context,expected,recommend,record} from './adaptive'
import Original from './Original.vue'
import {importPdf,type Preview} from './pdf'
import {analyze,route} from './path'
import {checks} from './diagnostic'
import Paper from './Paper.vue'
import PassagePicker from './PassagePicker.vue'
import ContrastCheck from './ContrastCheck.vue'
import {cloud, pdfLimit, readArchive, saveArchive, saveOriginal, clearArchive} from './browserStorage'
import type {Evidence} from './evidence'
const paperLoaded=ref(false)
async function sendPaper(paragraphs:string[]):Promise<Evidence[]>{
 if(!online.value)throw Error('请先配置模型')
 const r=await fetch('/api/paper',{method:'POST',headers:{'Content-Type':'application/json','X-Reader-Key':secret.value.trim()},
 body:JSON.stringify({provider:provider.value,model:model.value.trim(),level:level.value,paragraphs})})
 const data=await r.json()
 if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'分析失败，请检查文章长度')
 return data.items
}
async function generateContrast(text: string, signal: AbortSignal): Promise<unknown> {
 if (!online.value) throw Error('请在模型设置中启用在线阅读。')
 const response = await fetch('/api/contrast', {
  method: 'POST',
  signal,
  headers: {'Content-Type': 'application/json', 'X-Reader-Key': secret.value.trim()},
  body: JSON.stringify({provider: provider.value, model: model.value.trim(), level: level.value, text}),
 })
 const data = await response.json()
 if (!response.ok) throw Error(typeof data.detail === 'string' ? data.detail : '生成失败，请检查选段。')
 return data
}
const testing=ref(''),choice=ref(-1)
function checkConcept(name:string){
 testing.value=testing.value===name?'':name
 choice.value=-1
}
function grade(i:number){
 if(choice.value!==-1)return
 choice.value=i
 if(i!==checks[testing.value].correct){
  s.value.knowledge[testing.value]='review'
  save()
 }
}
const notes=computed(()=>example(part.value.text))
function demo(i:number){
 const body=notes.value?.[i]
 if(!body)return
 reset();mode.value=modes[i];result.value={body}
 if(s.value.track)part.value.q++
}
const online=ref(false)
const presets={'通义千问':'qwen-plus',OpenAI:'gpt-4o-mini',DeepSeek:'deepseek-chat'}
const provider=ref<keyof typeof presets>('通义千问')
const model=ref('qwen-plus'),secret=ref('')
const paperModes=['研究问题','方法拆解','结果解读','批判性阅读']
function disconnect(){
 paperLoaded.value=false
 reset();online.value=false;secret.value=''
}
function connect(){
 if(!model.value.trim()||!secret.value.trim())return
 reset();online.value=true;panel.value=''
}
const texts=computed(()=>doc.value.parts.map(p=>p.text))
const keys=computed(()=>keywords(part.value.text,texts.value))
function offline(){
 reset()
 const quiz=cloze(part.value.text,keys.value,texts.value)
 if(!quiz){msg.value='本段可用关键词不足，请换一段';return}
 mode.value='离线填空';result.value=quiz
}
const uid=localStorage.readaptId ||= crypto.randomUUID()
const url='/api/state/'+uid
const s=ref(initial()), ready=ref(false),msg=ref(''),panel=ref('')
const doc=computed(()=>s.value.docs[s.value.current]),part=computed(()=>doc.value.parts[doc.value.at])
const level=computed(()=>s.value.level)
const info=computed(()=>analyze(texts.value))
const path=computed(()=>route(info.value,level.value==='研究生精读',s.value.knowledge))
const chapter=computed(()=>info.value.sections.find(x=>x.start<=doc.value.at&&x.end>=doc.value.at)!)
const step=computed(()=>path.value.findIndex(x=>!x.term&&x.start===chapter.value.start))
const chapters=computed(()=>path.value.filter(x=>!x.term))
const review=computed(()=>path.value.filter(x=>x.term))
function setLevel(l:string){
 if(l!==level.value){skip.value=-1;reset();s.value.level=l;save()}
}
function mark(name:string,status:'known'|'review'){
 if(s.value.knowledge[name]===status)delete s.value.knowledge[name]
 else s.value.knowledge[name]=status
 save()
}
const quote=ref('')
watch(panel,()=>nextTick(()=>{const el=document.querySelector('.dialog');if(el)el.scrollTop=0}))
function locate(i:number,text:string){
 jump(i)
 quote.value=text
 nextTick(()=>document.querySelector('p.active mark')?.scrollIntoView({block:'center'}))
}
function practiceAt(index:number) {
 clearTimeout(scrolling)
 focus(index,true)
 panel.value='真懂了吗？'
}
function jump(i:number){
 panel.value='';focus(i,true)
}
const difficulty=computed(()=>assess(part.value,s.value.speed))
const suppressed=ref(false)
let cooldown=0
function pauseHint(){
 suppressed.value=true;clearTimeout(cooldown)
 cooldown=window.setTimeout(()=>suppressed.value=false,60000)
}
function dismiss(){
 part.value.hidden=true;pauseHint();save()
}
function updateSpeed(){
 const p=part.value
 if(!s.value.track||p.sampled)return
 p.sampled=true
 const next=baseline(p,s.value.speed)
 if(next!==null){s.value.speed=next;s.value.updates++}
}
const sum=computed(()=>doc.value.parts.reduce((a,p)=>({t:a.t+p.t,r:a.r+p.r,q:a.q+p.q,ok:a.ok+p.ok,wrong:a.wrong+p.wrong,len:a.len+p.text.length}),{t:0,r:0,q:0,ok:0,wrong:0,len:0}))
const format=(t:number)=>Math.floor(t/60)+':'+String(t%60).padStart(2,'0')
const word=ref(''),title=ref(''),raw=ref(''),mode=ref(''),loading=ref(false),rated=ref(false),answer=ref(-1)
type Result={body?:string,warnings?:string[],options?:string[],question?:string,answer?:number,reason?:string}
const result=ref<Result>({})
const skip=ref(-1),after=ref(-1)
const policyKey=computed(()=>context(level.value,part.value.text,!!word.value))
const best=computed(()=>{
 const key=context(level.value,part.value.text,!!word.value)
 return recommend(s.value.policy[key],key,skip.value)
})
const outcomes=computed(()=>doc.value.outcomes??[])
const followup=computed(()=>verification(part.value.text))
function verify(){
 const i=modes.indexOf(mode.value)
 if(i<0)return
 after.value=i
 if(online.value){help('理解自测');return}
 if(!followup.value)return
 answer.value=-1;mode.value='迁移自测';result.value=followup.value
}
function retry(){
 const i=best.value
 after.value=-1
 if(online.value)help(modes[i])
 else demo(i)
}
function suggest(){
 pauseHint()
 if(online.value||notes.value)retry()
 else{reset();mode.value='本地拆句';result.value={body:part.value.text.replace(/([。；！？，])/g,'$1\n')}}
}
let seq=0,last=Date.now(),saving=Promise.resolve(),clearing=false
function save(){
 if(!ready.value||clearing)return
 const body=JSON.stringify(s.value)
 saving=saving.then(async()=>{
  if(cloud){await saveArchive(uid,body);return}
  const r=await fetch(url,{method:'PUT',headers:{'Content-Type':'application/json'},body})
  if(!r.ok)throw Error()
 }).catch(()=>{msg.value=cloud?'无法保存到当前浏览器':'保存失败，请检查本地服务'})
}
function reset(){
 after.value=-1
 quote.value='';seq++;result.value={};word.value='';mode.value='';loading.value=false;msg.value='';rated.value=false;answer.value=-1
}
const preview=ref<Preview>(),importing=ref(false)
const original=computed(()=>doc.value.pdf)
const findText=ref(''),formula=ref('')
const matches=computed(()=>{
 const key=findText.value.trim().toLowerCase()
 return key?texts.value.flatMap((t,i)=>t.toLowerCase().includes(key)?[i]:[]):[]
})
function findNext(back=false){
 const list=matches.value
 if(!list.length)return
 const index=back?[...list].reverse().find(i=>i<doc.value.at)??list[list.length-1]:list.find(i=>i>doc.value.at)??list[0]
 focus(index,true)
 const text=texts.value[index],key=findText.value.trim()
 const offset=text.toLowerCase().indexOf(key.toLowerCase())
 quote.value=text.slice(offset,offset+key.length)
}
const pageBlank=computed(()=>original.value?.show&&original.value.regions[doc.value.at]?.page!==original.value.page)
function turn(n:number){
 const pdf=original.value
 if(!pdf)return
 pdf.page=n
 const index=pdf.regions.findIndex(r=>r.page===n)
 if(index>=0)focus(index)
 else reset()
 save()
}
function switchView(){
 const pdf=original.value
 if(!pdf)return
 pdf.show=!pdf.show
 if(pdf.show)pdf.page=pdf.regions[doc.value.at].page
 save()
 nextTick(()=>focus(doc.value.at,true))
}
function focus(i:number,scroll=false){
 if(original.value&&original.value.page!==original.value.regions[i].page){
  original.value.page=original.value.regions[i].page;save()
 }
 if(i!==doc.value.at){
  if(i===doc.value.at+1)updateSpeed()
  skip.value=-1
  reset()
  if(s.value.track&&i<doc.value.at&&doc.value.parts[i].t>0)doc.value.parts[i].r++
  doc.value.at=i;save()
 }
 last=Date.now()
 if(scroll)nextTick(()=>document.getElementById('p'+i)?.scrollIntoView({block:'center'}))
}
function open(i:number){
 findText.value='';formula.value=''
 skip.value=-1
 paperLoaded.value=false
 testing.value=''
 reset();panel.value='';s.value.current=i;save()
 nextTick(()=>{document.querySelector('main')!.scrollTop=0;if(doc.value.at&&!pageBlank.value)focus(doc.value.at,true)})
}
let scrolling=0
function scrollRead(e:Event){
 if(original.value?.show)return
 const box=e.currentTarget as HTMLElement
 clearTimeout(scrolling)
 scrolling=window.setTimeout(()=>{
  if(original.value?.show || panel.value)return
  const b=box.getBoundingClientRect()
  const current=document.getElementById('p'+doc.value.at)?.getBoundingClientRect()
  if(!current||current.bottom>b.top&&current.top<b.bottom)return
  const item=Array.from(box.querySelectorAll('p')).find(el=>{
   const a=el.getBoundingClientRect()
   return a.bottom>b.top+30&&a.top<b.bottom
  })
  if(item)focus(Number(item.id.slice(1)))
 },300)
}
function select(i:number){
 const text=getSelection()?.toString().trim()||''
 focus(i)
 if(text.length<=60&&text&&part.value.text.includes(text)){
  skip.value=-1;reset();word.value=text
  if(s.value.track)part.value.s++
 }
}
async function help(name:string,content=part.value.text){
 const current=++seq
 mode.value=name;loading.value=true;msg.value='';result.value={};rated.value=false;answer.value=-1
 const p=part.value
 try{
  const r=await fetch('/api/help',{method:'POST',headers:{'Content-Type':'application/json','X-Reader-Key':secret.value.trim()},body:JSON.stringify({provider:provider.value,model:model.value.trim(),level:level.value,text:content,mode:name,word:name==='公式讲解'?'':word.value})})
  const data=await r.json()
  if(current!==seq)return
  if(!r.ok)throw Error(data.detail)
  if(s.value.track&&name!=='理解自测')p.q++
  result.value=data
 }catch(e){if(current===seq)msg.value=String(e)}
 finally{if(current===seq)loading.value=false;save()}
}
function rate(good:boolean){
 const i=modes.indexOf(mode.value)
 if(i<0||rated.value)return
 record(s.value.policy,policyKey.value,i,good)
 skip.value=good?-1:i
 s.value.prefs[i][good?'yes':'no']++;rated.value=true;save()
}
function respond(i:number){
 if(answer.value!==-1)return
 answer.value=i
 if(s.value.track)part.value[i===result.value.answer?'ok':'wrong']++
 if(after.value>=0){
  const correct=i===result.value.answer
  if(!correct)skip.value=after.value
  if(s.value.track)(doc.value.outcomes??=[]).push({strategy:after.value,correct,source:online.value?'在线':'预编',at:doc.value.at})
 }
 save()
}
async function file(e:Event){
 const f=(e.target as HTMLInputElement).files?.[0];if(!f)return
 try{
 importing.value=true;preview.value=undefined;raw.value=''
 if(f.size>pdfLimit)throw Error('文件不能超过 '+pdfLimit/1e6+' MB')
 if(f.name.toLowerCase().endsWith('.pdf')){
 const r=await fetch('/api/pdf',{method:'POST',body:f});const d=await r.json()
 if(!r.ok)throw Error(d.detail)
 preview.value={...d,file:f};raw.value=d.text
 }else raw.value=await f.text()
 title.value=f.name.replace(/\.[^.]+$/,'')
 }catch(e){alert(String(e))}finally{importing.value=false;(e.target as HTMLInputElement).value=''}
}
async function add(){
 if(importing.value||!raw.value.trim()||(!preview.value&&raw.value.length>50000))return
 importing.value=true
 try{
  const name=title.value.trim()||'未命名文章'
  if(preview.value){
   let id:string
   if(cloud)id=await saveOriginal(uid,preview.value.file)
   else{
    const r=await fetch('/api/original/'+uid,{method:'POST',body:preview.value.file})
    const data=await r.json()
    if(!r.ok)throw Error(data.detail)
    id=data.id
   }
   s.value.docs.unshift(importPdf(name,preview.value,id))
  }else s.value.docs.unshift(article(name,raw.value))
  preview.value=undefined;raw.value=title.value='';open(0)
 }catch(e){alert(String(e))}finally{importing.value=false}
}
async function wipe(){
 if(!confirm('删除这个阅读档案的所有文章、反馈和阅读记录？'))return
 clearing=true;await saving
 try{
 if(cloud)await clearArchive(uid)
 else if(!(await fetch(url,{method:'DELETE'})).ok)throw Error()
 localStorage.removeItem('readaptId');location.reload()}catch{clearing=false;alert('清除失败')}
}
function track(enabled:boolean){
 s.value.track=enabled;s.value.asked=true;last=Date.now();save()
}
const cal=ref(0)
function calibrate(){
 if(cal.value){s.value.speed=Math.min(1000,Math.max(60,Math.round(calText.length*60/cal.value)));s.value.updates=0;cal.value=0;save()}
 else cal.value=1
}
const calText='雨后的清晨，公园的小路上落满了树叶。管理员没有急着把它们全部扫走，而是先把路中央的叶子拢到两旁，让行人可以安全地走过去。草地上的落叶则留在原处。经过一段时间，它们会慢慢分解，成为土壤的一部分。到了午后，太阳从云层后面露出来，小路已经干了，树下的泥土依然湿润。'
onMounted(async()=>{
 try{
 if(cloud){
  const data=await readArchive(uid)
  if(data)s.value={...initial(),...data}
 }else{
  const r=await fetch(url);if(!r.ok)throw Error()
  const d=await r.json();if(d.data)s.value={...initial(),...d.data}
 }
 if(!s.value.docs.some(a=>a.tag===paper.tag))s.value.docs.push(structuredClone(paper))
 ready.value=true;open(s.value.current)
 }catch{msg.value='读取失败，请刷新页面';return}
 for(const event of ['pointerdown','pointermove','keydown','wheel','touchstart','focus'])window.addEventListener(event,()=>last=Date.now())
 setInterval(()=>{
 if(document.hidden||!document.hasFocus())return
 if(panel.value==='校准'&&cal.value){cal.value++;return}
 if(original.value?.show||!s.value.track||panel.value||Date.now()-last>60000||loading.value||mode.value)return
 const rect=document.getElementById('p'+doc.value.at)?.getBoundingClientRect(),main=document.querySelector('main')!.getBoundingClientRect()
 if(rect&&rect.bottom>main.top&&rect.top<main.bottom&&rect.top<innerHeight)part.value.t++
 },1000)
 setInterval(()=>{if(s.value.track)save()},5000)
 window.addEventListener('pagehide',save)
 document.addEventListener('visibilitychange',()=>{if(document.hidden)save()})
})
</script>
<template>
<div class="shell" :class="{night:s.night}" @keydown.esc="panel=''">
<header><strong><svg width="34" height="32" viewBox="0 0 34 32"><path fill="#19816b" d="M1 4Q10 3 16 9V30Q9 24 1 25ZM33 4Q24 3 18 9V30Q24 24 33 25Z"/><path fill="#94d4aa" d="M16 7Q8 6 8 0Q16 0 16 7"/></svg>阅适 <em>Readapt</em></strong>
<nav><button class="on" @click="panel=''">阅读</button><button @click="panel='阅读报告'">阅读报告</button><button @click="panel='个人画像'">个人画像</button></nav>
<button class="primary" @click="panel='导入文章'">＋ 导入文章</button></header>
<div v-if="!ready">{{msg||'载入中…'}}</div>
<div class="layout" v-else>
<aside><div class="label">我的书架 <small>{{s.docs.length}}</small></div>
<button v-for="(a,i) in s.docs" :class="{chosen:i===s.current}" @click="open(i)"><b>{{a.title}}</b><small>{{a.tag}}　·　{{a.parts.length}} 段</small></button>
<div class="foot"><button @click="panel='阅读设置'">⚙　阅读设置</button><small>{{cloud?'本浏览器档案':'本地档案'}} · {{s.track?'记录已开启':'记录已暂停'}}</small></div></aside>
<main @scroll="scrollRead" :class="{pdfMode:original?.show}">
<div v-if="original" class="pdfToggle"><span>第 {{original.page}} 页</span>
<div class="pdfSearch"><input type="search" v-model="findText" @keydown.enter.prevent="findNext($event.shiftKey)" placeholder="查找全文" aria-label="查找全文">
<template v-if="findText.trim()"><small>{{matches.indexOf(doc.at)+1}} / {{matches.length}} 段</small>
<button aria-label="上个匹配段" :disabled="!matches.length" @click="findNext(true)">↑</button>
<button aria-label="下个匹配段" :disabled="!matches.length" @click="findNext()">↓</button></template></div><button class="on" @click="switchView">{{original.show?'切换到文本':'查看原页'}}</button></div>
<Original v-if="original?.show" :key="original.id" :pdf="original" :uid="uid" :at="doc.at" @turn="turn" @pick="focus"/>
<template v-else>
<div class="toolbar"><span>{{doc.tag}}　/　{{sum.len}} 字</span><div><button @click="s.size=Math.max(15,s.size-1);save()">A−</button><button @click="s.size=Math.min(30,s.size+1);save()">A＋</button><button @click="panel='阅读设置'">设置</button></div></div>
<article>
<div class="cover"><svg viewBox="0 0 700 150" preserveAspectRatio="xMaxYMid slice"><defs><linearGradient id="sky"><stop stop-color="#e6f2eb"/><stop offset="1" stop-color="#9fd6db"/></linearGradient></defs><path fill="url(#sky)" d="M0 0H700V150H0Z"/><circle fill="#fff4ce" cx="558" cy="52" r="30"/><path fill="#c7e3dc" d="M0 119L285 103 393 66 457 91 531 78 611 100 700 39V150H0Z"/><path fill="#86bfaf" d="M170 150Q321 119 397 113T587 103L700 82V150Z"/><path fill="#498f81" d="M370 150Q535 106 582 115T700 68V150Z"/><path fill="#226859" d="M500 150Q620 128 700 93V150Z"/><path stroke="#31665f" stroke-width="2" fill="none" d="M435 47q7 -2 12 4q4 -8 11 -9M474 32q5 0 9 3q3 -5 8 -6"/></svg>
<div><small>READAPT　/　{{doc.tag}}</small><h1>{{doc.title}}</h1></div></div>
<p v-for="(p,i) in doc.parts" :id="'p'+i" :class="{active:i===doc.at}" :style="{fontSize:s.size+'px',lineHeight:s.line}" tabindex="0" @keydown.enter="focus(i)" @click="select(i)"><sup>{{String(i+1).padStart(2,'0')}}</sup><template v-if="i===doc.at&&quote&&p.text.includes(quote)">{{p.text.slice(0,p.text.indexOf(quote))}}<mark>{{quote}}</mark>{{p.text.slice(p.text.indexOf(quote)+quote.length)}}</template><template v-else>{{p.text}}</template></p>
<button class="on" @click="panel='阅读报告'">查看阅读报告 →</button>
</article>
</template>
</main>
<section>
<div class="label">✧　论文助手 <button class="on" @click="panel='模型设置'">{{online?provider:'模型设置'}}</button></div>
<div class="levels"><button v-for="l in ['本科导读','研究生精读']" :class="{on:level===l}" @click="setLevel(l)">{{l}}</button></div>
<small>{{online?model:'本地分析 · 配置个人 API 后可生成讲解'}}</small>
<button class="on" @click="paperLoaded=true;panel='论文分析'">论文分析 · 原文摘录与概念图 →</button>
<div class="card guide" v-if="chapters.length>1||info.terms.length">
<div class="row"><b>阅读路径</b><button class="on" @click="panel='阅读路径'">查看路径 →</button></div>
<small>{{chapters.length}} 个部分 · {{review.length}} 个概念建议预习</small>
<div class="strip"><button v-for="(item,i) in chapters" :class="{on:item.start===chapter.start}" @click="jump(item.start)">{{i+1}} {{item.name}}</button></div>
<div>{{path[step]?.tip}}</div>
<button v-if="path[step+1]" class="follow" @click="jump(path[step+1].start)">下一节 · {{path[step+1].name}} →</button>
</div>
<PassagePicker :texts="texts" :at="doc.at" compact @pick="practiceAt"/>
<div v-if="pageBlank" class="tip">此页没有可选文字。可直接查看图表或翻页。段落讲解暂不可用。</div>
<template v-else>
<button class="on" @click="panel='真懂了吗？'">换个条件试试 · 真懂了吗？ →</button>
<div class="card"><div class="row">当前段落 <b>{{doc.at+1}} / {{doc.parts.length}}</b></div>
<template v-if="original?.show"><small>点击原页文字框选段。原页暂停自动计时，划词请切换到文本。</small><div class="pdfText"><template v-if="quote&&part.text.includes(quote)">{{part.text.slice(0,part.text.indexOf(quote))}}<mark>{{quote}}</mark>{{part.text.slice(part.text.indexOf(quote)+quote.length)}}</template><template v-else>{{part.text}}</template></div></template>
<progress :value="doc.at+1" :max="doc.parts.length"/>
<div class="row"><button :disabled="!doc.at" @click="focus(doc.at-1,true)">← 上一段</button><button :disabled="doc.at+1===doc.parts.length" @click="focus(doc.at+1,true)">下一段 →</button></div>
</div>
<div v-if="!s.asked" class="tip">开启本地记录后，可根据停留、回读、选词和答题情况提示帮助。<div><button class="on" @click="track(true)">开启记录</button><button @click="track(false)">暂不开启</button></div></div>
<div v-if="s.auto&&s.track&&difficulty.prompt&&!suppressed&&!mode" class="tip">
<b>需要换一种方式读吗？</b><small>{{difficulty.reasons.join(' · ')}}</small>
<small v-if="online">点击讲解将发送本段至 {{provider}} 并消耗个人额度。</small>
<button class="on" @click="suggest">{{online||notes?modes[best]:'本地拆句'}}</button>
<button @click="pauseHint">稍后提醒</button><button @click="dismiss">我在思考，本段不再提示</button></div>
<button v-if="part.hidden&&s.track&&s.auto&&!mode" @click="part.hidden=false;save()">恢复本段提示</button>
<div class="card" v-if="!mode"><b>{{word?'已选 · '+word:'换一种方式理解'}}</b><small>点击正文选段，或划选段内词语</small>
<small>关键词　{{keys.slice(0,4).join(' · ')}}</small>
<template v-if="!online&&notes">
<div class="grid"><button v-for="(m,i) in modes" :class="{on:best===i}" @click="demo(i)">{{m}}<span v-if="best===i"> ✦</span></button></div>
<small>✦ 个性推荐 · 本段提供预编讲解</small>
</template>
<template v-if="online">
<div class="grid"><button v-for="m in paperModes" @click="help(m)">{{m}}</button></div>
<button class="on full" @click="formula=word||part.text;panel='核对公式'">公式讲解</button>
<div class="grid"><button v-for="(m,i) in modes" :class="{on:mode===m}" @click="help(m)">{{m}}<span v-if="best===i"> ✦</span></button></div>
<button class="primary full" @click="help('理解自测')">理解自测 →</button>
<small>✦ 推荐方式 · 上方按钮将本段及选词发送至 {{provider}}，使用你的 API 额度。</small>
</template>
<button class="primary full" v-if="!online" @click="offline">离线关键词填空</button>
<button @click="reset();mode='本地拆句';result={body:part.text.replace(/([。；！？；，])/g,'$1\n')}">离线按标点拆句</button>
<button v-if="online" @click="disconnect">清除密钥并离线</button>
</div>
<div v-if="mode" class="card"><div class="row"><b>{{mode}}</b><button @click="reset">关闭</button></div>
<div v-if="loading">正在分析本段…</div>
<div v-if="result.warnings?.length" class="warn">请对照原文核实以下信息：{{result.warnings.join('、')}}</div>
<div class="body">{{result.body||result.question}}</div>
<button class="option" v-for="(o,i) in result.options" :class="{on:i===answer}" @click="respond(i)">{{o}}</button>
<div v-if="answer>=0">{{answer===result.answer?'回答正确':'再想一想'}} · {{result.reason}}</div>
<button class="on full" v-if="after>=0&&answer>=0&&answer!==result.answer" @click="retry">换成{{modes[best]}}{{online?'（调用 API）':''}}</button>
<button class="primary full" v-if="result.body&&modes.includes(mode)&&(online||followup)" @click="verify">{{online?'讲解后自测（调用 API）':'讲解后自测'}}</button>
<div v-if="result.body&&mode!=='本地拆句'"><small>{{online?'AI 生成，请以原文为准':'预编示例 · 离线讲解'}}</small><span v-if="rated">偏好已更新</span><template v-else-if="modes.includes(mode)"><button @click="rate(true)">有帮助</button><button @click="rate(false)">没帮助</button></template></div></div>
<div class="warn" v-if="msg">{{msg}}</div>
<small v-if="s.track">累计阅读 {{format(sum.t)}} · 回读 {{sum.r}} 次</small>
</template></section></div>
<div class="mask" v-show="panel" @click.self="panel=''"><div class="dialog"><div class="row"><h2>{{panel}}</h2><button @click="panel=''">✕</button></div>
<div v-if="ready && panel==='真懂了吗？'" class="exercise-selection"><small>选段 · 第 {{doc.at+1}} 段</small><div>{{part.text}}</div></div>
<ContrastCheck v-if="ready && panel==='真懂了吗？'" :key="s.current+':'+doc.at"
 :text="part.text" :online="online" :provider="provider" :generate="generateContrast"
 @locate="locate(doc.at,$event)"/>
<Paper v-if="paperLoaded" v-show="panel==='论文分析'" :key="[s.current,provider,model,level,online].join('|')" :texts="texts" :level="level" :provider="provider" :model="model" :online="online" :send="sendPaper" :visible="panel==='论文分析'" @locate="locate" @jump="jump"  @settings="panel='模型设置'"/>
<template v-if="panel==='导入文章'">
<small v-if="cloud">在线版的 PDF 提取和原页渲染会将文件发给本网站处理。TXT 和阅读档案保存在当前浏览器。</small>
<input type="file" accept=".txt,.pdf" :disabled="importing" @change="file">
<input v-model="title" placeholder="输入文章标题">
<textarea rows="9" v-model="raw" :readonly="!!preview||importing" placeholder="粘贴正文，按换行分段"></textarea>
<small v-if="preview">{{preview.pages}} 页 · {{preview.blocks.length}} 个文本块 · 原件随阅读档案保存在本机，清除档案时一同删除。双栏顺序和公式请对照原页。</small>
<small v-else>{{raw.length}} / 50000 字 · UTF-8 TXT 或文字型 PDF（≤ {{pdfLimit/1e6}} MB，≤ 100 页）</small>
<button class="primary" :disabled="importing||!raw.trim()||(!preview&&raw.length>50000)" @click="add">{{importing?'正在处理…':'开始阅读'}}</button>
<button v-if="preview" :disabled="importing" @click="preview=undefined;raw=title=''">取消 PDF</button>
</template>
<template v-if="panel==='阅读路径'">
<div class="levels"><button v-for="l in ['本科导读','研究生精读']" :class="{on:level===l}" @click="setLevel(l)">{{l}}</button></div>
<small>{{level==='本科导读'?'建议先看未确认的概念，再从研究背景读到方法与结论。':'先看摘要与结论，再回查结果和方法。仅预习标为需复习的概念。'}}</small>
<h3>概念预习 · {{review.length}}</h3>
<div class="preview">{{review.map(t=>t.name).join(' → ')||'当前无待预习概念，可直接阅读章节。'}}</div>
<details v-if="info.terms.length" open><summary>确认知识基础（跨文章保存）</summary>
<div class="term" v-for="t in info.terms" :key="t.name">
<div class="row"><b>{{t.name}}</b><button @click="jump(t.start)">原文第 {{t.start+1}} 段 ↗</button></div>
<small v-if="testing!==t.name||choice!==-1">{{t.tip}}</small>
<button v-if="checks[t.name]" class="on" @click="checkConcept(t.name)">{{testing===t.name?'收起题目':'测一测'}}</button>
<button :aria-pressed="s.knowledge[t.name]==='known'" @click="mark(t.name,'known')">已掌握</button>
<button :aria-pressed="s.knowledge[t.name]==='review'" @click="mark(t.name,'review')">需复习</button>
<div class="diagnostic" v-if="testing===t.name">
<div>{{checks[t.name].question}}</div>
<button class="option" v-for="(o,i) in checks[t.name].options" :class="{on:choice===i}" @click="grade(i)">{{o}}</button>
<small v-if="choice<0">答错会将该概念标为需复习，可手动修改。</small>
<div v-else>{{choice===checks[t.name].correct?'答对了，可自行标记已掌握。':'本题答错，已加入复习。'}}{{checks[t.name].reason}}</div>
</div>
</div>
<small>概念由本地词表匹配，掌握程度由你确认。再次点击取消标记。</small></details>
<h3>章节顺序</h3>
<button class="routeItem" v-for="(item,i) in chapters" :class="{on:item.start===chapter.start}" @click="jump(item.start)"><b>{{i+1}}　{{item.name}} · 第 {{item.start+1}} 段</b><small>{{item.tip}}</small></button>
</template>
<template v-if="panel==='核对公式'">
<small>请对照原页核实上下标、分数和变量，可补充符号定义。编辑仅用于本次讲解，不更改论文。</small>
<textarea rows="7" maxlength="1600" v-model="formula" aria-label="待讲解的公式"></textarea>
<small>仅将以上内容发送至 {{provider}}，消耗你的 API 额度。</small>
<button class="primary" :disabled="!formula.trim()||!online" @click="panel='';help('公式讲解',formula.trim())">确认并讲解</button>
</template>
<template v-if="panel==='模型设置'">
<small>仅用于当前页面。启用后，点击在线辅助才会发送当前段落与选词。费用由你的 API 账户承担。</small>
<label>服务商<select v-model="provider" @change="disconnect();model=presets[provider]"><option v-for="(_,name) in presets">{{name}}</option></select></label>
<label>模型名称<input v-model="model" maxlength="120" @input="online=false" placeholder="填写账户可用的模型 ID"></label>
<label>个人 API Key<input type="password" v-model="secret" autocomplete="off" @input="online=false" placeholder="请使用所选服务商的密钥"></label>
<small>请使用支持 JSON 输出的对话模型。密钥不写入阅读档案，刷新页面或返回离线即可清除。请勿发送未获授权的论文。</small>
<button class="primary" :disabled="!model.trim()||!secret.trim()" @click="connect">启用在线阅读</button>
<button @click="disconnect();panel=''">清除密钥并离线</button>
</template>
<template v-if="panel==='阅读设置'">
<label>字号 {{s.size}}<input type="range" min="15" max="30" v-model.number="s.size" @change="save"></label>
<label>行距 {{s.line}}<input type="range" min="1.5" max="2.6" step=".05" v-model.number="s.line" @change="save"></label>
<label><input type="checkbox" v-model="s.night" @change="save">夜间模式</label>
<label><input type="checkbox" :checked="s.track" @change="track(!s.track)">记录阅读行为与答题结果</label>
<label><input type="checkbox" v-model="s.auto" @change="save">主动提示阅读困难</label>
<small>文章、当前位置和主动反馈保存在本机。暂停记录后停止累计行为数据。每个浏览器档案单独保存。</small>
<button @click="wipe">清除本地档案</button></template>
<template v-if="panel==='个人画像'"><h3>{{s.speed}} 字符 / 分钟</h3><small>已根据 {{s.updates}} 段顺读记录调整基线。当前段预计 {{Math.round(expected(part.text,s.speed))}} 秒。</small><button class="on" @click="panel='校准';cal=0">校准阅读速度</button>
<h3>当前推荐 · {{modes[best]}}</h3>
<small>{{policyKey}} · 此情境下的主动评价</small>
<div v-for="(m,i) in modes" class="row">{{m}}<span>有帮助 {{s.policy[policyKey]?.[i].yes??0}}　没帮助 {{s.policy[policyKey]?.[i].no??0}}</span></div>
<small>同一情境积累两次评价后，按反馈概率抽样推荐。答错后暂时避开刚用过的方式。</small>
<h3>辅助偏好</h3><div class="row" v-for="(p,i) in s.prefs">{{modes[i]}}<span>有帮助 {{p.yes}}　没帮助 {{p.no}}</span></div><small>推荐综合选词、段落长度和主动反馈，反馈越多，参考价值越高。</small></template>
<template v-if="panel==='校准'"><div v-if="cal">{{calText}}</div><div v-else>点击开始后自然阅读短文，读完立即点击完成。短文测量只用于估计阅读速度。</div><button class="on" @click="calibrate();if(!cal)panel='个人画像'">{{cal?'完成阅读':'开始校准'}}</button></template>
<template v-if="panel==='阅读报告'"><h3>{{doc.title}}</h3>
<div class="stats"><div>阅读时长<b>{{format(sum.t)}}</b></div><div>回读次数<b>{{sum.r}}</b></div><div>讲解次数<b>{{sum.q}}</b></div><div>自测答对<b>{{sum.ok}} / {{sum.ok+sum.wrong}}</b></div></div>
<h3>讲解后自测</h3>
<small>单独列出讲解后的作答，不含离线填空。重复练习也计入，不能据此推断成绩提升。</small>
<div v-for="(m,i) in modes" class="row">{{m}}<span>答对 {{outcomes.filter(o=>o.strategy===i&&o.correct).length}} / {{outcomes.filter(o=>o.strategy===i).length}}</span></div>
<div v-for="o in outcomes.slice(-5)"><button @click="jump(o.at)">第 {{o.at+1}} 段 · {{o.source}}{{modes[o.strategy]}} · {{o.correct?'正确':'需复习'}} ↗</button></div>
<h3>段落困难热力图</h3><button v-for="(p,i) in doc.parts" :style="{background:p.t||p.q?'rgba(225,141,56,'+(.1+.8*assess(p,s.speed).score)+')':'var(--bg)'}" @click="panel='';focus(i,true)">{{i+1}}</button>
<small>颜色越深表示困难评分越高，灰色表示数据不足。点击编号回到原文。评分仅用于阅读提示。</small>
<div class="row" v-for="(p,i) in doc.parts">第 {{i+1}} 段 <span>{{format(p.t)}}　回读 {{p.r}}　选词 {{p.s}}　求助 {{p.q}}</span></div>
</template>
</div></div>
</div></template>

