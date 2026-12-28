# KnowCheck 真懂了吗？

KnowCheck 是 Readapt 中的论文阅读练习。它在同一段材料中改变一个研究条件，生成两道对照题和一道新场景复测题。

打开 [在线 Demo](https://readapt-knowcheck.vercel.app/)。快速体验请打开模拟论文《术语提示能提高论文理解吗？》第 4 段「讨论」，点击「换个条件试试」和「体验离线示例」。

导入文字型 PDF、TXT 或粘贴正文。选中方法或讨论中的一个段落，选择「交给 Codex 生成」，将任务复制到对话，再导入生成的 JSON。Codex 交接和离线示例无需额外配置 API Key。

## 本机运行

需要 Python 3.11 或更新版本。已包含前端构建产物。

```sh
python -m pip install -r requirements.txt
python start.py
```

打开 [本机 Demo](http://127.0.0.1:8765/)。在项目根目录运行 python -m unittest discover -s tests 可验证后端。安装 Playwright Chromium 后，可运行 tests/knowcheck_flow.py 和 tests/knowcheck_evaluation.py run 重放浏览器测试。

## 在 Vercel 上部署

在 frontend 目录执行 pnpm install --frozen-lockfile，回到仓库根目录运行 python deploy_vercel.py --out vercel-ready，再将生成的目录部署到 Vercel。
