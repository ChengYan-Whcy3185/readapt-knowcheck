<script setup lang="ts">
import {computed, nextTick, onBeforeUnmount, ref} from 'vue'
import PracticeReview from './PracticeReview.vue'
import {codexTask, conditionSlot, exampleContrast, parseContrast, validateContrast, type ContrastQuiz, type ContrastResult} from './contrast'

const props = defineProps<{
  text: string
  standalone?: boolean
  prompt?: string
  raw?: string
  online: boolean
  provider: string
  generate: (text: string, signal: AbortSignal) => Promise<unknown>
}>()
const emit = defineEmits<{locate: [quote: string], restart: []}>()
const method = ref<'codex' | 'api'>('codex')
const pending = ref(false)
const message = ref('')
const error = ref('')
const taskField = ref<HTMLTextAreaElement>()
const heading = ref<HTMLElement>()
const pasted = ref('')
const quiz = ref<ContrastQuiz>()
const source = ref('')
const step = ref(0)
const choice = ref<number>()
const confidence = ref('')
type Response = {choice: number, confidence: string} | null
const responses = ref<Response[]>([])
const disputed = ref(false)
const task = computed(() => codexTask(props.text))
const example = computed(() => exampleContrast(props.text))
const labels = ['猜的', '有点把握', '很有把握']
const highConfidenceError = computed(() => responses.value.slice(0, 2).some((response, index) =>
  response?.confidence === labels[2] && response.choice !== quiz.value?.answers[index]))
const question = computed(() => {
  if (!quiz.value) return
  if (step.value === 3) return quiz.value.transfer
  if (step.value >= 2) return
  return {
    scenario: quiz.value.scenario.replace(conditionSlot, () => quiz.value!.conditions[step.value]),
    question: quiz.value.question,
    options: quiz.value.options,
  }
})

const lifetime = new AbortController()
onBeforeUnmount(() => lifetime.abort())

function goTo(stepNumber: number) {
  choice.value = undefined
  confidence.value = ''
  step.value = stepNumber
  nextTick(() => {
    heading.value?.focus({preventScroll: true})
    heading.value?.scrollIntoView({block: 'nearest'})
  })
}

function selectMethod(value: 'codex' | 'api') {
  method.value = value
  error.value = message.value = ''
}

async function copyTask() {
  error.value = message.value = ''
  try {
    await navigator.clipboard.writeText(task.value)
    message.value = '已复制。把任务发给 Codex，回来导入生成结果。'
  } catch {
    taskField.value?.focus()
    taskField.value?.select()
    message.value = '已选中任务，可按 Ctrl+C 或 ⌘C 复制。'
  }
}

function start(result: ContrastResult, origin: string) {
  error.value = message.value = ''
  if (result.status === 'insufficient') {
    message.value = '本段暂不适合出题。' + result.reason
    return
  }
  quiz.value = result
  source.value = origin
  responses.value = []
  disputed.value = false
  goTo(0)
}

function importText(raw: string) {
  message.value = ''
  try {
    start(parseContrast(raw, props.text), 'Codex 导入题组')
  } catch (failure) {
    error.value = failure instanceof Error ? failure.message : '无法导入题组。'
  }
}

async function importFile(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  error.value = message.value = ''
  if (file.size > 32_768) {
    error.value = '题组 JSON 文件不能超过 32 KB。'
    return
  }
  pending.value = true
  try {
    const raw = await file.text()
    if (!lifetime.signal.aborted) importText(raw)
  } catch {
    error.value = '无法读取该文件，请试试粘贴 JSON。'
  } finally {
    pending.value = false
  }
}

async function generate() {
  if (pending.value) return
  error.value = message.value = ''
  pending.value = true
  try {
    const result = await props.generate(props.text, lifetime.signal)
    if (!lifetime.signal.aborted) start(validateContrast(result, props.text), 'API 生成题组')
  } catch (failure) {
    if (!lifetime.signal.aborted) error.value = failure instanceof Error ? failure.message : '生成失败。'
  } finally {
    pending.value = false
  }
}

function submit(skip = false) {
  const index = step.value
  if (index !== 0 && index !== 1 && index !== 3) return
  if (!skip && (choice.value === undefined || !confidence.value)) return
  responses.value.push(skip ? null : {choice: choice.value!, confidence: confidence.value})
  goTo(index + 1)
}

function outcome(index: number, correctAnswer: number) {
  const response = responses.value[index]
  if (!response) return '已跳过'
  return `${response.choice === correctAnswer ? '答对' : '答错'} · ${response.confidence}`
}

defineExpose({start})
function restart() {
  if (props.standalone) return emit('restart')
  quiz.value = undefined
  pasted.value = ''
  error.value = message.value = ''
  responses.value = []
  disputed.value = false
  goTo(0)
}

function dispute() {
  disputed.value = true
  nextTick(() => heading.value?.focus())
}
</script>

<template>
  <div class="contrast-check" style="overflow-wrap:anywhere">
    <template v-if="!quiz">
      <p>比较两个只改变一项条件的案例，看看你能否判断论文结论的适用范围。</p>
      <div v-if="!standalone" class="methods">
        <button :class="{on:method==='codex'}" :aria-pressed="method==='codex'" :disabled="pending" @click="selectMethod('codex')">交给 Codex 生成</button>
        <button :class="{on:method==='api'}" :aria-pressed="method==='api'" :disabled="pending" @click="selectMethod('api')">使用模型 API</button>
      </div>
      <template v-if="method==='codex'">
        <label for="contrast-task">1. 复制任务并发给当前 Codex 对话</label>
        <textarea id="contrast-task" ref="taskField" rows="5" :value="task" readonly />
        <small>任务包含当前段落。只发送你有权分享的内容。</small>
        <button class="on" @click="copyTask">复制 Codex 任务</button>
        <label for="contrast-import">2. 导入题组文件或粘贴 JSON</label>
        <input id="contrast-import" type="file" accept=".json,application/json" :disabled="pending" @change="importFile">
        <textarea v-model="pasted" aria-label="粘贴题组 JSON" rows="3" maxlength="32768" placeholder="粘贴题组 JSON" />
        <button class="primary" :disabled="pending||!pasted.trim()" @click="importText(pasted)">导入粘贴的题组</button>
      </template>
      <template v-else>
        <p v-if="!online">在阅读页的「模型设置」启用在线阅读后，可使用个人 API 生成题组。</p>
        <template v-else>
          <blockquote>{{ text }}</blockquote>
          <small>确认后向 {{ provider }} 发送上面这段文字，并使用你的 API 额度。</small>
          <button class="primary" :disabled="pending" @click="generate">{{ pending ? '正在生成…' : '发送选段并生成' }}</button>
        </template>
      </template>
      <button v-if="example" class="on" :disabled="pending" @click="start(validateContrast(example, text), '已审核的离线示例')">体验离线示例</button>
      <p v-if="message" role="status">{{ message }}</p>
      <p class="warn" v-if="error" role="alert">{{ error }}</p>
    </template>
    <template v-else-if="disputed">
      <h3 ref="heading" tabindex="-1">本轮已标记为待核对</h3>
      <p>请参考原文核对题意和答案。本轮结果不用于判断理解情况。</p>
      <button class="on" @click="emit('locate', quiz.quote)">返回原文</button>
      <button @click="restart">换一套题</button>
    </template>
    <template v-else-if="question">
      <h3 ref="heading" tabindex="-1">{{ step === 3 ? '换个场景 · 迁移复测' : `对照判断 · ${step + 1} / 2` }}</h3>
      <div class="preview">{{ question.scenario }}</div>
      <div class="question">{{ question.question }}</div>
      <fieldset>
        <legend>选择答案</legend>
        <label class="answer-choice" v-for="(option, index) in question.options" :key="index">
          <input type="radio" name="contrast-answer" v-model="choice" :value="index"> {{ option }}
        </label>
      </fieldset>
      <fieldset>
        <legend>你有多大把握？</legend>
        <label class="answer-choice" v-for="label in labels" :key="label">
          <input type="radio" name="contrast-confidence" v-model="confidence" :value="label"> {{ label }}
        </label>
      </fieldset>
      <button class="primary" :disabled="choice===undefined||!confidence" @click="submit()">提交判断</button>
      <button @click="submit(true)">跳过这题</button>
      <small>{{ source }}<template v-if="step < 2"> · 两题提交后显示对照结果</template></small>
    </template>
    <template v-else-if="step===2">
      <h3 ref="heading" tabindex="-1">{{ quiz.concept }}</h3>
      <p v-if="highConfidenceError" class="warn">有一道你很有把握的题答错了。先核对变动的条件。</p>
      <div class="case-pair">
        <div class="preview" v-for="(condition, index) in quiz.conditions" :key="condition">
          <b>{{ index===0 ? '原始条件' : '假设条件' }}</b>
          <div>{{ quiz.scenario.split(conditionSlot)[0] }}<mark>{{ condition }}</mark>{{ quiz.scenario.split(conditionSlot)[1] }}</div>
          <small>{{ outcome(index, quiz.answers[index]) }}</small>
          <div v-if="responses[index]">你的判断 · {{ quiz.options[responses[index]!.choice] }}</div>
          <div>参考判断 · {{ quiz.options[quiz.answers[index]] }}</div>
        </div>
      </div>
      <p>{{ quiz.explanation }}</p>
      <blockquote>{{ quiz.quote }}</blockquote>
      <button class="primary" @click="goTo(3)">做一道新场景题</button>
      <button class="on" @click="emit('locate', quiz.quote)">返回原文并高亮</button>
      <button @click="dispute">题目有疑问</button>
    </template>
    <template v-else>
      <h3 ref="heading" tabindex="-1">复测结果</h3>
      <p>{{ outcome(2, quiz.transfer.answer) }}</p>
      <div v-if="responses[2]">你的判断 · {{ quiz.transfer.options[responses[2].choice] }}</div>
      <div>参考判断 · {{ quiz.transfer.options[quiz.transfer.answer] }}</div>
      <p>{{ quiz.transfer.explanation }}</p>
      <PracticeReview :quiz="quiz" :responses="responses" :source="source" :text="text" :prompt="prompt" :raw="raw"/>
      <button class="on" @click="emit('locate', quiz.quote)">返回原文并高亮</button>
      <button @click="dispute">题目有疑问</button>
      <button @click="restart">换一套题</button>
    </template>
  </div>
</template>

<style scoped>
.contrast-check p,.contrast-check h3{margin:.55rem 0}
.contrast-check textarea,.contrast-check>label{display:block;width:100%;margin:.6rem 0 .3rem}
.contrast-check textarea{resize:vertical}
.contrast-check .methods{display:flex;gap:.4rem;flex-wrap:wrap}
.contrast-check fieldset{border:1px solid var(--edge);border-radius:10px;margin:.65rem 0;padding:.35rem .7rem}
.contrast-check .answer-choice{display:flex;align-items:baseline;gap:.5rem;padding:.3rem 0}
.contrast-check .question{font-weight:600;margin-top:.75rem}
.contrast-check blockquote{margin:.75rem 0;padding:.5rem .75rem;border-left:3px solid var(--green);overflow-wrap:anywhere}
.case-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.7rem}
.case-pair .preview{margin:0;overflow-wrap:anywhere}
@media(max-width:600px){.case-pair{grid-template-columns:1fr}}
</style>
