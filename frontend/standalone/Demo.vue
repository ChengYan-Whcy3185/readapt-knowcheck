<script setup>
import {computed, ref, nextTick} from 'vue'
import Quiz from '../ContrastCheck.vue'
import PassagePicker from '../PassagePicker.vue'
import {segment, paper} from '../reader'
import {rankPassages} from '../practice'
import prompt1 from '../../docs/KnowCheck-evaluation/S1-prompt.txt?raw'
import prompt2 from '../../docs/KnowCheck-evaluation/S2-prompt.txt?raw'
import raw1 from '../../docs/KnowCheck-evaluation/S1-response.json?raw'
import raw2 from '../../docs/KnowCheck-evaluation/S2-response.json?raw'
import {validateContrast,exampleContrast} from '../contrast'
import store from '../../docs/KnowCheck-generated-example.json'
import cases from '../../docs/KnowCheck-fresh-cases.json'
import s1 from '../../docs/KnowCheck-evaluation/S1-response.json'
import s2 from '../../docs/KnowCheck-evaluation/S2-response.json'
const examples=[
 {title:'门店排队记录', text:store.quote, quiz:store, type:'模拟材料'},
 ...cases.map((item,i)=>({...item,prompt:[prompt1,prompt2][i],raw:[raw1,raw2][i],quiz:[s1,s2][i],type:'公开资料改述 · '+item.id}))
]
const current=ref(0), draft=ref(''), active=ref(false), quote=ref(''), quiz=ref(null), source=ref(null)
const selected=computed(()=>examples[current.value])
const at=ref(0)
const paragraphs=computed(()=>segment(draft.value).filter(Boolean))
const text=computed(()=>selected.value?.text ?? paragraphs.value[at.value] ?? '')
const preset=computed(()=>selected.value?.quiz ?? (paper.parts.some(p=>p.text===text.value) ? exampleContrast(text.value) : undefined))
function fill(value){
 draft.value=value
 at.value=rankPassages(paragraphs.value)[0]?.index ?? 0
}
function loadPaper(){
 reset(3)
 fill(paper.parts.map(p=>p.text).join('\n'))
}
const startAt=computed(()=>quote.value ? text.value.indexOf(quote.value) : -1)
function reset(n=current.value) {current.value=n;active.value=false;quote.value=''}
async function begin(){
 active.value=true
 await nextTick()
 if(preset.value) {
   quiz.value.start(validateContrast(preset.value,text.value),'预生成题组 · 离线练习')
   if (window.innerWidth<=760) document.querySelector('section')?.scrollIntoView({block:'start'})
 }
 else document.getElementById('contrast-task')?.focus()
}
async function locate(value) {
 if(!value) return reset()
 quote.value=value
 await nextTick()
 source.value?.focus({preventScroll:true})
 source.value?.querySelector('mark')?.scrollIntoView({block:'center',behavior:'smooth'})
}
</script>
<template>
<header><b>KnowCheck</b><span>独立演示</span><a href="https://readapt-knowcheck.vercel.app/" target="_blank" rel="noopener">线上基础版 ↗</a></header>
<main>
<h1>真懂了吗？</h1>
<p class="intro">如果只改一个条件，论文的结论还能成立吗？</p>
<div class="layout">
<aside ref="source" tabindex="-1">
<template v-if="!active">
<label for="sample">选择阅读材料</label>
<select id="sample" :value="current" @change="reset(Number($event.target.value))">
<option v-for="(ex,i) in examples" :key="i" :value="i">{{ex.title}}</option>
<option value="3">粘贴文章并选段</option>
</select>
<button class="load" @click="loadPaper">试试多段论文推荐</button>
</template>
<template v-else><small>原文</small><h2>{{selected?.title || '自选段落'}}</h2></template>
<template v-if="!selected&&!active">
<textarea rows="5" placeholder="粘贴论文，按换行分段" aria-label="自选段落" :value="draft" @input="fill($event.target.value)"></textarea>
<PassagePicker :texts="paragraphs" :at="at" @pick="at=$event"/>
<label v-if="paragraphs.length>1">当前选段
<select v-model.number="at"><option v-for="(p,i) in paragraphs" :key="i" :value="i">第 {{i+1}} 段 · {{p.slice(0,12)}}</option></select>
</label>
<div v-if="paragraphs.length>1" class="selection">{{text}}</div>
</template>
<p class="excerpt" v-else-if="startAt>=0">{{text.slice(0,startAt)}}<mark>{{quote}}</mark>{{text.slice(startAt+quote.length)}}</p>
<p class="excerpt" v-else>{{text}}</p>
<small v-if="selected">{{selected.type}} <a v-if="selected.source" :href="selected.source" target="_blank" rel="noopener">查看来源 ↗</a></small>
<button v-if="active" class="back" @click="reset()">重新选段</button>
</aside>
<section v-if="!active">
<h2>{{preset?'先读原文，再试三道题':'用 Codex 生成新题'}}</h2>
<template v-if="preset">
<ol><li><b>独立判断两次</b><br>每次选择答案和把握程度，两题答完再看解析。</li>
<li><b>核对原文</b><br>比较两处高亮条件，找出判断依据。</li>
<li><b>换个场景复测</b><br>提交后查看本轮诊断、原文依据和 AI 出题记录。</li></ol>
</template>
<p v-else>可按推荐或手动选段。复制选段的出题任务发给 Codex，再导入返回的 JSON。请仅分享有权发送的文字。</p>
<button class="primary" @click="begin" :disabled="!text">{{preset?'开始练习':'准备出题任务'}}</button>
<small>{{preset?'使用已保存的题组，可断网体验，无需登录或密钥。':'本页不会自动发送材料。使用 Codex 对话需要联网。'}}</small>
</section>
<section v-else><Quiz ref="quiz" standalone :prompt="selected?.prompt" :raw="selected?.raw" @restart="reset()" :text="text" :online="false" provider="" :generate="async()=>{}" @locate="locate"/></section>
</div>
<footer>本次练习仅保留在当前页面。本地完整版支持导入 PDF。<a href="https://github.com/ChengYan-Whcy3185/readapt-knowcheck" target="_blank" rel="noopener">GitHub 源码 ↗</a></footer>
</main>
</template>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f7f4;color:#192f2a;font:16px/1.7 system-ui,'Microsoft YaHei',sans-serif;--green:#126250;--edge:#cddbd5}
header,main{max-width:1090px;margin:auto;padding:0 26px}header{display:flex;align-items:center;gap:16px;padding-block:21px;border-bottom:1px solid var(--edge);font-size:14px}header b{font-size:21px;letter-spacing:-.6px}header a{margin-left:auto}a{color:var(--green);text-underline-offset:4px}h1{font-size:clamp(32px,4vw,46px);margin:32px 0 0;letter-spacing:-1px}.intro{margin:0 0 25px;font-size:18px}
.layout{display:grid;grid-template-columns:36% 1fr;align-items:start;gap:24px}aside,section{border:1px solid var(--edge);border-radius:16px;padding:26px;background:white;min-width:0}aside{background:#e9f1eb}aside:focus,h3:focus{outline:none}.excerpt{white-space:pre-wrap;overflow-wrap:anywhere;font:19px/1.95 Georgia,SimSun,serif}.back{display:block;margin-top:18px}
select,textarea,button{color:inherit;background:white;border:1px solid #aabeb4;border-radius:8px;padding:9px 13px;font:inherit}select,textarea{width:100%;margin-top:10px}button{cursor:pointer;margin:5px 8px 4px 0;font-weight:600}.primary,.on{color:white;background:var(--green);border-color:var(--green)}button:disabled{opacity:.45;cursor:default}button:hover:enabled{box-shadow:0 0 0 2px #99bdb1}
h2,h3{font-size:21px;margin:0}ol{padding-left:22px}li{padding:4px 0 9px}small,footer{display:block;color:#4a655c;font-size:14px;margin-top:10px}footer{padding:12px 0 30px}.preview{padding:14px;border-radius:9px;background:#eef5f1}.warn{color:#953b11}mark{background:#ffe3a5;color:#402f0a}input{accent-color:var(--green);max-width:100%}.answer-choice{cursor:pointer}.answer-choice:has(:checked){color:var(--green);font-weight:bold}.load{font-size:14px;margin-top:12px}.selection{padding:10px;font-size:14px;overflow-wrap:anywhere;background:#fff;border-radius:6px;margin-top:6px}fieldset{min-width:0}legend{font-size:14px}
@media(max-width:760px){.layout{grid-template-columns:1fr;gap:14px}main,header{padding-inline:15px}header{gap:9px}aside,section{padding:18px}h1{margin-top:14px}.excerpt{font-size:17px}.intro{font-size:16px}}
</style>
