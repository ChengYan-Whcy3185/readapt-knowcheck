<script setup lang="ts">
import {computed} from 'vue'
import {rankPassages} from './practice'
const props=defineProps<{texts:string[], at:number, compact?:boolean}>()
defineEmits<{pick:[index:number]}>()
const suggestions=computed(()=>rankPassages(props.texts))
</script>
<template>
<details v-if="texts.length>1" class="picks" :open="!compact">
  <summary>推荐练习段落 · {{suggestions.length}} 处</summary>
  <small v-if="suggestions.length">按分组、样本与结果线索在本机筛选，最多推荐三段。点击选段，不会自动发送。</small>
  <small v-else>未找到明确的分组或样本线索。可手动选段，或补充研究方法与结果。</small>
  <button type="button" v-for="item in suggestions" :key="item.index" :aria-pressed="item.index===at" @click="$emit('pick',item.index)">
    <b>第 {{item.index+1}} 段 · {{item.reason}}</b>
    <span>{{item.preview}}</span>
  </button>
</details>
</template>
<style scoped>
.picks{border-block:1px solid var(--edge);padding:.65rem 0;margin:.25rem 0;min-width:0}
.picks summary{font-weight:600;cursor:pointer}
.picks button{display:block;width:100%;text-align:left;margin:.55rem 0 0;padding:.65rem;line-height:1.5;white-space:normal;overflow-wrap:anywhere;border:1px solid var(--edge);font-size:14px;color:inherit;background:transparent}
.picks button[aria-pressed=true]{border-color:var(--green);box-shadow:inset 3px 0 var(--green)}
.picks span{display:block;font-weight:400;margin-top:4px;font-size:13px}
</style>
