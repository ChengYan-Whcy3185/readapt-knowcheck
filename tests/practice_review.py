"""Test recommendations in Readapt and replay all saved paired samples offline."""
from compare_questions import D,ROOT,load,passages
from playwright.sync_api import sync_playwright,expect
import json,os
demo=ROOT/'docs/preview/KnowCheck-Demo.html'
if not demo.exists(): demo=ROOT/'KnowCheck-Demo.html'
with sync_playwright() as p:
    b=p.chromium.launch()
    errors=[]
    page=b.new_page(offline=True)
    page.set_default_timeout(3500)
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
    page.goto(demo.as_uri())
    data=load(D/'paired.json')
    def click(name):page.get_by_role('button',name=name,exact=True).click()
    def answer(index,confidence=2):
        page.locator('[name=contrast-answer]').nth(index).check()
        page.locator('[name=contrast-confidence]').nth(confidence).check()
        click('提交判断')
    page.select_option('#sample','3')
    for key,text in passages().items():
        page.locator('aside textarea').fill('论文开头。\n'+text)
        result=data[key]
        if result['status']=='ready':
            expect(page.locator('.picks button')).to_have_count(1)
        else:
            expect(page.locator('.picks button')).to_have_count(0)
            page.locator('aside select').last.select_option(label='第 2 段 · '+text[:12])
        click('准备出题任务')
        page.get_by_label('粘贴题组 JSON').fill(json.dumps(result,ensure_ascii=False))
        click('导入粘贴的题组')
        if result['status']=='ready':
            answer(result['answers'][0],0)
            answer(result['answers'][1])
            click('做一道新场景题')
            answer((result['transfer']['answer']+int(key=='G1'))%3)
            note=page.locator('.summary').inner_text()
            assert ('高把握错误 1 题' in note and '「新场景」' in note) if key=='G1' else '猜对' in note
            page.locator('.trace>summary').click()
            assert '来源未经核验' in page.locator('.trace').inner_text()
        else:expect(page.get_by_role('status')).to_contain_text(result['reason'])
        click('重新选段')
        print(key,'OK',flush=True)
    assert not errors,errors
    page.close()
    if os.environ.get('READAPT_TEST_URL'):
        page=b.new_page(viewport={'width':1400,'height':960})
        page.set_default_timeout(4000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:errors.append(r.url) if '/api/contrast' in r.url else None)
        page.goto(os.environ['READAPT_TEST_URL'])
        page.locator('.picks summary').click()
        expect(page.locator('.picks button')).to_have_count(2)
        page.locator('.picks button').first.click()
        expect(page.locator('.exercise-selection')).to_contain_text('第 2 段')
        assert '讨论｜' not in page.locator('#contrast-task').input_value()
        click('体验离线示例')
        answer(0)
        answer(1)
        click('做一道新场景题')
        answer(2)
        expect(page.locator('.summary')).to_contain_text('答对 3 题')
        click('返回原文并高亮')
        expect(page.locator('p.active mark')).to_contain_text('20 名学生')
        assert not errors,errors
        print('Readapt recommendations and source OK')
    b.close()
