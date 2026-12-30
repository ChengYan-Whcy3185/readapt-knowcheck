<script setup lang="ts">
import {computed} from 'vue'
import {codexTask, type ContrastQuiz} from './contrast'
import {type Attempt, diagnose} from './practice'
import instructions from './contrast-instructions.txt?raw'
const props=defineProps<{quiz:ContrastQuiz, responses:Attempt[], text:string, source:string, prompt?:string, raw?:string}>()
const report=computed(()=>diagnose(props.quiz,props.responses))
const guide=computed(()=>props.prompt || (props.source==='API 生成题组' ? instructions : codexTask(props.text)))
const guideName=computed(()=>props.prompt?'保存的原始任务':props.source==='API 生成题组'?'API 出题指令':'当前选段的 Codex 任务模板')
</script>
<template>
<div class="review">
<div class="summary">
  <h4>本轮理解诊断</h4>
  <div class="numbers">答对 {{report.correct}} 题　高把握错误 {{report.alerts}} 题　跳过 {{report.skipped}} 题</div>
  <div class="line" v-for="r in report.rows" :key="r.name" :class="{warn:r.alert}">
    <b>{{r.name}}</b><span>{{r.result}}</span><span>{{r.confidence}}</span>
  </div>
  <p>{{report.advice}}</p>
  <small>仅依据本轮作答给出复习建议。跳过不计错，结果不代表长期掌握程度。</small>
</div>
<details class="trace">
  <summary>查看 AI 出题记录</summary>
  <small>{{source}} · {{source==='API 生成题组'?'本次模型返回':source==='Codex 导入题组'?'用户导入，来源未经核验':'预先保存，本轮未调用模型'}}</small>
  <h4>1　从原文中找条件</h4>
  <div>{{quiz.concept}}</div>
  <blockquote>{{quiz.quote}}</blockquote>
  <h4>2　保持题干，只换一处</h4>
  <div>{{quiz.scenario}}</div>
  <p><strong>原条件</strong>　{{quiz.conditions[0]}}<br><strong>假设条件</strong>　{{quiz.conditions[1]}}</p>
  <h4>3　检查题组，再换场景</h4>
  <div>已核对连续引文、原条件、唯一替换位、选项与答案索引。答案和题意仍需人工核对。</div>
  <p>迁移情境　{{quiz.transfer.scenario}}</p>
  <details><summary>{{guideName}}</summary><pre>{{guide}}</pre></details>
  <details><summary>{{raw?'原始题组 JSON':'校验后的题组 JSON'}}</summary><pre>{{raw || JSON.stringify(quiz,null,2)}}</pre></details>
</details>
</div>
</template>
<style scoped>
.review{margin:1rem 0;line-height:1.6;overflow-wrap:anywhere}
.summary{padding:1rem;border:1px solid var(--edge);border-radius:12px}
.review h4{margin:.8rem 0 .35rem;font-size:1rem}
.summary h4{margin:0}
.numbers{font-size:.88rem;margin:.25rem 0 .65rem}
.line{display:grid;grid-template-columns:1.2fr .8fr 1fr;border-top:1px solid var(--edge);padding:.32rem 0;font-size:.9rem}
.line span:last-child{text-align:right}
.summary p{margin:.55rem 0}
.trace{margin-top:.75rem;border-block:1px solid var(--edge);font-size:.93rem}
summary{padding:.55rem 0;cursor:pointer;font-weight:600}
pre{white-space:pre-wrap;font-size:.83rem;max-height:18rem;overflow:auto;overflow-wrap:anywhere}
blockquote{margin:.45rem 0;padding:.35rem .75rem;border-left:3px solid var(--green)}
</style>
