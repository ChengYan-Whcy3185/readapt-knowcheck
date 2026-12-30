"""Offline smoke test. Run python tests/standalone_demo.py from the project root."""
from pathlib import Path
import json, os
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
file=root/'docs/preview/KnowCheck-Demo.html'
if not file.exists():
    file=root/'KnowCheck-Demo.html'
demo=json.loads((root/'docs/KnowCheck-generated-example.json').read_text(encoding='utf8'))
with sync_playwright() as driver:
    browser=driver.chromium.launch()
    page=browser.new_page(offline=True, viewport={'width':1160,'height':850})
    page.set_default_timeout(3000)
    issues=[]
    page.on('pageerror',lambda error:issues.append(str(error)))
    page.on('request',lambda r:issues.append(r.url) if r.url.startswith('http') else None)
    page.goto(file.as_uri())
    def click(label):
        page.get_by_role('button',name=label,exact=True).click()
    def answer(choice):
        page.locator('[name=contrast-answer]').nth(choice).check()
        page.locator('[name=contrast-confidence]').last.check()
        click('提交判断')
    def fits():
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    def capture(name, selector):
        if os.environ.get("DEMO_CAPTURES"):
            page.locator(selector).screenshot(path=str(Path(os.environ["DEMO_CAPTURES"])/name))
    for n,correct in enumerate((2,2,0)):
        if n:page.set_viewport_size({'width':390,'height':844})
        page.select_option('#sample',str(n))
        fits()
        click('开始练习')
        fits()
        assert page.get_by_text('提交判断').is_disabled()
        answer(0)
        assert page.locator('blockquote').count()==0
        answer(0)
        assert page.locator('.warn').is_visible()
        fits()
        assert page.locator('.trace').count()==0
        if not n: capture('pair.png','.layout')
        click('做一道新场景题')
        answer(correct)
        assert '答对' in page.locator('section').inner_text()
        assert '高把握错误 1 题' in page.locator('.summary').inner_text()
        fits()
        if not n: capture('diagnosis.png','.review')
        page.locator('.trace>summary').click()
        if n:
            assert page.get_by_text('保存的原始任务').is_visible()
            payload=page.locator('.trace pre').last.text_content()
            assert json.loads(payload)['transfer']['answer']==correct
        else:
            assert '预先保存' in page.locator('.trace').inner_text()
        page.locator('.trace details summary').first.click()
        fits()
        click('返回原文并高亮')
        assert page.locator('aside mark').inner_text()
        click('换一套题')
        print('offline case',n+1,'OK')
    click('试试多段论文推荐')
    assert page.locator('.picks button').count()==2
    fits()
    page.set_viewport_size({'width':1160,'height':930})
    page.locator('.picks button').last.click()
    capture('picker.png','.layout')
    click('开始练习')
    for _ in range(2):click('跳过这题')
    click('做一道新场景题')
    click('跳过这题')
    assert '暂无判断依据' in page.locator('.summary').inner_text()
    assert '高把握错误 0 题' in page.locator('.summary').inner_text()
    click('换一套题')
    page.locator('aside textarea').fill('一段目录文字，不适用于出题。\n' + demo['quote'] + '\n' + demo['quote'])
    assert page.locator('.picks button').count()==1
    assert page.locator('.selection').inner_text()==demo['quote']
    click('准备出题任务')
    assert '目录文字' not in page.locator('#contrast-task').input_value()
    click('重新选段')
    page.locator('aside textarea').fill('背景讨论尚未报告如何随机分组和入组条件。\n没有样本资料。')
    assert page.locator('.picks button').count()==0
    page.select_option('#sample','3')
    page.locator('aside textarea').fill(demo['quote'])
    click('准备出题任务')
    assert demo['quote'] in page.locator('#contrast-task').input_value()
    data=page.get_by_label('粘贴题组 JSON')
    data.fill('{}')
    click('导入粘贴的题组')
    assert page.get_by_role('alert').is_visible()
    data.fill(json.dumps(demo,ensure_ascii=False))
    click('导入粘贴的题组')
    click('跳过这题')
    answer(1)
    click('题目有疑问')
    click('返回原文')
    assert page.locator('aside mark').inner_text()==demo['quote']
    assert not issues,issues
    print('custom passage, rejected invalid JSON object, imported valid quiz, dispute, no HTTP requests OK')
    browser.close()
