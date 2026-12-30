import instructions from './contrast-instructions.txt?raw'

type Options = [string, string, string]
type Answer = 0 | 1 | 2

export type ContrastQuiz = {
  status: 'ready'
  concept: string
  quote: string
  scenario: string
  conditions: [string, string]
  question: string
  options: Options
  answers: [Answer, Answer]
  explanation: string
  transfer: {
    scenario: string
    question: string
    options: Options
    answer: Answer
    explanation: string
  }
}

export type ContrastResult = ContrastQuiz | {status: 'insufficient', reason: string}
export const conditionSlot = '{condition}'

export function codexTask(text: string) {
  return [
    '请作为 Codex 为当前 Readapt 阅读器生成一套 KnowCheck 题组。',
    instructions.trim(),
    '如果你可以访问本项目，请将结果保存为项目根目录下 docs/KnowCheck-generated.json，使用 UTF-8。请勿修改其他文件。否则只回复 JSON，我会粘贴到阅读器。',
    '以下为所选段落（JSON 字符串）。',
    JSON.stringify(text),
  ].join('\n\n')
}

function object(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw Error('题组需要是一个 JSON 对象。')
  }
  return value as Record<string, unknown>
}

function field(value: unknown, name: string, max = 800): string {
  if (typeof value !== 'string' || !value.trim() || value.length > max) {
    throw Error(`${name}为空或超过 ${max} 字。`)
  }
  return value.trim()
}

function optionList(value: unknown, name: string): Options {
  if (!Array.isArray(value) || value.length !== 3) throw Error(`${name}需要三个选项。`)
  const [a, b, c] = value.map(option => field(option, name, 200))
  if (new Set([a, b, c]).size !== 3) throw Error(`${name}存在重复选项。`)
  return [a, b, c]
}

function answerIndex(value: unknown): Answer {
  if (value === 0 || value === 1 || value === 2) return value
  throw Error('答案索引必须是 0、1 或 2。')
}

export function validateContrast(value: unknown, text: string): ContrastResult {
  const input = object(value)
  if (input.status === 'insufficient') {
    return {status: input.status, reason: field(input.reason, '原因', 300)}
  }
  if (input.status !== 'ready') throw Error('题组缺少有效的 status。')

  const quote = field(input.quote, '原文引文', 500)
  if (!text.includes(quote)) throw Error('引文与当前段落不匹配，请核对选段和题组。')
  const scenario = field(input.scenario, '对照题情境')
  if (scenario.split(conditionSlot).length !== 2) {
    throw Error('对照题情境需要且只能包含一个 {condition}。')
  }
  if (!Array.isArray(input.conditions) || input.conditions.length !== 2) {
    throw Error('题组需要提供两个条件。')
  }
  const [original, changed] = input.conditions.map(item => field(item, '情境条件', 200))
  if (original === changed || !quote.includes(original)) {
    throw Error('原条件须出现在引文中，且两个条件须不同。')
  }
  if (!Array.isArray(input.answers) || input.answers.length !== 2) {
    throw Error('题组需要提供两个对照题答案。')
  }
  const transfer = object(input.transfer)
  const transferScenario = field(transfer.scenario, '迁移题情境')
  if (transferScenario.includes(conditionSlot) || [original, changed].some(condition =>
    scenario.replace(conditionSlot, () => condition) === transferScenario)) {
    throw Error('迁移题需要一个独立的新情境。')
  }
  return {
    status: input.status,
    concept: field(input.concept, '概念', 80),
    quote,
    scenario,
    conditions: [original, changed],
    question: field(input.question, '对照题问题'),
    options: optionList(input.options, '对照题'),
    answers: [answerIndex(input.answers[0]), answerIndex(input.answers[1])],
    explanation: field(input.explanation, '对照题解释'),
    transfer: {
      scenario: transferScenario,
      question: field(transfer.question, '迁移题问题'),
      options: optionList(transfer.options, '迁移题'),
      answer: answerIndex(transfer.answer),
      explanation: field(transfer.explanation, '迁移题解释'),
    },
  }
}

export function parseContrast(raw: string, text: string): ContrastResult {
  const cleaned = raw.trim().replace(/^\x60\x60\x60(?:json)?\s*\r?\n([\s\S]*?)\r?\n\x60\x60\x60$/i, '$1')
  let value: unknown
  try {
    value = JSON.parse(cleaned)
  } catch {
    throw Error('无法读取 JSON，请导入 Codex 保存的文件或粘贴完整的 JSON。')
  }
  return validateContrast(value, text)
}

const allocation: ContrastQuiz = {
  status: 'ready',
  concept: '自选择偏差',
  quote: '参与者自行选择是否使用提示',
  scenario: '在一项模拟研究中，{condition}。使用提示的一组正确率高 5 个百分点。',
  conditions: ['参与者自行选择是否使用提示', '研究者随机分派是否使用提示且参与者按分派执行'],
  question: '参与者主动选择实验组，能否解释这里的组间差异？',
  options: ['可能解释部分差异', '题设已排除这种直接的自选机制', '题设未交代分组方式'],
  answers: [0, 1],
  explanation: '自行选组时，原有学习动机可能同时影响组别和答题表现。随机分派且按分派执行时，直接自选组别的机制不存在。随机分派仍不能排除偶然差异。',
  transfer: {
    scenario: '社区开设节能课程。居民自愿报名，参加者次月用电量平均更低。',
    question: '能否只凭这项比较确定课程让居民降低了用电量？',
    options: ['能，因为观察到了差异', '能，因为两组处在同一个社区', '不能，原有节能习惯可能影响报名和用电量'],
    answer: 2,
    explanation: '自愿报名的居民可能本来就更节能。观察到的差异可能包含这种组间差异。',
  },
}

const sampleScope: ContrastQuiz = {
  status: 'ready',
  concept: '结论适用人群',
  quote: '受访者全部来自一所大学的研究生。六成受访者支持延长图书馆的晚间开放时间。',
  scenario: '研究者只调查了一所大学的研究生，六成受访者支持延长开放时间。摘要写道：\u201c{condition}\u201d',
  conditions: ['六成受访者支持延长图书馆的晚间开放时间', '六成全国研究生支持延长图书馆的晚间开放时间'],
  question: '原文信息能直接支撑摘要中这个比例吗？',
  options: ['能，这是受访者的实际统计结果', '不能，结论覆盖了研究未代表的人群', '信息不足，原文没有提供任何比例'],
  answers: [0, 1],
  explanation: '六成是本次受访者的比例。没有更广泛且有代表性的数据，不能据此报告全国研究生的比例。',
  transfer: {
    scenario: '一家交通公司统计某站周末的全部刷卡记录，其中四分之三在中午后刷卡。',
    question: '哪项陈述得到了这次统计的直接支持？',
    options: ['全市四分之三的人午后出行', '这座车站周末四分之三的刷卡发生在午后', '这座车站全年四分之三的刷卡发生在午后'],
    answer: 1,
    explanation: '统计范围限定在这一站和周末。结论应保留地点与时间的限定，并继续以刷卡记录为单位。',
  },
}

const methodExample: ContrastQuiz = {
  ...allocation,
  quote: '20 名学生阅读相同的英文摘要，自行决定是否打开术语提示。',
  conditions: ['自行决定是否打开术语提示', '按抽签结果打开或关闭术语提示'],
  scenario: '20 名学生阅读相同的英文摘要，{condition}。研究者比较两组的平均正确率。',
  question: '学生原有的学习动机，能否通过主动选组影响比较结果？',
  explanation: '自行决定时，学习动机可能同时影响是否打开提示与答题表现。按抽签结果执行排除了直接选组，不能仅凭分组方法断定提示有效。',
}

export function exampleContrast(text: string) {
  return [allocation, sampleScope, methodExample].find(quiz => text.includes(quiz.quote))
}
