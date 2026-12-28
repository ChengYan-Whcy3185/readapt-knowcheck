const headings: [string,RegExp,string,string][]=[
 ['摘要',/^(摘要|abstract|summary)/i,'试着用一句话概括研究问题。','作者声称的贡献能否由后文证据支撑？'],
 ['引言',/^(引言|绪论|前言|背景|introduction|background)/i,'为什么要研究这个问题？','现有研究留下了哪些空白？'],
 ['相关工作',/^(相关工作|文献综述|related work|literature review)/i,'标出需要先了解的概念。','与最接近的工作相比，本文改变了什么？'],
 ['方法',/^(研究方法|材料与方法|实验设计|方法|模型|materials and methods|methods?|methodology|approach|experimental setup|proposed method)/i,'研究对象是谁？如何分组和测量？','检查对照条件、变量定义与可复现性。'],
 ['结果',/^(实验结果|结果|实验分析|实验|experimental results|results?|experiments?|evaluation|findings)/i,'先找到比较对象，再读数字和单位。','核查基线、效应大小与不确定性。'],
 ['讨论',/^(讨论|局限性|discussion|limitations?)/i,'哪些因素也可能解释这个现象？','哪些替代解释仍然成立？'],
 ['结论',/^(结论|总结与展望|总结|conclusions?)/i,'回到研究问题，作者给出了什么答案？','哪些结论超出了样本或方法能支持的范围？'],
 ['参考文献',/^(参考文献|references|bibliography)/i,'找一篇能补充背景的文献。','核对关键论断的引用来源。']
]
export function heading(line:string){
 const start=line.trim().replace(/^(?:#{1,6}\s*|(?:第[一二三四五六七八九十\d]+章|[一二三四五六七八九十]+、|(?:[IVX]+|\d+(?:\.\d+)*)(?:[.)、．]|\s+|(?=[\u4e00-\u9fff])))\s*)/i,'')
 return headings.find(([,r])=>{
  const match=start.match(r)
  if(!match)return false
  const tail=start.slice(match[0].length)
  return !tail||/^[｜|：:—.。．\-]/.test(tail)||/^\s/.test(tail)&&(!/[a-z]/i.test(match[0])||match[0]===match[0].toUpperCase()||/^\s+(and|与)/i.test(tail))
 })
}

export function pdfLines(raw:string){
 const lines:string[]=[]
 for(const line of raw.split(/\r?\n/).map(s=>s.trim())){
  const prev=lines.at(-1)
  if(!prev||!line||heading(line)||heading(prev)&&prev.length<45||/[。！？.!?]$/.test(prev))lines.push(line)
  else lines[lines.length-1]=prev+(/[a-z0-9,]$/i.test(prev)&&/^[a-z0-9]/i.test(line)?' ':'')+line
 }
 return lines.join('\n')
}

const glossary:[string,RegExp,string][]=[
 ['选择偏差',/自行决定|自行选择|自愿参加|选择偏差|self.select|selection bias/i,'自行选组时，两组可能原本就有差异。先问问哪些特征同时影响选组和成绩。'],
 ['先前知识',/先前知识|前置知识|prior knowledge/i,'学习前已有的知识可能影响测试成绩。查看研究是否测量并比较了两组的起点。'],
 ['百分点',/百分点|percentage points?/i,'80% 与 75% 相差 5 个百分点。相对增幅以 75% 为分母，约为 6.7%。'],
 ['随机分组',/随机分组|随机分配|random(?:ly)? (?:assign|allocat)|randomi[sz]ed/i,'用随机方式决定分组，有助于在平均意义上平衡组间差异。单次小样本仍可能不均衡。'],
 ['对照组',/对照组|control group/i,'作为比较基准的一组。先核实它接受的条件与实验组有何不同。'],
 ['置信区间',/置信区间|confidence interval/i,'在相同条件下反复抽样并构造区间，95% 置信区间的构造方法长期约有 95% 的区间覆盖真值。'],
 ['消融实验',/消融实验|ablation/i,'移除或替换模型的某个组件，并比较其余条件相近时的性能变化。'],
 ['注意力机制',/注意力机制|attention mechanism|self-attention/i,'根据输入之间的相关性分配权重，再汇总信息。先找出哪些量决定权重。'],
 ['过拟合',/过拟合|overfit/i,'模型很好地拟合训练样本，却难以泛化到新样本。对比训练集和独立测试集表现。'],
 ['基线模型',/基线模型|baseline model/i,'与新方法比较的参照模型。检查使用的数据、评价指标和训练预算是否可比。']
]
export function analyze(texts:string[]){
 const sections:{name:string,start:number,end:number,beginner:string,advanced:string}[]=[]
 const terms:{name:string,start:number,tip:string}[]=[]
 texts.forEach((text,i)=>{
  const h=heading(text)
  if(h||!i){
   const [name,,beginner,advanced]=h||['正文',null,'找出本段的中心观点。','区分论点与支撑它的证据。']
   sections.push({name,start:i,end:i,beginner,advanced})
  }
  sections[sections.length-1].end=i
  if(sections.at(-1)?.name==='参考文献')return
  for(const [name,r,tip] of glossary)if(r.test(text)&&!terms.some(t=>t.name===name))terms.push({name,start:i,tip})
 })
 return {sections,terms}
}

export type Memory=Record<string,'known'|'review'>
export function route(info:ReturnType<typeof analyze>,advanced:boolean,memory:Memory){
 const order=advanced?['摘要','结论','结果','方法','讨论','引言','相关工作']:['摘要','引言','相关工作','方法','结果','讨论','结论']
 const rank=(s:string)=>order.includes(s)?order.indexOf(s):order.length
 const steps=[...info.sections].sort((a,b)=>rank(a.name)-rank(b.name)).map(s=>({
   name:s.name,start:s.start,term:false,tip:advanced?s.advanced:s.beginner
 }))
 const prep=info.terms.filter(t=>memory[t.name]==='review'||(!advanced&&memory[t.name]!=='known'))
   .sort((a,b)=>Number(memory[b.name]==='review')-Number(memory[a.name]==='review'))
   .map(t=>({...t,term:true}))
 return [...prep,...steps]
}
