export const modes=['通俗解释','拆分长句','生活举例','术语释义']
export function segment(raw:string){
 const parts:string[]=[]
 for(const line of raw.trim().split(/\n+/)){
   let rest=line.trim()
   while(rest.length>0){
     const slice=rest.slice(0,500)
     const boundary=Math.max(...['。','！','？','. ','? ','! '].map(mark=>slice.lastIndexOf(mark)+1))
     const end=rest.length<=500?rest.length:boundary||Math.max(0,slice.lastIndexOf(' '))||500
     parts.push(rest.slice(0,end));rest=rest.slice(end).trim()
   }
 }
 return parts
}
export function article(title:string,raw:string,tag='我的文章'){
 return {title,tag,at:0,pdf:undefined as import('./pdf').Original|undefined,outcomes:[] as import('./adaptive').Outcome[],parts:segment(raw).map(text=>({text,t:0,r:0,s:0,q:0,ok:0,wrong:0,hidden:false,sampled:false}))}
}
export const paper=article('术语提示能提高论文理解吗？',`摘要｜本教学样例使用虚构数据，讨论一种论文阅读辅助设计。研究问题是，使用术语提示的学生是否在概念理解题上得分更高？
方法｜20 名学生阅读相同的英文摘要，自行决定是否打开术语提示。阅读结束后，每人完成 10 道概念理解题。研究者按是否使用提示分组，比较平均正确率。
Results. In this simulated example, the 10 students who used hints achieved 80% accuracy on average, compared with 75% for the remaining 10 students. Prior knowledge was not measured.
讨论｜两组平均正确率相差 5 个百分点。由于参与者自行选择是否使用提示，组间差异还可能来自先前知识或学习动机。要进一步检验因果关系，可以设计随机分组实验。`,'论文示例 · 模拟数据')
export const samples=[
paper,
article('为什么天空是蓝色的？',`抬头看天，正午的天空往往是一片澄澈的蓝。可到了傍晚，天边却慢慢染上橙红。阳光并没有换颜色，改变的是它穿过大气层的旅程。
我们眼中的白色阳光，其实由多种颜色的光混合而成。它们的波长不同，红光的波长较长，蓝光的波长较短。
当太阳光进入地球大气层时，光会与空气中的微小分子相互作用，向不同方向传播。这个现象叫作散射。对于尺寸远小于可见光波长的空气分子，短波光比长波光更容易被散射，这种现象被称为瑞利散射。
不妨想象自己站在一片空地上，背对太阳望向远处的天空。虽然阳光没有直接照进眼睛，来自各个方向的散射光却能到达你的眼睛。其中蓝光所占的比例较高，于是你看见了蓝天。
那么，波长更短的紫光去了哪里？我们感受到的颜色还取决于到达地面的各波段光强，以及眼睛对不同波长的敏感程度。人眼对紫光的敏感程度较低。
日落时，阳光斜着穿过更长的大气路径，更多蓝光在途中被散射出去。沿太阳方向到达我们的光中，红光与橙光的比例便相对提高了。`,'自然科学'),
article('机器怎样学会分类',`假设你要教一台机器区分苹果和梨。最直接的办法是写下一组规则，比如红色又圆的水果是苹果。但遇到青苹果或圆形的梨，规则就会失效。
另一种办法是给机器看许多标好名称的图片。模型对每张图片做出预测，再把预测与标签比较，用差异来调整内部参数。这类方法叫作监督学习。
在训练过程中，模型可能学会利用与目标无关的线索。如果苹果照片都拍在木桌上，而梨都放在白盘里，模型可能把背景当作分类的依据。
要检验它究竟学到了什么，可以把两种水果换到新的背景下再拍照，并用这些未参与训练的照片测试模型。这个实验能揭示一部分仅靠训练成绩难以发现的问题。`,'人工智能'),
article('看不见的机会成本',`一个空闲的下午，你可以去听讲座，也可以去打球或读书。即使三项活动都免费，选择其中一项依然有成本。
经济学中，机会成本是指做出一项选择时所放弃的最佳替代方案的价值。它取决于你原本能够做什么，以及你对那些活动的评价。
假设你最想去听讲座，其次是打球，最后是读书。如果三项活动的时间完全重合，去听讲座的机会成本就是打球能带给你的价值，而不是打球与读书的价值之和。
如果球场临时关闭，打球就从可选方案中消失了。即使讲座内容和票价都没变，去听讲座的机会成本也可能随之变化。`,'经济生活'),
article('为什么要设置对照组',`一位园丁想知道新肥料能否让幼苗长得更高，于是给窗边的幼苗施肥，把没有施肥的幼苗放在房间深处。
两周后，窗边的幼苗长得更高。这个结果可能来自肥料，也可能来自光照，或者两者共同作用。仅凭这次比较，很难把两者区分开。
如果将相似的幼苗随机分组，尽量让两组获得相近的光照、水分和温度，只改变施肥条件，比较结果就更有助于判断肥料的作用。`,'思维方法'),
article('一封寄往未来的信',`去年春天，我把一封写给自己的信放进了书架最上层的蓝色盒子。信里没有宏大的计划，只画了一张小小的地图。
地图上有三处标记。第一处是家门口的早餐铺，第二处是河边的一棵柳树，第三处是旧车站的钟楼。它们是我每天上学经过的地方。
一年后的今天，我打开盒子，沿着地图重新走了一遍。早餐铺已经换了招牌，柳树长出了新枝，钟楼的指针依然停在三点。
回家后我又画了一张地图。这次，我在空白处添上了路上听见的声音。`,'人文随笔')]
export type Part=ReturnType<typeof article>['parts'][number]
export function initial(){
 return {policy:{} as import('./adaptive').Policy,updates:0,knowledge:{} as import('./path').Memory,level:'本科导读',docs:structuredClone(samples),current:0,speed:300,size:19,line:1.95,night:false,auto:true,track:false,asked:false,
 prefs:modes.map(()=>({yes:0,no:0}))}
}
