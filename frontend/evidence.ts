import {analyze} from './path'
export const kinds=['研究问题','主要贡献','研究方法','关键结果','研究局限']
export type Evidence={kind:string,summary?:string,paragraph:number,quote:string}
const signals:[RegExp,string[]][]=[
 [/研究问题|旨在|探讨|目的|是否|we (investigate|ask|study|examine)|aims? to|[?？]/i,['摘要','引言']],
 [/首次|提出了|创新点|主要贡献|we (present|propose|introduce)|contribution|novel/i,[]],
 [/分组|实验设计|招募|样本|采用|数据集|participants|dataset|randomly|we (use|train)/i,['方法']],
 [/%|％|百分点|显著|提高了|下降了|outperform|improv|accuracy|p\s*[<=>]/i,['结果']],
 [/局限|不足之处|可能来自|尚未|无法|未能|未测量|limitations?|not measured|cannot|did not/i,['讨论']]
]
export function extracts(texts:string[]){
 const {sections}=analyze(texts)
 const out:Evidence[]=[]
 const used=new Set<string>()
 for(const [index,[pattern,names]] of signals.entries()){
  let best:Evidence|undefined,top=0
  for(const section of sections){
   if(section.name==='参考文献')continue
   for(let i=section.start;i<=section.end;i++){
    for(const sentence of texts[i].split(/(?<=[。！？])|(?<=[.?!])\s+/)){
     const quote=sentence.trim()
     if(quote.length<7||used.has(quote))continue
     const score=Number(pattern.test(quote))*3+Number(names.includes(section.name)&&index!==4)*2
     if(score>top){best={kind:kinds[index],quote,paragraph:i+1};top=score}
    }
   }
  }
  if(best){out.push(best);used.add(best.quote)}
 }
 return out
}

const segmenter=new Intl.Segmenter('zh',{granularity:'word'})
const ignore=new Set('研究 样例 虚构 是否 一种 这个 那些 模拟 由于 自行 没有 可能 其中 为了 进行 我们 如何 可以 以及 其他 结果 分析 使用 讨论 作者 摘要 通过 基于 主要 对于 发现 that with this from into were have been their they these those results using which study data also'.split(' '))
export function network(texts:string[]){
 const index=new Map<string,Set<number>>()
 const {sections}=analyze(texts)
 const end=sections.find(s=>s.name==='参考文献')?.start??texts.length
 texts.slice(0,end).forEach((text,i)=>{
  for(const token of segmenter.segment(text)){
   const key=token.segment.toLowerCase()
   if(!token.isWordLike||ignore.has(key)||!(/^[\u4e00-\u9fff]{2,}$/.test(key)||/^[a-z]{4,}$/.test(key)))continue
   if(!index.has(key))index.set(key,new Set())
   index.get(key)!.add(i)
  }
 })
 return [...index].map(([name,set])=>({name,ids:[...set]}))
  .sort((a,b)=>b.ids.length-a.ids.length||b.name.length-a.name.length)
}
