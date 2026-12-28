import unittest
from unittest.mock import patch
import httpx
import pymupdf
from fastapi.testclient import TestClient
from backend.main import app, guard

class ApiTests(unittest.TestCase):
    @patch("backend.main.httpx.AsyncClient.post")
    def test_contrast_uses_only_selected_passage(self, post):
        import json
        client = TestClient(app)
        body = dict(provider="OpenAI", model="test", text="事先随机分派实验组。")
        self.assertEqual(client.post("/api/contrast", json=body).status_code, 401)
        post.assert_not_called()
        result = {"status": "insufficient", "reason": "缺少具体研究情境"}
        post.return_value = httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(result)}}]})
        response = client.post("/api/contrast", json=body, headers={"X-Reader-Key": "fake-key"})
        self.assertEqual(response.json(), result)
        messages = post.call_args.kwargs["json"]["messages"]
        self.assertEqual(json.loads(messages[1]["content"]), {"段落": body["text"]})
        self.assertIn("{condition}", messages[0]["content"])

    @patch("backend.main.httpx.AsyncClient.post")
    def test_paper_quotes(self,post):
        import json
        doc=dict(provider="OpenAI",model="test",paragraphs=["两组采用相同的测试。","正确率差异为五个百分点。"])
        def call(rows):
            post.return_value=httpx.Response(200,json={"choices":[{"message":{"content":json.dumps({"items":rows})}}]})
            return TestClient(app).post("/api/paper",json=doc,headers={"X-Reader-Key":"test"})
        row=dict(kind="关键结果",paragraph=2,quote="正确率差异为五个百分点",summary="两组正确率有差异。")
        wrong=[dict(row,kind="研究方法",paragraph=1),dict(row,kind="主要贡献",quote="完全不存在的引文"),dict(row,paragraph=0)]
        self.assertEqual(call(wrong).status_code,502)
        self.assertEqual(call([row,*wrong]).json()["items"],[row])

    def test_guard(self):
        warnings=guard("低于10℃且湿度超过80%时可能下降15%","低于10℃时下降15%")
        self.assertEqual(set(warnings),{"可能","80%"})

    def test_pdf(self):
        with pymupdf.open() as doc:
            doc.new_page().insert_text((40,50),"Readapt sample")
            response=TestClient(app).post("/api/pdf",content=doc.tobytes())
        self.assertIn("Readapt sample",response.json()["text"])
        self.assertEqual(TestClient(app).post("/api/pdf",content=b"invalid").status_code,422)

    def test_invalid_strategy(self):
        r=TestClient(app).post("/api/help",json={"mode":"invalid","text":"sample","provider":"OpenAI","model":"test"})
        self.assertEqual(r.status_code,422)

    @patch("backend.main.httpx.AsyncClient.post")
    def test_personal_key(self, post):
        client=TestClient(app)
        body=dict(mode="方法拆解",level="研究生精读",provider="DeepSeek",model="test",text="Simulated study")
        self.assertEqual(client.post("/api/help",json=body).status_code,401)
        post.assert_not_called()
        headers={"X-Reader-Key":"fake-key"}
        post.return_value=httpx.Response(200,json={"choices":[{"message":{"content":'{"body":"模拟结果"}'}}]})
        response=client.post("/api/help",json=body,headers=headers)
        self.assertEqual(response.json()["body"],"模拟结果")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"],"Bearer fake-key")
        self.assertIn("研究方法",post.call_args.kwargs["json"]["messages"][0]["content"])
        self.assertIn("api.deepseek.com/",post.call_args.args[0])
        for code,expected in [(400,402),(401,502),(429,502)]:
            post.return_value=httpx.Response(code,text="Arrearage fake-key" if code==400 else "fake-key")
            r=client.post("/api/help",json=body,headers=headers)
            self.assertEqual(r.status_code,expected)
            self.assertNotIn("fake-key",r.text)
