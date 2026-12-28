<script setup lang="ts">
import {ref,computed,watch,nextTick} from 'vue'
import type {Original} from './pdf'
import {cloud, renderOriginal} from './browserStorage'
const props=defineProps<{pdf:Original,uid:string,at:number}>()
const emit=defineEmits<{turn:[number],pick:[number]}>()
const zoom=ref(100),failed=ref(false),busy=ref(true)
const canvas=ref<HTMLElement>()
const cloudSource=ref('')
const imageSource=computed(()=>cloud?cloudSource.value:'/api/original/'+props.uid+'/'+props.pdf.id+'/'+props.pdf.page)
const groups=computed(()=>{
 const regions=new Map<string,{index:number,box:number[]}>()
 props.pdf.regions.forEach((r,index)=>{
  if(r.page!==props.pdf.page)return
  const key=r.box.join(',')
  if(index===props.at||!regions.has(key))regions.set(key,{index,box:r.box})
 })
 return [...regions.values()]
})
function move(n:number){
 if(Number.isInteger(n)&&n>=1&&n<=props.pdf.pages)emit('turn',n)
}
function fit(){
 const r=props.pdf.regions[props.at]
 if(r.page!==props.pdf.page)return
 zoom.value=Math.min(250,Math.max(100,Math.floor(90/r.box[2])))
 reveal()
}
function reveal(){
 if(!busy.value)nextTick(()=>canvas.value?.querySelector('.selected')?.scrollIntoView({block:'center',inline:'nearest'}))
}
watch(()=>props.pdf.page,()=>{busy.value=true;failed.value=false})
if(cloud){
 watch(()=>props.pdf.page,async(page,_last,onCleanup)=>{
  const request=new AbortController()
  let image=''
  cloudSource.value=''
  onCleanup(()=>{
   request.abort()
   if(image)URL.revokeObjectURL(image)
  })
  try{
   const blob=await renderOriginal(props.uid,props.pdf.id,page,request.signal)
   if(request.signal.aborted)return
   image=URL.createObjectURL(blob)
   cloudSource.value=image
  }catch{
   if(!request.signal.aborted){failed.value=true;busy.value=false}
  }
 },{immediate:true})
}
watch(()=>props.at,reveal)
watch(zoom,reveal)
function loaded(){
 busy.value=false
 if(canvas.value)canvas.value.scrollTop=0
 reveal()
}
</script>
<template>
<div class="pdfbar">
<button :disabled="pdf.page===1" @click="move(pdf.page-1)">上一页</button>
<label><input aria-label="页码" type="number" min="1" :max="pdf.pages" :value="pdf.page" @change="move(Number(($event.target as HTMLInputElement).value));($event.target as HTMLInputElement).value=String(pdf.page)"> / {{pdf.pages}}</label>
<button :disabled="pdf.page===pdf.pages" @click="move(pdf.page+1)">下一页</button>
<button aria-label="缩小" :disabled="zoom<=75" @click="zoom=Math.max(75,zoom-25)">−</button>
<button @click="zoom=100">{{zoom}}%</button>
<button aria-label="放大" :disabled="zoom>=250" @click="zoom=Math.min(250,zoom+25)">＋</button>
<button class="on" :disabled="pdf.regions[at].page!==pdf.page" @click="fit">适应选段</button>
</div>
<div class="viewer" ref="canvas">
<div v-if="failed" class="warn">原页加载失败，请切换到文本阅读。</div>
<small v-else-if="busy">正在加载第 {{pdf.page}} 页…</small>
<div class="sheet" :style="{width:zoom+'%'}">
<img v-if="imageSource" :key="pdf.page" :src="imageSource" :alt="'第 '+pdf.page+' 页'" @load="loaded" @error="failed=true;busy=false">
<template v-if="!failed&&!busy">
<button v-for="{index,box} in groups" :key="index" :id="'p'+index" :class="{selected:index===at}" :aria-label="'选择第 '+(index+1)+' 段'" :style="{left:box[0]*100+'%',top:box[1]*100+'%',width:box[2]*100+'%',height:box[3]*100+'%'}" @click="emit('pick',index)"></button>
</template>
</div></div>
</template>
<style scoped>
.pdfbar{display:flex;align-items:center;justify-content:center;flex-wrap:wrap;margin-bottom:6px;gap:3px;font-size:14px}
.pdfbar label{width:auto;margin:0}
input{width:56px;border:1px solid var(--edge);background:var(--bg);border-radius:6px;padding:3px;text-align:center}
.viewer{flex:1;min-height:0;overflow:auto;background:var(--bg);padding:12px}
.sheet{position:relative;margin:auto;box-shadow:0 2px 10px #11281824}
.sheet img{display:block;width:100%}
.sheet button{position:absolute;padding:0;border-radius:2px}
.sheet button:hover,.sheet button.selected{outline:1px solid #12806c;background:#1cbd9530}
@media(max-width:720px){.pdfbar button{padding:3px 6px}.viewer{padding:4px}}
</style>
