from pathlib import Path
import webbrowser, threading
import uvicorn
if __name__ == "__main__":
    if not (Path(__file__).parent / "frontend/dist/index.html").exists():
        raise SystemExit("请先在 frontend 目录运行 pnpm install 和 pnpm build")
    threading.Timer(1.5,lambda:webbrowser.open("http://127.0.0.1:8765")).start()
    uvicorn.run("backend.main:app",host="127.0.0.1",port=8765)
