import type { ContrastQuiz } from './contrast'

export type Suggestion = { index: number; reason: string; preview: string; score: number }

// Local ranking only. A result must contain a concrete allocation or scope signal.
const allocation = /自[己行](?:决定|选|挑)|自愿(?:参加|报名|选)|按.{0,8}偏好|随机.{0,12}(?:分[组派配到为入]|指派)|抽签|by preference|self[- ]select|random(?:ly)? (?:assign|allocat)|randomi[sz]ed (?:to|into)/i
const scope = /受访者|只(?:统计|面向|调查|包含|覆盖|纳入|限于)|全部来自|仅(?:纳入|调查|限|包含|覆盖)|未参与统计|未覆盖|没有提供评分|估计范围|提供.{0,10}估计|样本.{0,10}(?:来自|限定)|respondents|sample (?:comprised|included|was limited)|only (?:included|surveyed)/i
const outcomes = /[一二三四五六七八九十两\d]+(?:成|分之|组|人|名|%|％)|百分点|结果|差异|得分|正确率|快了|少于|高于|支持|平均|估计|mean |outcome|difference|effect|\d+%/i
export function rankPassages(texts: string[], limit = 3): Suggestion[] {
  const seen = new Set<string>()
  const candidates: Suggestion[] = []
  texts.forEach((input, index) => {
    const text = input.trim().replace(/\s+/g, ' ')
    if (text.length < 16 || seen.has(text) || /^(?:参考文献|references\b|目录|doi:|\[\d+\])/i.test(text)) return
    const evidence = text.split(/[。！？.!?]/).filter(sentence=>!/(?:未(?:说明|交代|报告|提供|给出)|尚不清楚|无法得知|未来(?:可|应)|建议(?:采用|使用|改用|后续|将)|有待|拟采用|可以设计|could be|not reported)/i.test(sentence)).join('。')
    const group = allocation.test(evidence)
    const range = scope.test(evidence) || (/统计|样本|问卷|调查|评分/.test(evidence) && outcomes.test(evidence) && /本次|某(?:校|店|课程)|全部|只对|仅对|限于/.test(evidence))
    if ((!group && !range) || !evidence.trim()) return
    seen.add(text)
    const observed = outcomes.test(evidence)
    const method = /^(?:研究)?(?:方法|实验|讨论|结果|methods|results|discussion)/i.test(text)
    const score = 3 + Number(group && range) + 2 * Number(observed) + Number(method)
    const reason = group ? '分组方式' : '样本范围'
    candidates.push({index, reason:reason + (observed ? ' · 含数据或结果' : ''), score,
      preview:text.length>42 ? text.slice(0,42)+'…' : text})
  })
  return candidates.sort((a,b)=>b.score-a.score || a.index-b.index).slice(0,limit)
}

export type Attempt = {choice: number; confidence: string} | null
export function diagnose(q: ContrastQuiz, answers: Attempt[]) {
  const keys = [...q.answers, q.transfer.answer]
  const rows = ['原始条件','假设条件','新场景'].map((name,i)=>{
    const a=answers[i]
    const wrong=!!a && a.choice!==keys[i]
    return {name, result:!a?'跳过':wrong?'答错':'答对', confidence:a?.confidence ?? '未作答',
      wrong, alert:wrong && a?.confidence==='很有把握'}
  })
  const skipped=rows.filter(row=>row.result==='跳过').length
  const alerts=rows.filter(row=>row.alert)
  const wrong=rows.filter(row=>row.wrong)
  const uncertain=rows.filter(row=>row.confidence==='猜的' && !row.wrong)
  const focus = alerts[0] ?? wrong[0]
  const cue = /分派|分组|自选|偏好|报名|随机|抽签|选组|分配/.test(q.concept+q.conditions.join(''))
    ? '分别写出谁决定参加、谁决定组别、谁实际执行。'
    : /调查|样本|范围|人群|受访|估计|比例|覆盖/.test(q.concept+q.quote)
      ? '圈出统计对象、地点和时间，再检查结论有没有扩大范围。'
      : '把原句中的限制条件和题目中的条件分别写下来，再判断依据是否充分。'
  let advice:string
  if (skipped===3) advice='本轮全部跳过，暂无判断依据。先从原文中找出一个决定结论范围的短语，再重试。'
  else if (focus) {
    const action = focus===rows[2] ? '把新场景的判断依据与原文逐项对应。'
      : focus===rows[1] ? '比较“'+q.conditions[0]+'”与“'+q.conditions[1]+'”，再解释换条件后原判断是否仍成立。'
      : '回到引文，找出“'+q.conditions[0]+'”限定的对象或行为。'
    advice=(focus.alert?'优先复核高把握答错的':'先复核')+'「'+focus.name+'」。'+action+cue
  } else if (skipped) advice='已作答的题均正确。补做'+rows.filter(row=>row.result==='跳过').map(r=>'「'+r.name+'」').join('、')+'后再比较。'
  else if (uncertain.length) advice='三题均答对。试着不用选项解释你猜对的「'+uncertain[0].name+'」。'+cue
  else advice='本轮三题均答对。试着为「'+q.concept+'」再想一个反例，并写出结论成立的必要条件。'
  return {rows, skipped, alerts:alerts.length, correct:3-skipped-wrong.length, advice}
}
