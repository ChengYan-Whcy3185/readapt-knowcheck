"""Build and stage only the files Readapt needs on Vercel."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parent


def stage(destination: Path):
    if destination.exists():
        raise SystemExit(f"请选择一个尚未使用的部署目录：{destination}")
    pnpm = shutil.which("pnpm")
    if pnpm is None:
        raise SystemExit("请安装 pnpm 后重新运行。")
    subprocess.run(
        [pnpm, "exec", "vite", "build", "--mode", "vercel", "--outDir", "dist-vercel"],
        cwd=ROOT / "frontend",
        check=True,
    )
    for name in (
        "requirements.txt",
        "backend/main.py",
        "backend/pdf_reader.py",
        "frontend/contrast-instructions.txt",
    ):
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    shutil.copytree(ROOT / "frontend/dist-vercel", destination / "frontend/dist")
    (destination / "app.py").write_text("from backend.main import app\n", encoding="utf-8")
    (destination / ".python-version").write_text("3.12\n", encoding="utf-8")
    dependencies = [
        line.strip()
        for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    (destination / "vercel.json").write_text(
        json.dumps({
            "framework": "fastapi",
            "functions": {
                "backend/main.py": {
                    "includeFiles": "frontend/{dist/**,contrast-instructions.txt}",
                },
            },
        }, indent=2) + "\n",
        encoding="utf-8",
    )
    (destination / "pyproject.toml").write_text(
        '[project]\nname = "readapt-knowcheck"\nversion = "0.1.0"\n'
        'requires-python = ">=3.12,<3.13"\n'
        f'dependencies = {json.dumps(dependencies)}\n\n'
        '[tool.uv]\npackage = false\n\n'
        '[tool.vercel]\nentrypoint = "backend.main:app"\n\n'
        '[tool.vercel.fastapi.static]\ncdn = false\n',
        encoding="utf-8",
    )
    print(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    stage(parser.parse_args().out.resolve())
