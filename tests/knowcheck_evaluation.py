"""Capture the actual Codex prompt, replay saved outputs and rehearse the offline demo."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from time import perf_counter

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs" / "KnowCheck-evaluation"
BASE_URL = os.getenv("READAPT_TEST_URL", "http://127.0.0.1:8765")


class Reader:
    def __init__(self, page):
        self.page = page
        page.set_default_timeout(6000)
        self.model_requests = []
        self.errors = []
        page.on("request", self.record_request)
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.goto(BASE_URL, wait_until="domcontentloaded")

    def record_request(self, request):
        if "/api/contrast" in request.url:
            self.model_requests.append(request.url)

    def button(self, name):
        return self.page.get_by_role("button", name=name, exact=True)

    def import_passage(self, title, text):
        self.button("＋ 导入文章").click()
        self.page.get_by_placeholder("输入文章标题").fill(title)
        self.page.get_by_placeholder("粘贴正文，按换行分段").fill(text)
        self.button("开始阅读").click()
        expect(self.page.get_by_role("heading", name=title, exact=True)).to_be_visible()

    def open_quiz(self):
        self.button("换个条件试试 · 真懂了吗？ →").click()

    def close_quiz(self):
        self.page.keyboard.press("Escape")
        expect(self.page.locator(".mask")).to_be_hidden()

    def prompt(self):
        return self.page.get_by_label("1. 复制任务并发给当前 Codex 对话").input_value()

    def paste_payload(self, payload):
        self.page.get_by_label("粘贴题组 JSON", exact=True).fill(payload)
        self.button("导入粘贴的题组").click()

    def answer(self, option, confidence):
        self.page.get_by_role("radio", name=option, exact=True).check()
        self.page.get_by_role("radio", name=confidence, exact=True).check()
        self.button("提交判断").click()

    def screenshot(self, path):
        if path:
            self.page.locator(".dialog").screenshot(path=str(path))


def capture(reader, cases, out):
    for case in cases:
        reader.import_passage(case["title"], case["text"])
        reader.open_quiz()
        prompt = reader.prompt()
        assert json.dumps(case["text"], ensure_ascii=False) == prompt.splitlines()[-1]
        (out / f'{case["id"]}-prompt.txt').write_text(prompt + "\n", encoding="utf-8")
        reader.close_quiz()


def replay(reader, case, source, out):
    name = case["id"]
    raw = (source / f"{name}-response.json").read_text(encoding="utf-8")
    response = json.loads(raw)
    reader.import_passage(case["title"], case["text"])
    reader.open_quiz()
    prompt = reader.prompt() + "\n"
    assert (source / f"{name}-prompt.txt").read_text(encoding="utf-8") == prompt
    start = perf_counter()
    if name == "S1":
        reader.page.get_by_label("2. 导入题组文件或粘贴 JSON").set_input_files(source / f"{name}-response.json")
    else:
        reader.paste_payload(raw)
    expect(reader.page.get_by_role("heading", name="对照判断 · 1 / 2")).to_be_visible()
    imported = perf_counter()
    reader.answer(response["options"][response["answers"][0]], "有点把握")
    expect(reader.page.get_by_text("参考判断", exact=False)).to_have_count(0)
    wrong_answer = response["options"][(response["answers"][1] + 1) % 3]
    reader.answer(wrong_answer, "很有把握")
    expect(reader.page.locator(".case-pair mark")).to_have_text(response["conditions"])
    expect(reader.page.get_by_text("有一道你很有把握的题答错了。", exact=False)).to_be_visible()
    reader.screenshot(out / f"{name}-feedback.png" if out else None)
    reader.button("做一道新场景题").click()
    transfer = response["transfer"]
    reader.answer(transfer["options"][transfer["answer"]], "有点把握")
    expect(reader.page.get_by_text("答对 · 有点把握", exact=True)).to_be_visible()
    reader.button("返回原文并高亮").click()
    expect(reader.page.locator("p.active mark")).to_have_text(response["quote"])
    return {
        "id": name,
        "method": "file" if name == "S1" else "paste",
        "imported": True,
        "feedback_transfer_and_quote": True,
        "import_ui_seconds": round(imported - start, 3),
        "prompt_sha256": sha256(prompt.encode("utf-8")).hexdigest(),
    }


def controlled_defects(reader, case, source):
    original = json.loads((source / "S1-response.json").read_text(encoding="utf-8"))
    reader.import_passage(case["title"], case["text"])
    records = []
    for name in ("wrong_quote", "duplicate_option", "second_slot", "wrong_answer", "unrelated_transfer"):
        sample = deepcopy(original)
        match name:
            case "wrong_quote":
                sample["quote"] += "这段文字不在材料中。"
            case "duplicate_option":
                sample["options"][1] = sample["options"][0]
            case "second_slot":
                sample["scenario"] += "条件为{condition}。"
            case "wrong_answer":
                sample["answers"][0] = (sample["answers"][0] + 1) % 3
            case "unrelated_transfer":
                sample["transfer"] = {
                    "scenario": "一辆车以每小时六十千米的恒定速度行驶了两小时。",
                    "question": "车辆行驶了多远？",
                    "options": ["六十千米", "一百二十千米", "一百八十千米"],
                    "answer": 1,
                    "explanation": "路程等于速度乘以时间。",
                }
        reader.open_quiz()
        reader.paste_payload(json.dumps(sample, ensure_ascii=False))
        if name in {"wrong_quote", "duplicate_option", "second_slot"}:
            alert = reader.page.get_by_role("alert")
            expect(alert).to_be_visible()
            records.append({"defect": name, "browser": "blocked", "message": alert.inner_text()})
        else:
            expect(reader.page.get_by_role("heading", name="对照判断 · 1 / 2")).to_be_visible()
            records.append({"defect": name, "browser": "accepted", "needs_semantic_review": True})
        reader.close_quiz()
    return records


def rehearse(reader, out):
    page = reader.page
    start = perf_counter()
    steps = {}
    page.get_by_role("button", name="术语提示能提高论文理解吗？").click()
    page.locator("#p3").click()
    reader.open_quiz()
    reader.button("体验离线示例").click()
    expect(page.get_by_role("heading", name="对照判断 · 1 / 2")).to_be_visible()
    steps["open_seconds"] = round(perf_counter() - start, 2)
    reader.screenshot(out / "demo-question.png" if out else None)
    reader.answer("可能解释部分差异", "很有把握")
    reader.answer("可能解释部分差异", "很有把握")
    expect(page.get_by_text("有一道你很有把握的题答错了。", exact=False)).to_be_visible()
    steps["feedback_seconds"] = round(perf_counter() - start, 2)
    reader.screenshot(out / "demo-feedback.png" if out else None)
    reader.button("做一道新场景题").click()
    reader.answer("不能，原有节能习惯可能影响报名和用电量", "很有把握")
    expect(page.get_by_role("heading", name="复测结果")).to_be_visible()
    steps["transfer_seconds"] = round(perf_counter() - start, 2)
    reader.screenshot(out / "demo-transfer.png" if out else None)
    reader.button("返回原文并高亮").click()
    expect(page.locator("p.active mark")).to_have_text("参与者自行选择是否使用提示")
    steps["source_seconds"] = round(perf_counter() - start, 2)
    assert steps["source_seconds"] < 90
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["capture", "run"])
    parser.add_argument("--source", type=Path, default=EVIDENCE)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.operation == "capture" and args.out is None:
        parser.error("capture requires --out")
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
    cases = json.loads((ROOT / "docs/KnowCheck-fresh-cases.json").read_text(encoding="utf-8"))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        reader = Reader(browser.new_page(viewport={"width": 1400, "height": 960}))
        if args.operation == "capture":
            capture(reader, cases, args.out)
            print(f"Captured {len(cases)} prompts from Readapt.")
        else:
            result = {
                "cases": [replay(reader, case, args.source, args.out) for case in cases],
                "controlled_defects": controlled_defects(reader, cases[0], args.source),
                "rehearsal": rehearse(reader, args.out),
            }
            result["browser_model_requests"] = len(reader.model_requests)
            assert not reader.model_requests and not reader.errors, (reader.model_requests, reader.errors)
            result_text = json.dumps(result, ensure_ascii=False, indent=2)
            if args.out:
                (args.out / "browser-results.json").write_text(result_text + "\n", encoding="utf-8")
            print(result_text)
        browser.close()


if __name__ == "__main__":
    main()
