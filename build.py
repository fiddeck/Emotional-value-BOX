"""打包交付物：dist/agent.zip + dist/product.zip，并做结构校验。

跨平台（只用标准库 zipfile），不依赖 bash/zip 命令。
    python build.py

校验项
- agent.zip 根目录必须有 agent.json / agent.py / requirements.txt / miniprogram/app.json；
- 压缩包内不得出现绝对路径、__pycache__、logs、tools；
- agent.zip <= 100 MB，product.zip <= 200 MB；
- product.zip 根目录的五个交付件齐全（agent.zip/link.md/description.pdf/demo.mp4/cover.png）。
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"

AGENT_FILES = ["agent.json", "agent.py", "requirements.txt", "README.md"]
AGENT_DIRS = ["core", "assets", "miniprogram"]
PRODUCT_FILES = ["link.md", "description.pdf", "demo.mp4", "cover.png"]
PRODUCT_OPTIONAL = ["qrcode.png"]          # link.md 里引用了二维码图片，随包附带

EXCLUDE_DIRS = {"__pycache__", ".git", "logs", "dist", "node_modules", ".idea", ".vscode"}
EXCLUDE_SUFFIX = {".pyc", ".pyo", ".DS_Store", ".swp"}
FIXED_TIME = (2026, 1, 1, 0, 0, 0)     # 固定时间戳，保证可复现


def iter_agent_entries() -> list[tuple[Path, str]]:
    entries: list[tuple[Path, str]] = []
    for name in AGENT_FILES:
        p = ROOT / name
        if p.exists():
            entries.append((p, name))
    for dirname in AGENT_DIRS:
        base = ROOT / dirname
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file():
                continue
            if any(part in EXCLUDE_DIRS for part in p.relative_to(ROOT).parts):
                continue
            if p.suffix in EXCLUDE_SUFFIX:
                continue
            entries.append((p, p.relative_to(ROOT).as_posix()))
    return entries


def add_tree(zf: zipfile.ZipFile, entries: list[tuple[Path, str]]) -> None:
    for path, arc in entries:
        info = zipfile.ZipInfo(arc, date_time=FIXED_TIME)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        zf.writestr(info, path.read_bytes())


def mb(n: int) -> str:
    return f"{n / 1024 / 1024:.2f} MB"


def main() -> int:
    DIST.mkdir(exist_ok=True)
    problems: list[str] = []

    # ---------- agent.zip ----------
    if not (ROOT / "agent.py").exists():
        problems.append("缺少 agent.py")
    agent_zip = DIST / "agent.zip"
    entries = iter_agent_entries()
    with zipfile.ZipFile(agent_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        add_tree(zf, entries)

    names = set(zipfile.ZipFile(agent_zip).namelist())
    for required in ("agent.json", "agent.py", "requirements.txt", "miniprogram/app.json"):
        if required not in names:
            problems.append(f"agent.zip 根目录缺少 {required}")
    for bad in names:
        if bad.startswith("/") or ".." in bad.split("/"):
            problems.append(f"非法路径 {bad}")
        if "__pycache__" in bad or "/tools/" in bad:
            problems.append(f"不应打包 {bad}")

    meta = json.loads((ROOT / "agent.json").read_text("utf-8"))
    if meta.get("runtime") != "python":
        problems.append(f"agent.json runtime 应为 python，实际 {meta.get('runtime')!r}")

    # ---------- product.zip ----------
    missing = [f for f in PRODUCT_FILES if not (ROOT / f).exists()]
    if missing:
        problems.append(f"product.zip 缺少交付件: {', '.join(missing)}")
    for f in PRODUCT_OPTIONAL:
        if not (ROOT / f).exists():
            print(f"[warn] 缺少可选文件 {f}")

    # mp4 已是压缩格式，直接 STORED 写入，避免无意义地 deflate 一遍 47 MB
    STORED_SUFFIX = {".mp4", ".zip", ".png", ".jpg", ".jpeg", ".pdf"}
    product_zip = DIST / "product.zip"
    with zipfile.ZipFile(product_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(agent_zip, "agent.zip", compress_type=zipfile.ZIP_STORED)
        for f in PRODUCT_FILES + PRODUCT_OPTIONAL:
            p = ROOT / f
            if not p.exists():
                continue
            info = zipfile.ZipInfo(f, date_time=FIXED_TIME)
            info.compress_type = (
                zipfile.ZIP_STORED if p.suffix.lower() in STORED_SUFFIX else zipfile.ZIP_DEFLATED
            )
            info.external_attr = 0o644 << 16
            zf.writestr(info, p.read_bytes())

    # ---------- 校验 ----------
    agent_mb = agent_zip.stat().st_size
    product_mb = product_zip.stat().st_size
    if agent_mb > 100 * 1024 * 1024:
        problems.append(f"agent.zip {mb(agent_mb)} 超过 100 MB")
    if product_mb > 200 * 1024 * 1024:
        problems.append(f"product.zip {mb(product_mb)} 超过 200 MB")

    print("=" * 62)
    print(f"agent.zip   {mb(agent_mb):>10}   {len(entries)} 个文件")
    print(f"product.zip {mb(product_mb):>10}   {len(zipfile.ZipFile(product_zip).namelist())} 个条目")
    print("=" * 62)
    print("agent.zip 根目录：")
    for n in sorted(names):
        if "/" not in n:
            print("  -", n)
    print("\nproduct.zip 根目录：")
    for n in zipfile.ZipFile(product_zip).namelist():
        print("  -", n)

    if problems:
        print("\n[FAIL]")
        for p in problems:
            print("  -", p)
        return 1
    print("\n[OK] 结构校验通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
