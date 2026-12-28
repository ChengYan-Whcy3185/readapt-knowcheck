"""Exercise Codex import, offline practice and passage grounding in Chromium."""
import csv
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "docs/KnowCheck-cases.csv").open(encoding="utf-8-sig") as source:
    cases = list(csv.DictReader(source))
passage = next(row["测试段落"] for row in cases if row["编号"] == "P2")
example = ROOT / "docs/KnowCheck-generated-example.json"
codex_results = json.loads((ROOT / "docs/KnowCheck-codex-results.json").read_text(encoding="utf-8"))
codex_results["P2"] = json.loads(example.read_text(encoding="utf-8"))
base_url = os.getenv("READAPT_TEST_URL", "http://127.0.0.1:8765")

with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 960})
    page.set_default_timeout(5000)
    errors = []
    contrast_requests = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: contrast_requests.append(request.url) if "/api/contrast" in request.url else None)
    page.goto(base_url)

    def import_article(title, text):
        page.get_by_role("button", name="导入文章").click()
        page.get_by_placeholder("输入文章标题").fill(title)
        page.get_by_placeholder("粘贴正文，按换行分段").fill(text)
        page.get_by_role("button", name="开始阅读").click()
        expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()

    import_article("KnowCheck 功能测试", passage)

    def open_check():
        page.get_by_role("button", name="换个条件试试").click()

    def answer(option, confidence="很有把握"):
        page.get_by_role("radio", name=option, exact=True).check()
        page.get_by_role("radio", name=confidence, exact=True).check()
        page.get_by_role("button", name="提交判断").click()

    open_check()
    assert passage in page.get_by_label("1. 复制任务并发给当前 Codex 对话").input_value()
    page.get_by_label("粘贴题组 JSON", exact=True).fill('{"status":"invalid"}')
    page.get_by_role("button", name="导入粘贴的题组").click()
    expect(page.get_by_role("alert")).to_contain_text("status")
    page.get_by_label("粘贴题组 JSON", exact=True).fill('{"status":"insufficient","reason":"缺少分组信息。"}')
    page.get_by_role("button", name="导入粘贴的题组").click()
    expect(page.get_by_role("status")).to_contain_text("暂不适合出题")
    page.get_by_label("粘贴题组 JSON", exact=True).fill(json.dumps({"status": "ready", "quote": "别的段落"}))
    page.get_by_role("button", name="导入粘贴的题组").click()
    expect(page.get_by_role("alert")).to_contain_text("不匹配")
    page.get_by_label("2. 导入题组文件或粘贴 JSON").set_input_files(example)
    expect(page.get_by_role("heading", name="对照判断 · 1 / 2")).to_be_visible()
    answer("能，该门店在这次统计范围内")
    expect(page.get_by_text("参考判断", exact=False)).to_have_count(0)
    answer("能，该门店在这次统计范围内")
    expect(page.get_by_text("有一道你很有把握的题答错了。", exact=False)).to_be_visible()
    expect(page.locator(".case-pair mark")).to_have_text(["甲店", "乙店"])
    screenshot = os.getenv("KNOWCHECK_SCREENSHOT")
    if screenshot:
        page.locator(".dialog").screenshot(path=screenshot)
    page.get_by_role("button", name="做一道新场景题").click()
    answer("六成受访学生希望延长开放", "有点把握")
    expect(page.get_by_role("heading", name="复测结果")).to_be_visible()
    expect(page.get_by_text("答对 · 有点把握", exact=True)).to_be_visible()
    page.get_by_role("button", name="返回原文并高亮").click()
    expect(page.locator("p.active mark")).to_have_text(passage)

    open_check()
    payload = example.read_text(encoding="utf-8")
    page.get_by_label("粘贴题组 JSON", exact=True).fill("```json\n" + payload + "\n```")
    page.get_by_role("button", name="导入粘贴的题组").click()
    expect(page.get_by_role("heading", name="对照判断 · 1 / 2")).to_be_visible()
    page.keyboard.press("Escape")
    page.get_by_role("button", name="术语提示能提高论文理解吗？").click()
    page.locator("#p3").click()
    open_check()
    page.get_by_role("button", name="体验离线示例").click()
    page.get_by_role("button", name="跳过这题").click()
    page.get_by_role("button", name="跳过这题").click()
    expect(page.locator(".case-pair").get_by_text("已跳过", exact=True)).to_have_count(2)
    page.get_by_role("button", name="题目有疑问").click()
    expect(page.get_by_role("heading", name="本轮已标记为待核对")).to_be_visible()
    page.keyboard.press("Escape")

    observed = []
    for row in cases:
        case_id = row["编号"]
        import_article(case_id, row["测试段落"])
        open_check()
        page.get_by_label("粘贴题组 JSON", exact=True).fill(json.dumps(codex_results[case_id], ensure_ascii=False))
        page.get_by_role("button", name="导入粘贴的题组").click()
        if row["预期类型"] == "拒绝":
            expect(page.get_by_role("status")).to_contain_text("暂不适合出题")
            observed.append(case_id + " refused")
        else:
            expect(page.get_by_role("heading", name="对照判断 · 1 / 2")).to_be_visible()
            observed.append(case_id + " accepted")
        page.keyboard.press("Escape")
    print(", ".join(observed))

    assert not contrast_requests, contrast_requests
    page.get_by_role("button", name="模型设置", exact=True).click()
    page.locator("input[type=password]").fill("temporary-fake-key")
    page.get_by_role("button", name="启用在线阅读").click()
    import_article("在线生成入口测试", passage)

    def model_response(route):
        assert route.request.headers["x-reader-key"] == "temporary-fake-key"
        assert route.request.post_data_json["text"] == passage
        route.fulfill(json=codex_results["P2"])

    page.route("**/api/contrast", model_response)
    open_check()
    page.get_by_role("button", name="使用模型 API").click()
    assert not contrast_requests
    page.get_by_role("button", name="发送选段并生成").click()
    expect(page.get_by_text("API 生成题组", exact=False)).to_be_visible()
    assert len(contrast_requests) == 1, contrast_requests
    assert not errors, errors
    browser.close()

print("KnowCheck browser workflow passed")
