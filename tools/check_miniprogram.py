"""小程序工程静态检查：在无法启动支付宝 IDE 的环境里先把低级错误挡掉。

检查项
1. app.json 声明的每个页面都必须有 .js/.axml/.json 三件套；
2. 所有 *.json 可解析；
3. 所有 *.js 通过 node --check（语法级）；
4. 所有 *.axml 标签闭合、a:for 带 a:key；
5. 页面里 onTap/onInput 绑定的方法必须在该页 .js 里定义。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MP = ROOT / "miniprogram"
NODE = None


def find_node() -> str:
    for cand in ("node", r"C:\Program Files\nodejs\node.exe"):
        try:
            subprocess.run([cand, "-v"], capture_output=True, check=True)
            return cand
        except (OSError, subprocess.CalledProcessError):
            continue
    raise SystemExit("node 不可用，无法做语法检查")


def check_json() -> list[str]:
    errs = []
    # 仓库根目录的 mini.project.json 同样必须是合法 JSON（注释会导致 IDE 静默忽略配置）
    root_cfg = ROOT / "mini.project.json"
    if root_cfg.exists():
        try:
            cfg = json.loads(root_cfg.read_text("utf-8"))
            if cfg.get("miniprogramRoot") != "miniprogram":
                errs.append("mini.project.json: miniprogramRoot 应为 'miniprogram'")
        except Exception as exc:
            errs.append(f"mini.project.json: {exc}")
    for f in MP.rglob("*.json"):
        try:
            json.loads(f.read_text("utf-8"))
        except Exception as exc:
            errs.append(f"{f.relative_to(ROOT)}: {exc}")
    return errs


def check_js(node: str) -> list[str]:
    errs = []
    for f in MP.rglob("*.js"):
        if "node_modules" in f.parts:
            continue
        proc = subprocess.run([node, "--check", str(f)], capture_output=True, text=True)
        if proc.returncode != 0:
            errs.append(f"{f.relative_to(ROOT)}: {proc.stderr.strip().splitlines()[-1] if proc.stderr else 'syntax error'}")
    return errs


TAG_RE = re.compile(r"<(/?)([a-zA-Z][\w:-]*)([^>]*?)(/?)>")


def check_axml() -> list[str]:
    errs = []
    void_tags = {"input", "image", "import", "include", "icon", "progress"}
    for f in MP.rglob("*.axml"):
        text = f.read_text("utf-8")
        stack = []
        for m in TAG_RE.finditer(text):
            closing, tag, attrs, selfclose = m.group(1), m.group(2), m.group(3), m.group(4)
            if closing:
                if not stack or stack[-1] != tag:
                    errs.append(f"{f.relative_to(ROOT)}: </{tag}> 不匹配（栈顶 {stack[-1] if stack else '空'}）")
                    break
                stack.pop()
            elif selfclose or tag in void_tags:
                continue
            else:
                stack.append(tag)
            if "a:for" in attrs and "a:key" not in attrs:
                errs.append(f"{f.relative_to(ROOT)}: a:for 缺少 a:key")
        if stack:
            errs.append(f"{f.relative_to(ROOT)}: 未闭合标签 {stack}")
    return errs


def check_upload_exclude() -> list[str]:
    """上传黑名单检查：密钥、检测入口、工具不该被送上云构建；但要保留小程序资源。"""
    errs = []
    cfg = json.loads((ROOT / "mini.project.json").read_text("utf-8"))
    exclude = set(cfg.get("uploadExclude") or [])
    if not exclude:
        errs.append("mini.project.json 缺少 uploadExclude")
    required = ["agent.py", "core/**", "tools/**", "dist/**", "logs/**"]
    if (ROOT / "apikey.txt").exists():
        required.append("apikey.txt")
    for item in required:
        if item not in exclude:
            errs.append(f"uploadExclude 未包含 {item}")
    # Qwen 角标依赖 miniprogram/assets，不能被排除
    for pattern in exclude:
        if pattern.startswith("miniprogram/assets") or pattern in ("assets", "assets/**"):
            if pattern.startswith("miniprogram/assets"):
                errs.append("uploadExclude 不能排除 miniprogram/assets（角标会 404）")

    inner = json.loads((MP / "mini.project.json").read_text("utf-8"))
    inner_exclude = set(inner.get("uploadExclude") or [])
    if "backend/**" not in inner_exclude:
        errs.append("miniprogram/mini.project.json 未排除 backend/**")
    return errs


def check_pages() -> list[str]:
    errs = []
    app = json.loads((MP / "app.json").read_text("utf-8"))
    for page in app["pages"]:
        for ext in (".js", ".axml", ".json"):
            p = MP / (page + ext)
            if not p.exists():
                errs.append(f"缺少页面文件 {p.relative_to(ROOT)}")
    # 页面事件绑定是否有对应方法
    for page in app["pages"]:
        js = (MP / (page + ".js")).read_text("utf-8")
        axml = (MP / (page + ".axml")).read_text("utf-8")
        for handler in set(re.findall(r'on(?:Tap|Input|Confirm|Change|Submit|Error|Load)="(\w+)"', axml)):
            if not re.search(r"\b" + handler + r"\s*\(", js):
                errs.append(f"{page}.axml 绑定的 {handler} 在 .js 中未定义")
    return errs


def main() -> int:
    node = find_node()
    groups = [
        ("JSON 解析", check_json()),
        ("JS 语法", check_js(node)),
        ("AXML 结构", check_axml()),
        ("页面完整性", check_pages()),
        ("上传排除规则", check_upload_exclude()),
    ]
    failed = 0
    for name, errs in groups:
        print(f"[{'PASS' if not errs else 'FAIL'}] {name}")
        for e in errs:
            print("   -", e)
        failed += len(errs)
    print("\nOK" if failed == 0 else f"\n{failed} 个问题")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
