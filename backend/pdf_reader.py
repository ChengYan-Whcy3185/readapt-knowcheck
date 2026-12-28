"""Extract text regions in page coordinates; preserve the PDF for visual checks."""
import re
import pymupdf
from fastapi import HTTPException


def reading_order(blocks, width):
    # A full-width heading or figure caption separates independent column bands.
    left, right, out = [], [], []
    def flush():
        out.extend(left)
        out.extend(right)
        left.clear()
        right.clear()
    for b in sorted(blocks, key=lambda b:(b[1], b[0])):
        if b[0] >= width*.47:
            right.append(b)
        elif b[2] <= width*.53:
            left.append(b)
        else:
            flush()
            out.append(b)
    flush()
    return out


def join_lines(blocks):
    """Reunite vertically adjacent line boxes without crossing gutters."""
    merged=[]
    for x,y,x1,y1,text in blocks:
        if merged:
            a,b,c,d,prev=merged[-1]
            height=y1-y
            if (abs(a-x)<5 and -.2*height<=y-d<=.44*height
                and len(prev)>12 and len(prev)+len(text)<490
                and not re.search(r"[。！？.!?:：]$",prev)):
                sep=" " if re.search(r"[A-Za-z0-9,;]$",prev) and re.match(r"[A-Za-z0-9]",text) else ""
                merged[-1]=(min(x,a),b,max(c,x1),y1,prev+sep+text)
                continue
        merged.append((x,y,x1,y1,text))
    return merged


def regions(page):
    w,h=page.rect.width,page.rect.height
    blocks=[]
    for block in page.get_text("dict",flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]:
        if block["type"]!=0:
            continue
        # Some PDFs pack parallel lines from separate columns into one block.
        group=[]
        for line in block["lines"]:
            text="".join(s["text"] for s in line["spans"]).strip()
            if not text:
                continue
            box=pymupdf.Rect(line["bbox"])*page.rotation_matrix
            if group and (box.x0>=group[-1][0].x1+6 or box.x1<=group[-1][0].x0-6):
                blocks.append(merge(group))
                group=[]
            group.append((box,text))
        if group:
            blocks.append(merge(group))
    for x,y,x1,y1,text in join_lines(reading_order(blocks,w)):
        rect=pymupdf.Rect(x,y,x1,y1)&page.rect
        if not rect.is_empty:
            yield {"page":page.number+1,"text":text,
                   "box":[round(v,6) for v in (rect.x0/w,rect.y0/h,rect.width/w,rect.height/h)]}


def merge(group):
    rect=pymupdf.Rect(group[0][0])
    text=""
    for box,line in group:
        rect|=box
        if text and re.search(r"[a-zA-Z0-9,.;:)]$",text) and re.match(r"[A-Za-z0-9(]",line):
            text+=" "
        text+=line
    return (*rect,text)


def extract(body:bytes):
    if len(body)>10_000_000:
        raise HTTPException(413,"PDF 超过 10 MB")
    try:
        with pymupdf.open(stream=body,filetype="pdf") as doc:
            if doc.needs_pass or len(doc)>100:
                raise ValueError()
            data=[b for page in doc for b in regions(page)]
            if not data:
                raise ValueError()
            return {"text":"\n".join(b["text"] for b in data),"blocks":data,"pages":len(doc)}
    except Exception:
        raise HTTPException(422,"请使用未加密、100 页内的文字型 PDF，暂不支持纯扫描件。")


def render(body: bytes, number: int, output: str = "png"):
    try:
        doc = pymupdf.open(stream=body, filetype="pdf")
    except (ValueError, RuntimeError) as error:
        raise HTTPException(422, "无法读取 PDF 原件。") from error
    with doc:
        if doc.needs_pass or len(doc) > 100:
            raise HTTPException(422, "请使用未加密、100 页内的 PDF。")
        if not 1<=number<=len(doc):
            raise HTTPException(404,"页码超出范围")
        page=doc[number-1]
        scale=min(1900/page.rect.width,3000/page.rect.height)
        return page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False).tobytes(output)
