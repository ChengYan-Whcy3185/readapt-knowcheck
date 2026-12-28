"""Local reader test with a simulated model response."""
import json
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    page=browser.new_page(viewport={"width":1440,"height":900})
    page.on("pageerror",lambda e: print(e))
    page.goto("http://127.0.0.1:8765")
    page.set_default_timeout(5000)
    def click(name):
        page.get_by_text(name,exact=True).first.click()
    click("开启记录")
    def chapters():
        return [label.split(" ",1)[1] for label in page.locator(".strip button").all_inner_texts()]
    assert chapters()==["摘要","方法","结果","讨论"],chapters()
    click("查看路径 →")
    assert "选择偏差" in page.locator(".preview").inner_text()
    page.locator(".term").first.get_by_text("已掌握").click()
    assert "选择偏差" not in page.locator(".preview").inner_text()
    click("✕")
    click("研究生精读")
    assert chapters()==["摘要","结果","方法","讨论"]
    click("查看路径 →")
    page.locator(".term").first.get_by_text("测一测").click()
    page.locator(".diagnostic button").first.click()
    assert page.locator(".preview").inner_text()=="选择偏差"
    page.locator(".routeItem").nth(1).click()
    assert "Results." in page.locator("p.active").inner_text()
    page.wait_for_timeout(350)
    page.reload()
    click("查看路径 →")
    assert page.locator(".preview").inner_text()=="选择偏差"
    click("✕")
    click("模型设置")
    page.locator('input[type=password]').fill('temporary-fake-key')
    page.locator('select').select_option(label='OpenAI')
    assert not page.locator('input[type=password]').input_value()
    page.locator('input[type=password]').fill('temporary-fake-key')
    click("启用在线阅读")
    def paper_response(route):
        req=route.request
        assert len(req.post_data_json["paragraphs"])==4
        route.fulfill(json={"items":[dict(kind="关键结果",paragraph=3,summary="模拟解读",quote="80% accuracy on average")]})
    page.route("**/api/paper",paper_response)
    click("论文分析 · 原文摘录与概念图 →")
    assert page.locator(".extract blockquote").count()>=3
    click("概念图")
    page.locator(".study svg g").last.click()
    assert page.locator(".study .routeItem").count()>=1
    click("AI 精读")
    assert page.get_by_text("发送全文并分析").is_disabled()
    page.locator(".study input[type=checkbox]").check()
    click("发送全文并分析")
    page.get_by_text("模拟解读").wait_for()
    page.locator(".study .extract button").first.click()
    assert "Results." in page.locator("p.active").inner_text()
    assert page.locator("p.active mark").inner_text()=="80% accuracy on average"
    def mock(route):
        req=route.request
        assert req.headers['x-reader-key']=='temporary-fake-key'
        assert req.post_data_json['provider']=='OpenAI'
        assert req.post_data_json['level']=='研究生精读'
        assert req.post_data_json['mode']=='方法拆解'
        route.fulfill(json={"body":"模拟方法分析"})
    page.route("**/api/help",mock)
    click("方法拆解")
    page.get_by_text("模拟方法分析").wait_for()
    click("关闭")
    click("为什么天空是蓝色的？")
    page.wait_for_timeout(350)
    uid=page.evaluate("localStorage.readaptId")
    assert 'temporary-fake-key' not in page.request.get('http://127.0.0.1:8765/api/state/'+uid).text()
    page.reload()
    click("模型设置")
    assert not page.locator('input[type=password]').input_value()
    click("清除密钥并离线")
    page.locator(".grid button").first.click()
    click("没帮助")
    click("关闭")
    assert "拆分长句" in page.locator(".grid .on").inner_text()
    page.wait_for_timeout(1300)
    click("下一段 →")
    click("← 上一段")
    click("离线按标点拆句")
    assert page.locator(".body").inner_text()
    click("关闭")
    click("阅读报告")
    print(page.locator(".stats").inner_text())
    click("✕")
    click("＋ 导入文章")
    page.locator("textarea").fill("雨滴落入水面，产生涟漪。\n小船在水面上摇晃。")
    page.locator(".dialog input:not([type])").fill("测试样例")
    click("开始阅读")
    page.wait_for_timeout(400)
    page.reload()
    page.locator("h1").wait_for()
    assert page.locator("h1").inner_text()=="测试样例"
    click("离线关键词填空")
    assert page.locator(".option").count()==3
    page.locator(".option").first.click()
    click("关闭")
    page.set_viewport_size({"width":390,"height":844})
    assert page.evaluate("document.documentElement.scrollWidth<=390")
    click("＋ 导入文章")
    page.locator("textarea").fill("Abstract\nAn example.\n1 Introduction\nA question.\n2. Methods\nA control group.\n3 Results\nA difference.\n4 Discussion\nRelated findings.\n5 Conclusion\nEnd.")
    click("开始阅读")
    assert chapters()==["摘要","结论","结果","方法","讨论","引言"],chapters()
    click("查看路径 →")
    assert page.locator(".term b").first.inner_text()=="对照组"
    assert page.evaluate("document.documentElement.scrollWidth<=390")
    click("✕")
    page.on("dialog",lambda d:d.accept())
    click("设置")
    with page.expect_response(lambda r:r.request.method=="DELETE") as res:
        click("清除本地档案")
    assert res.value.ok
    browser.close()
    print("Reader smoke OK")
