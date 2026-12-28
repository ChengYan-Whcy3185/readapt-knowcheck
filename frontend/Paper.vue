<script setup lang="ts">
import {computed,ref,watch} from 'vue'
import {extracts,network,kinds,type Evidence} from './evidence'
const props=defineProps<{visible:boolean,texts:string[],provider:string,model:string,level:string,online:boolean,send:(data:string[])=>Promise<Evidence[]>}>()
const emit=defineEmits<{locate:[number,string],jump:[number],settings:[]}>()
const tab=ref('原文摘录'),items=ref<Evidence[]>([]),loading=ref(false),error=ref(''),agree=ref(false)
watch(()=>props.visible,()=>{agree.value=false})
const local=computed(()=>extracts(props.texts))
const shown=computed(()=>tab.value==='原文摘录'?local.value:items.value)
const size=computed(()=>props.texts.reduce((n,x)=>n+x.length,0))
async function run(){
 if(!agree.value||loading.value||!props.online)return
 loading.value=true;error.value='';agree.value=false
 try{items.value=await props.send(props.texts)}
 catch(e){error.value=e instanceof Error?e.message:'请求失败'}
 finally{loading.value=false}
}
const terms=computed(()=>network(props.texts))
const selected=ref(''),edge=ref(''),search=ref('')
const center=computed(()=>terms.value.find(t=>t.name===selected.value)||terms.value[0])
const nearby=computed(()=>{
 if(!center.value)return []
 const ids=new Set(center.value.ids)
 const other=terms.value.filter(t=>t!==center.value).map(t=>({name:t.name,ids:t.ids.filter(id=>ids.has(id))}))
  .filter(t=>t.ids.length).sort((a,b)=>b.ids.length-a.ids.length).slice(0,6)
 return other.map((t,i)=>({...t,x:240+157*Math.sin(i*2*Math.PI/other.length),y:129-95*Math.cos(i*2*Math.PI/other.length)}))
})
const pair=computed(()=>nearby.value.find(t=>t.name===edge.value)||nearby.value[0])
function choose(name:string){selected.value=name;edge.value='';search.value=''}
</script>
<template>
<div class="study">
<div class="levels"><button v-for="t in ['原文摘录','概念图','AI 精读']" :class="{on:tab===t}" @click="tab=t">{{t}}</button></div>
<template v-if="tab==='概念图'">
<small>选择中心词，查看与它同段出现的词。数字为共同出现的段落数，连线不表示因果或知识依赖。</small>
<input placeholder="查找中英文关键词" v-model="search">
<div class="strip"><button v-for="t in terms.filter(t=>t.name.includes(search.toLowerCase())).slice(0,12)" :class="{on:center?.name===t.name}" @click="choose(t.name)">{{t.name}}</button></div>
<svg v-if="pair" viewBox="0 0 480 258" aria-label="段落关键词共现图">
<line v-for="t in nearby" x1="240" y1="129" :x2="t.x" :y2="t.y" :stroke="t===pair?'#209475':'#96bdb1'" :stroke-width="t===pair?3:1.4"/>
<g v-for="t in nearby" :transform="'translate('+t.x+' '+t.y+')'" tabindex="0" role="button" @keydown.enter="edge=t.name" @click="edge=t.name">
<title>{{t.name}} · {{t.ids.length}} 段</title>
<rect x="-69" y="-18" width="138" height="36" rx="15" :fill="t===pair?'#b9e6d7':'#e4f1ec'"/>
<text>{{t.name.slice(0,11)}} · {{t.ids.length}}</text>
</g>
<rect x="168" y="108" width="144" height="42" rx="20" fill="#166c56"/><text x="240" y="129" style="fill:white">{{center.name.slice(0,15)}}</text>
</svg>
<template v-if="pair">
<div class="row"><b>{{center.name}} × {{pair.name}}</b><button class="on" @click="choose(pair.name)">设为中心</button></div>
<button class="routeItem" v-for="id in pair.ids.slice(0,12)" @click="emit('jump',id)"><b>第 {{id+1}} 段 ↗</b><small>{{texts[id]}}</small></button>
<small v-if="pair.ids.length>12">仅展示前 12 个共同段落</small>
</template>
<small v-else>当前关键词没有可展示的同段词，请切换关键词。</small>
</template>
<template v-else>
<small v-if="tab==='原文摘录'">从标题与句中线索筛选候选原句，点击段号核对上下文。缺项不代表作者没有讨论。</small>
<template v-else>
<button class="on" v-if="!online" @click="emit('settings')">配置个人 API</button>
<template v-else>
<small>{{level}} · {{provider}} / {{model}} · {{texts.length}} 段，共 {{size}} 字符</small>
<small v-if="texts.length>600||size>50000">超出单次分析限制，请导入 600 段、50000 字符以内的节选。</small>
<template v-else>
<label><input type="checkbox" v-model="agree" :disabled="loading"> 我同意将本文全部段落发送至 {{provider}}，使用个人 API 额度。</label>
<button class="primary" :disabled="!agree||loading" @click="run">{{loading?'正在核对原文…':'发送全文并分析'}}</button>
</template>
<div class="warn" v-if="error">{{error}}</div>
<small v-if="items.length">引文已逐字匹配。请核实模型解读是否得到原文支持。</small>
</template>
</template>
<template v-if="shown.length||tab==='原文摘录'">
<div class="extract" v-for="kind in kinds">
<b>{{kind}}</b>
<template v-for="item in shown.filter(x=>x.kind===kind)">
<button class="on" @click="emit('locate',item.paragraph-1,item.quote)">第 {{item.paragraph}} 段 ↗</button>
<div v-if="item.summary">{{item.summary}}</div><blockquote>{{item.quote}}</blockquote>
</template>
<small v-if="!shown.some(x=>x.kind===kind)">暂无可定位的原文</small>
</div>
</template>
</template>
</div>
</template>
<style scoped>
.study{overflow-wrap:anywhere}
.study .levels,.study small{margin:12px 0}
.study input:not([type]){width:100%}
.extract{border-top:1px solid var(--edge);padding:12px 0}
.extract button{margin-left:12px}
blockquote{margin:10px 0 0;padding:8px 14px;border-left:3px solid #62ab97;background:var(--bg)}
svg{width:100%;background:var(--bg);border-radius:14px}
g{cursor:pointer}
text{fill:#164835;text-anchor:middle;dominant-baseline:middle;font-size:14px}
</style>
