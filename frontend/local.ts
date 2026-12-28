// 使用浏览器的中文分词器计算段落内的 TF-IDF，不上传文本。
const tokenizer=new Intl.Segmenter('zh',{granularity:'word'})
const stops=new Set('我们 你们 他们 以及 这种 这样 因为 所以 如果 可能 但是 什么 一个 一种 只有 那些 这些 没有 通过 其中 还是 进行 已经 可以 就是 自己 时候 不同 这个 那个 怎样'.split(' '))
export function keywords(text:string,all:string[]){
 const words=Array.from(tokenizer.segment(text)).filter(w=>w.isWordLike&&w.segment.length>=2&&!stops.has(w.segment)&&!extraStops.includes(w.segment)).map(w=>w.segment)
 const freq=new Map<string,number>()
 for(const word of words)freq.set(word,(freq.get(word)||0)+1)
 return [...freq].map(([word,n])=>({word,v:(1+Math.log(n))*(1+Math.log((all.length+1)/(1+all.filter(t=>t.includes(word)).length)))})).sort((a,b)=>b.v-a.v).map(x=>x.word)
}
export function cloze(text:string,keys:string[],all:string[]){
 const answer=keys[0]
 if(!answer)return null
 const distractors=[...new Set([...keys,...all.join(' ').match(/[\u4e00-\u9fa5]{2,4}/g)||[]])].filter(x=>!x.includes(answer)&&!answer.includes(x)).slice(0,2)
 if(distractors.length<2)return null
 const index=Math.floor(Math.random()*3)
 distractors.splice(index,0,answer)
 return {question:'根据原文补全空缺：'+text.replaceAll(answer,'______'),options:distractors,answer:index,reason:'原文用词为「'+answer+'」。此题仅检查原文记忆。'}
}
const extraStops=['往往','慢慢','到了','一片','却','起来','抬头','虽然','逐渐','然后','可是','结果','已经']
const notes:Record<string,string[]>={
 '摘要｜本':['研究者想知道，用术语提示的同学在概念题上是否表现更好。这里还没有给出答案。','这是一项模拟研究。比较对象是使用和不使用提示的学生。比较指标是概念题得分。','想象两组人阅读同一本书，一组使用词典。这里要比较他们随后回答问题的表现。','概念理解题要求理解术语含义，可能涉及应用或辨别概念。'],
 '方法｜2':['20 人读同一篇摘要，自选是否看提示。看完后每人答 10 道题，研究者比较两组平均正确率。','20 名学生读同一篇英文摘要。学生自己选择是否打开提示。每人答 10 题。研究者比较两组的平均正确率。','像比较自愿去答疑的同学和没去的同学的考试成绩。是否去答疑由自己决定，起点可能不同。','自选分组指参与者决定自己进入哪组。这样分出的两组可能在其他特征上已有差异。'],
 'Resu':['两组各 10 人。使用提示组平均正确率为 80%，另一组为 75%。没有测量先前知识。','每组 10 人。提示组平均正确率 80%。另一组为 75%。没有测量先前知识。','如果两组各有 100 次作答，就相当于分别答对 80 次和 75 次。这是说明比例的例子。','Prior knowledge 指先前知识。研究中没有测量这个因素，因此无法据此确认两组起点相同。'],
 '讨论｜两':['两组相差 5 个百分点，但也可能与学生原有知识或学习动机有关。随机分组有助于进一步检验。','平均正确率相差 5 个百分点。学生自行分组。先前知识和学习动机也可能产生差异。后续可随机分组。','就像自愿参加训练的人可能原本就更积极。仅凭最后的成绩，难以分清动机和训练的作用。','因果关系是指一个因素的改变会引起另一个因素变化。仅观察自选组之间的差异还不够。'],
 '抬头看天':['正午和傍晚的天空颜色不同，关键在于阳光穿过空气的路程变了。','正午看见蓝天。傍晚看见橙红的天边。区别在哪里？光穿过大气的路程不同。','像把一杯淡茶倒入长筒，从侧面和从顶部看，光穿过茶水的距离不同，颜色深浅也会不同。这里只类比路径长度。','大气层是包围地球的气体层。'],
 '我们眼中':['白光里混合了多种颜色的光，红光的波长比蓝光长。','阳光看起来是白色。它由多种颜色的光混合而成。红光波长较长。蓝光波长较短。','想象两排水波，一排波峰间隔大，另一排间隔小。用这个间隔可以理解波长。','波长指波在空间中相邻两个同相位点之间的距离，例如相邻两个波峰之间的距离。'],
 '当太阳光':['空气分子能让一部分光改变传播方向。相比红光，蓝光更容易这样散开。','光进入大气。光与微小分子发生相互作用。一部分光改变方向。当分子远小于波长时，短波光更容易被散射。','想象一股人流沿街直行，有人从岔路拐向不同方向。散射类似这种方向的改变。人流类比无法解释不同颜色散射强度的差异。','瑞利散射指光被远小于其波长的粒子散射的现象。短波长的可见光更容易发生这种散射。']
}
import {samples,paper} from './reader'
export function verification(text:string){
 const i=paper.parts.findIndex(p=>p.text===text)
 return [
  {question:'如果只调查学生喜不喜欢提示，能回答原研究问题吗？',options:['能，满意度等于理解','不能，还要测量理解表现','只要人数够多就能'],answer:1,reason:'研究关注概念题得分，满意度无法替代该指标。'},
  {question:'另一项研究允许学生自选是否看视频，再比较考试得分。最值得优先核实什么？',options:['两组原有水平是否相近','视频标题有几个字','试卷页码是否连续'],answer:0,reason:'自选组的基础水平可能不同，影响结果解释。'},
  {question:'另一项测试两组平均正确率为 84% 和 76%，相差多少个百分点？',options:['约 10.5 个','84 个','8 个'],answer:2,reason:'84 减去 76 等于 8 个百分点。'},
  {question:'如何减少自选分组带来的偏差？',options:['继续让学生自己选组','随机分配提示条件','只报告得分最高的一组'],answer:1,reason:'随机分配能降低系统性组间差异，单次实验仍可能不平衡。'}
 ][i]
}
export function example(text:string){return samples.some(a=>a.parts.some(p=>p.text===text))?notes[text.slice(0,4)]:undefined}
