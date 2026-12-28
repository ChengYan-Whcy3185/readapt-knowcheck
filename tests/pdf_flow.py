"""Create a synthetic paper and exercise the local viewer. No model calls."""
from pathlib import Path
from uuid import uuid4
import pymupdf as fitz
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
sample=root/'docs'/'reading-study.pdf'
green=(.07,.36,.30)
ink=(.14,.20,.24)

def write(page,x,y,text,size=11,font='helv',color=ink):
    page.insert_text((x,y),text,fontsize=size,fontname=font,color=color)

with fitz.open() as pdf:
    for number in range(1,4):
        page=pdf.new_page(width=595,height=842)
        write(page,42,38,'READAPT   /   RESEARCH NOTES                                        SIMULATED DATA      0'+str(number),10,'hebo',green)
        page.draw_line((42,52),(553,52),color=green)
        if number==1:
            write(page,42,98,'Do glossary hints improve comprehension?',23,'hebo',green)
            write(page,42,128,'A teaching example with synthetic data   /   Reading research',12)
            write(page,42,179,'Abstract',14,'hebo',green)
            write(page,42,208,'We examine whether students who use glossary hints obtain higher comprehension scores.')
            for x,title,body in [(42,'1 Introduction','A glossary can make unfamiliar terms easier to read. Does using it also improve comprehension? This distinction matters when we evaluate a reading tool.'),(310,'2 Methods','Twenty students read the same paper. Ten chose to use hints and ten chose not to. Each student answered ten questions. Prior knowledge was not measured.')]:
                write(page,x,266,title,14,'hebo',green)
                assert page.insert_textbox((x,286,x+240,480),body,fontsize=12,fontname='Times-Roman',lineheight=1.55,color=ink)>0
            page.draw_rect((42,444,553,548),color=green,fill=(.93,.97,.96))
            write(page,60,477,'Score definition',12,'hebo',green)
            write(page,60,518,'Accuracy = (correct answers / total answers) x 100%',17,'tiro')
            write(page,42,603,'3 Results',14,'hebo',green)
            write(page,42,633,'The hint group averaged 80% accuracy. The comparison group averaged 75%.')
            write(page,42,657,'The difference was five percentage points. See Figure 1 on page 2.')
        elif number==2:
            write(page,42,107,'Figure 1. Average accuracy by group',20,'hebo',green)
            for y,name,val,color in [(220,'Hints',80,green),(330,'No hints',75,(.4,.6,.55))]:
                write(page,42,y,name,13)
                page.draw_rect((121,y-30,121+val*4.5,y+8),color=color,fill=color)
                write(page,132+val*4.5,y,str(val)+'%',13)
            write(page,42,431,'4 Discussion',14,'hebo',green)
            write(page,42,463,'Self-selection may explain part of the observed difference.')
            write(page,42,514,'5 Conclusion',14,'hebo',green)
            write(page,42,546,'An observed difference alone cannot establish a causal effect.')
        else:
            page.draw_circle((300,350),120,color=green,fill=(.93,.97,.96))
            page.add_redact_annot((0,0,595,51))
            page.apply_redactions()
    pdf.save(sample)
with sync_playwright() as w:
    browser=w.chromium.launch()
    ctx=browser.new_context(viewport={'width':1550,'height':1060})
    p=ctx.new_page()
    p.set_default_timeout(5000)
    base='http://127.0.0.1:8765'
    p.goto(base)
    def click(name):
        p.get_by_text(name,exact=True).first.click()
    click('暂不开启')
    uid=p.evaluate('localStorage.readaptId')
    try:
        click('＋ 导入文章')
        p.locator('input[type=file]').set_input_files(str(sample))
        click('开始阅读')
        p.locator('.sheet button').first.wait_for()
        p.get_by_label('放大').click()
        click('125%')
        click('切换到文本')
        texts=p.locator('article p').all_inner_texts()
        left=next(i for i,t in enumerate(texts) if 'A glossary can' in t)
        right=next(i for i,t in enumerate(texts) if '2 Methods' in t)
        assert left<right
        p.locator('article p').nth(left).click()
        click('查看原页')
        p.locator('.sheet #p'+str(right+1)).click()
        assert 'Twenty students' in p.locator('.pdfText').inner_text()
        assert 'Prior knowledge' in p.locator('.pdfText').inner_text()
        assert p.locator('.pdfbar').bounding_box()['height']<65
        p.screenshot(path=str(root/'docs'/'pdf-view.png'))
        click('适应选段')
        assert int(p.locator('.pdfbar').inner_text().split('%')[0].split()[-1])>150
        p.locator('.pdfbar button').filter(has_text='%').click()
        search=p.get_by_label('查找全文')
        search.fill('causal effect')
        search.press('Enter')
        p.locator('.sheet .selected').wait_for()
        assert p.get_by_label('页码').input_value()=='2'
        assert p.locator('.pdfText mark').inner_text()=='causal effect'
        search.fill('Score definition')
        search.press('Shift+Enter')
        p.locator('.sheet .selected').wait_for()
        assert p.get_by_label('页码').input_value()=='1'
        search.fill('')
        click('下一页')
        p.locator('.sheet button').first.wait_for()
        click('下一页')
        p.get_by_text('此页没有可选文字',exact=False).wait_for()
        click('上一页')
        p.locator('.sheet button').first.wait_for()
        p.wait_for_timeout(500)
        p.reload()
        p.locator('.sheet button').first.wait_for()
        assert p.get_by_label('页码').input_value()=='2'
        src=p.locator('.sheet img').get_attribute('src')
        assert ctx.request.get(base+src.replace(uid,str(uuid4()))).status==404
        click('论文分析 · 原文摘录与概念图 →')
        p.locator('.extract button').first.click()
        assert p.get_by_label('页码').input_value()=='1'
        p.locator('.sheet .selected').wait_for()
        search.fill('correct answers')
        search.press('Enter')
        click('模型设置')
        p.locator('input[type=password]').fill('fake-test-key')
        click('启用在线阅读')
        def mock(route):
            data=route.request.post_data_json
            assert data['text']=='Accuracy = correct / total' and not data['word']
            route.fulfill(json={'body':'模拟公式讲解'})
        p.route('**/api/help',mock)
        click('公式讲解')
        p.get_by_label('待讲解的公式').fill('Accuracy = correct / total')
        click('确认并讲解')
        p.get_by_text('模拟公式讲解').wait_for()
        assert '100%' in p.locator('.pdfText').inner_text()
        p.set_viewport_size({'width':390,'height':844})
        assert p.evaluate('document.documentElement.scrollWidth<=390')
        print('PDF viewer passed')
    finally:
        p.close()
        ctx.request.delete(base+'/api/state/'+uid)
        if 'src' in locals():assert ctx.request.get(base+src).status==404
        browser.close()
