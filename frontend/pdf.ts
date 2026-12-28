import {article,segment} from './reader'
export type Region={page:number,box:number[]}
export type Original={id:string,pages:number,regions:Region[],page:number,show:boolean}
export type Preview={pages:number,text:string,blocks:(Region&{text:string})[],file:File}
export function importPdf(title:string,p:Preview,id:string){
 const regions:Region[]=[]
 const paragraphs:string[]=[]
 for(const block of p.blocks){
  for(const text of segment(block.text)){
   regions.push({page:block.page,box:block.box})
   paragraphs.push(text)
  }
 }
 const doc=article(title,paragraphs.join('\n'),'PDF 论文')
 doc.pdf={id,pages:p.pages,regions,show:true,page:1}
 return doc
}
