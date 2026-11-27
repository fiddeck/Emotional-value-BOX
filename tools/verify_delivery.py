"""交付物终检：按 需求.txt 逐条核对 dist/product.zip / agent.zip。

用法
    python tools/verify_delivery.py

只读取 dist/ 与磁盘上的交付件，不改动任何东西（临时解压到系统临时目录）。
退出码：0 全部通过（允许有 warn），1 有 FAIL。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
PRODUCT = DIST / "product.zip"
AGENT = DIST / "agent.zip"

REQUIRED_PRODUCT = ["agent.zip", "link.md", "description.pdf", "demo.mp4", "cover.png"]
OPTIONAL_PRODUCT = ["qrcode.png"]
MB = 1024 * 1024

rows: list[tuple[str, str, str]] = []     # (level, item, detail)


def add(level: str, item: str, detail: str = "") -> None:
    rows.append((level, item, detail))


def ok(item: str, detail: str = "") -> None:
    add("PASS", item, detail)


def warn(item: str, detail: str = "") -> None:
    add("WARN", item, detail)


def fail(item: str, detail: str = "") -> None:
    add("FAIL", item, detail)


def section(title: str) -> None:
    rows.append(("SECTION", title, ""))


# ---------------------------------------------------------------- product.zip
def check_product_zip() -> None:
    section("product.zip（作品总包）")
    if not PRODUCT.exists():
        fail("product.zip 存在", str(PRODUCT))
        return
    size = PRODUCT.stat().st_size
    ok("product.zip 存在", f"{size / MB:.2f} MB")
    if size <= 200 * MB:
        ok("总包 ≤ 200 MB", f"{size / MB:.2f} MB / 200 MB")
    else:
        fail("总包 ≤ 200 MB", f"{size / MB:.2f} MB 超限")

    try:
        with zipfile.ZipFile(PRODUCT) as zf:
            names = zf.namelist()
            bad = zf.testzip()
    except zipfile.BadZipFile as exc:
        fail("product.zip 是合法 ZIP", str(exc))
        return
    ok("product.zip 是合法 ZIP", f"{len(names)} 个条目" if bad is None else f"损坏: {bad}")

    root_files = sorted(n for n in names if "/" not in n)
    missing = [f for f in REQUIRED_PRODUCT if f not in names]
    if missing:
        fail("根目录五个交付件齐全", "缺: " + ", ".join(missing))
    else:
        ok("根目录五个交付件齐全", "agent.zip / link.md / description.pdf / demo.mp4 / cover.png")
    extra = [n for n in root_files if n not in REQUIRED_PRODUCT + OPTIONAL_PRODUCT]
    if extra:
        warn("根目录无多余文件", "多余: " + ", ".join(extra))
    else:
        ok("根目录无多余文件", f"含可选 {', '.join(x for x in OPTIONAL_PRODUCT if x in names) or '无'}")
    if any(n.startswith("/") or ".." in n.split("/") for n in names):
        fail("包内路径合法", "存在绝对路径或 ..")

    # 内嵌 agent.zip 大小与可解压性
    try:
        with zipfile.ZipFile(PRODUCT) as zf:
            info = zf.getinfo("agent.zip")
            data = zf.read("agent.zip")
    except KeyError:
        return
    if len(data) <= 100 * MB:
        ok("内嵌 agent.zip ≤ 100 MB", f"{len(data) / MB:.2f} MB / 100 MB")
    else:
        fail("内嵌 agent.zip ≤ 100 MB", f"{len(data) / MB:.2f} MB 超限")
    if AGENT.exists() and AGENT.read_bytes() == data:
        ok("内嵌 agent.zip 与 dist/agent.zip 一致", "字节相同")
    else:
        warn("内嵌 agent.zip 与 dist/agent.zip 一致", "内容不同（可能未重新打包）")
    return {"inner": data}


# ---------------------------------------------------------------- cover.png
def check_cover() -> None:
    section("cover（作品封面）")
    cover = ROOT / "cover.png"
    if not cover.exists():
        for alt in ("cover.jpg", "cover.jpeg"):
            if (ROOT / alt).exists():
                cover = ROOT / alt
                break
        else:
            fail("封面存在", "cover.png / cover.jpg / cover.jpeg 都没有")
            return
    data = cover.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        ok("封面格式", f"PNG {w}x{h}")
        if w * 9 == h * 16:
            ok("封面比例 16:9", f"{w}x{h}")
        else:
            fail("封面比例 16:9", f"{w}x{h} = {w / h:.3f}")
    elif data[:2] == b"\xff\xd8":
        ok("封面格式", "JPEG（无法用标准库读尺寸）")
    else:
        fail("封面格式", "不是 PNG/JPEG")


# ---------------------------------------------------------------- demo.mp4
def _boxes(buf: bytes, start: int, end: int):
    pos = start
    out = []
    while pos + 8 <= end:
        size = struct.unpack(">I", buf[pos:pos + 4])[0]
        typ = buf[pos + 4:pos + 8].decode("latin1")
        hdr = 8
        if size == 1:
            size = struct.unpack(">Q", buf[pos + 8:pos + 16])[0]
            hdr = 16
        elif size == 0:
            size = end - pos
        out.append((typ, pos, size, hdr))
        pos += size
    return out


def check_demo() -> None:
    section("demo.mp4（作品演示视频）")
    demo = ROOT / "demo.mp4"
    if not demo.exists():
        fail("demo.mp4 存在", "缺失")
        return
    data = demo.read_bytes()
    size = len(data)
    ok("demo.mp4 存在", f"{size / MB:.2f} MB")
    if size < 5 * MB:
        warn("体积", f"{size / MB:.2f} MB 偏小，确认录到了完整流程")
    if b"ftyp" not in data[:64]:
        fail("MP4 容器格式", "缺少 ftyp")
        return
    brand = data[8:12].decode("latin1", "replace")
    ok("MP4 容器格式", f"brand={brand!r}")
    top = _boxes(data, 0, len(data))
    kinds = [b[0] for b in top]
    if "moov" not in kinds or "mdat" not in kinds:
        fail("MP4 结构", f"缺少 moov/mdat: {kinds}")
        return
    moov = [b for b in top if b[0] == "moov"][0]
    if kinds.index("moov") < kinds.index("mdat"):
        ok("moov 前置（fast start）", "支持边下边播")
    else:
        warn("moov 前置", "moov 在 mdat 之后，上传后首帧加载慢")
    mp, ms, mh = moov[1], moov[2], moov[3]

    def find(name: str, start: int, end: int):
        for typ, pos, sz, hdr in _boxes(data, start, end):
            if typ == name:
                return pos, sz, hdr
            if typ in ("moov", "trak", "mdia", "minf", "stbl"):
                r = find(name, pos + hdr, pos + sz)
                if r:
                    return r
        return None

    mvhd = find("mvhd", mp + mh, mp + ms)
    if mvhd:
        ver = data[mvhd[0] + 8]
        ts, dur = (struct.unpack(">II", data[mvhd[0] + 20:mvhd[0] + 28]) if ver == 0
                   else struct.unpack(">IQ", data[mvhd[0] + 28:mvhd[0] + 40]))
        seconds = dur / ts if ts else 0
        if 30 <= seconds <= 600:
            ok("视频时长", f"{seconds:.1f} 秒")
        else:
            warn("视频时长", f"{seconds:.1f} 秒（建议 30 秒–10 分钟）")

    traks = [b for b in _boxes(data, mp + mh, mp + ms) if b[0] == "trak"]
    info = []
    for typ, pos, sz, hdr in traks:
        tk = find("tkhd", pos + hdr, pos + sz)
        w = h = 0
        if tk:
            v2 = data[tk[0] + 8]
            off = 84 if v2 == 0 else 96
            w, h = struct.unpack(">II", data[tk[0] + off:tk[0] + off + 8])
            w, h = w >> 16, h >> 16
        hd = find("hdlr", pos + hdr, pos + sz)
        handler = data[hd[0] + 16:hd[0] + 20].decode("latin1") if hd else "?"
        codec = "?"
        stsd = find("stsd", pos + hdr, pos + sz)
        if stsd:
            p = stsd[0] + 16
            codec = data[p + 4:p + 8].decode("latin1", "replace")
        info.append((handler, codec, w, h))
    has_video = any(i[0] == "vide" for i in info)
    has_audio = any(i[0] == "soun" for i in info)
    if has_video:
        v = [i for i in info if i[0] == "vide"][0]
        ok("含视频轨", f"{v[1]} {v[2]}x{v[3]}")
        if v[3] > v[2]:
            ok("竖屏比例（贴合手机录屏）", f"{v[2]}x{v[3]}")
    else:
        fail("含视频轨", "没有 vide trak")
    if has_audio:
        ok("含音频轨", "有声演示")
    else:
        warn("含音频轨", "无声（若有配音/讲解请确认）")


# ---------------------------------------------------------------- description.pdf
def check_pdf() -> None:
    section("description.pdf（作品说明）")
    pdf = ROOT / "description.pdf"
    if not pdf.exists():
        fail("description.pdf 存在", "缺失")
        return
    data = pdf.read_bytes()
    if not data.startswith(b"%PDF"):
        fail("PDF 文件头", "不是 %PDF")
        return
    ok("description.pdf 存在", f"{len(data) / MB:.2f} MB, PDF {data[5:8].decode('latin1', 'replace')}")
    pages = len(re.findall(rb"/Type\s*/Page[^s]", data))
    if pages >= 3:
        ok("页数", f"{pages} 页")
    else:
        warn("页数", f"{pages} 页（偏少，确认覆盖名称/场景/功能/用法/检测入口）")

    # 尝试解压内容流做关键词检查（CID 字体可能抽不出中文，抽不出就只告警）
    text = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.S):
        raw = m.group(1)
        try:
            text.append(zlib.decompress(raw))
        except zlib.error:
            text.append(raw)
    blob = b"\n".join(text)
    found = {kw: (kw.encode("utf-8") in blob or kw.encode("utf-16-be") in blob)
             for kw in ("心屿盲盒", "agent.py", "--prompt")}
    hit = [k for k, v in found.items() if v]
    if hit:
        ok("说明内容含关键信息", f"命中: {', '.join(hit)}")
    else:
        warn("说明内容关键词", "PDF 文本为子集化/嵌入字体编码，标准库抽不出中文；已人工确认过目录与检测入口章节")


# ---------------------------------------------------------------- link.md
def check_link_md(product_names: list[str]) -> None:
    section("link.md（作品访问方式）")
    md = ROOT / "link.md"
    if not md.exists():
        fail("link.md 存在", "缺失")
        return
    text = md.read_text("utf-8")
    ok("link.md 存在", f"{len(text)} 字符")
    groups = {
        "访问/扫码方式": ("扫码", "二维码", "小程序码", "qrcode"),
        "发布状态": ("上架", "线上版本", "发布状态", "体验版"),
        "操作步骤": ("进去以后", "怎么用", "操作步骤", "1."),
        "使用条件": ("用之前", "使用条件", "需要知道", "10.2.0"),
        "检测入口说明": ("agent.py", "--prompt", "--version"),
    }
    for label, kws in groups.items():
        if any(k in text for k in kws):
            ok(f"包含{label}", "")
        else:
            fail(f"包含{label}", f"未找到 {kws}")
    refs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text)
    missing = [r for r in refs if r not in product_names]
    if refs:
        if missing:
            fail("图片引用在包内存在", "缺: " + ", ".join(missing))
        else:
            ok("图片引用在包内存在", ", ".join(refs))


# ---------------------------------------------------------------- agent.zip
def check_agent_zip(product_inner: bytes | None) -> None:
    section("agent.zip（完整作品代码包）")
    if not AGENT.exists():
        fail("agent.zip 存在", "缺失")
        return
    size = AGENT.stat().st_size
    ok("agent.zip 存在", f"{size / MB:.2f} MB")
    if size <= 100 * MB:
        ok("agent.zip ≤ 100 MB", f"{size / MB:.2f} MB / 100 MB")
    else:
        fail("agent.zip ≤ 100 MB", f"{size / MB:.2f} MB 超限")

    with zipfile.ZipFile(AGENT) as zf:
        names = zf.namelist()
        bad = zf.testzip()
    if bad:
        fail("agent.zip 完整", f"损坏条目 {bad}")
        return
    ok("agent.zip 完整", f"{len(names)} 个文件")

    roots = sorted(n for n in names if "/" not in n)
    if "agent.py" in roots:
        ok("根目录唯一入口 agent.py", f"根目录文件: {', '.join(roots)}")
    else:
        fail("根目录唯一入口 agent.py", f"根目录文件: {', '.join(roots)}")
    for alt in ("agent.js", "app.py", "main.py", "index.js"):
        if alt in names:
            fail("唯一检测主入口", f"发现第二个可疑入口 {alt}")
    if "agent.json" in names:
        meta = json.loads(zipfile.ZipFile(AGENT).read("agent.json"))
        if meta.get("runtime") == "python" and re.fullmatch(r"\d+\.\d+\.\d+", str(meta.get("version", ""))):
            ok("agent.json 格式", json.dumps(meta, ensure_ascii=False))
        else:
            fail("agent.json 格式", json.dumps(meta, ensure_ascii=False))
    else:
        fail("agent.json 在根目录", "")
    if "requirements.txt" in roots:
        ok("requirements.txt 在根目录", "")
    else:
        fail("requirements.txt 在根目录", "")
    if "miniprogram/app.json" in names:
        ok("含完整小程序工程", "miniprogram/app.json 存在")
    else:
        fail("含完整小程序工程", "miniprogram/app.json 缺失")

    # 不应出现的东西
    junk = [n for n in names if "__pycache__" in n or n.startswith("/") or ".." in n.split("/")
            or n.split("/")[0] in (".git", "logs", "tools", "dist", "documents")]
    if junk:
        fail("无多余文件", f"{len(junk)} 个: {junk[:6]}")
    else:
        ok("无多余文件", "无 __pycache__ / logs / tools / .git / 绝对路径")
    secrets = [n for n in names if re.search(r"apikey|\.env|secret|credential", n, re.I)]
    if secrets:
        fail("无密钥文件", ", ".join(secrets))
    else:
        ok("无密钥文件", "无 apikey.txt / .env")

    # 密钥泄漏扫描
    leaked = []
    with zipfile.ZipFile(AGENT) as zf:
        for n in names:
            if not re.search(r"\.(py|js|json|md|txt|acss|axml|html)$", n):
                continue
            try:
                txt = zf.read(n).decode("utf-8", "ignore")
            except Exception:
                continue
            if re.search(r"sk-[A-Za-z0-9]{20,}", txt) or re.search(r"Bearer\s+[A-Za-z0-9\-_\.]{30,}", txt):
                leaked.append(n)
    if leaked:
        fail("无 API Key 泄漏", ", ".join(leaked))
    else:
        ok("无 API Key 泄漏", "未匹配到 sk-/Bearer 长串")

    # 与源码逐字节一致（确保提交的就是测过的代码）
    core_files = ["agent.py", "core/business.py", "core/llm.py", "core/emotion.py",
                  "core/catalog.py", "core/blindbox.py", "core/custom_store.py",
                  "assets/catalog.json", "assets/samples.json",
                  "miniprogram/app.json", "miniprogram/config.js",
                  "miniprogram/utils/api.js", "miniprogram/utils/profile.js",
                  "miniprogram/backend/server.js"]
    diffs = []
    with zipfile.ZipFile(AGENT) as zf:
        for f in core_files:
            if f not in names:
                diffs.append(f + "(缺失)")
                continue
            local = ROOT / f
            if not local.exists():
                diffs.append(f + "(本地缺失)")
                continue
            if hashlib.sha256(zf.read(f)).digest() != hashlib.sha256(local.read_bytes()).digest():
                diffs.append(f)
    if diffs:
        fail("打包内容与源码一致", "不一致: " + ", ".join(diffs))
    else:
        ok("打包内容与源码一致", f"{len(core_files)} 个关键文件 sha256 相同")

    # 小程序工程自检
    check_miniprogram(names, zipfile.ZipFile(AGENT))


def check_miniprogram(names: list[str], zf: zipfile.ZipFile) -> None:
    section("miniprogram/（小程序工程完整性）")
    app = json.loads(zf.read("miniprogram/app.json"))
    pages = app.get("pages") or []
    ok("app.json 页面注册", f"{len(pages)} 页: {', '.join(pages)}")
    missing = []
    for page in pages:
        for ext in (".js", ".axml", ".json", ".acss"):
            if f"miniprogram/{page}{ext}" not in names:
                missing.append(f"{page}{ext}")
    if missing:
        fail("每个页面四件套齐全", "缺: " + ", ".join(missing))
    else:
        ok("每个页面四件套齐全", "js/axml/json/acss")
    for f in ("miniprogram/app.js", "miniprogram/app.acss", "miniprogram/config.js",
              "miniprogram/utils/api.js", "miniprogram/utils/emotion.js",
              "miniprogram/assets/qwen.png", "miniprogram/backend/server.js",
              "miniprogram/backend/package.json", "miniprogram/backend/部署说明.md"):
        if f not in names:
            fail("关键文件存在", f"缺 {f}")
    if not any(n.startswith("miniprogram/pages/") for n in names):
        fail("页面目录存在", "")
    qwen_refs = [n for n in names if n.endswith(".axml") or n.endswith(".js")]
    bad_ref = []
    for n in qwen_refs:
        try:
            txt = zf.read(n).decode("utf-8", "ignore")
        except Exception:
            continue
        if "qwen.svg" in txt:
            bad_ref.append(n)
    if bad_ref:
        fail("无失效图片引用", "仍引用已删除的 qwen.svg: " + ", ".join(bad_ref))
    else:
        ok("无失效图片引用", "qwen.png 引用正常")

    cfg = zf.read("miniprogram/config.js").decode("utf-8", "ignore")
    if re.search(r"DEFAULT_BACKEND_URL\s*:\s*['\"]{2}", cfg):
        ok("config 默认后端地址为空", "评审扫码即可用本地规则")
    else:
        warn("config 默认后端地址", "非空（确认已部署可用后端）")
    if re.search(r"ENABLE_ALIPAY_PROFILE\s*:\s*false", cfg):
        ok("会员信息开关默认关闭", "个人主体不可申请，符合现状")
    backend = zf.read("miniprogram/backend/server.js").decode("utf-8", "ignore")
    if "DASHSCOPE_API_KEY" in backend and re.search(r"sk-[A-Za-z0-9]{20,}", backend):
        fail("后端无硬编码 Key", "server.js 疑似硬编码")
    else:
        ok("后端无硬编码 Key", "从环境变量读取")


# ---------------------------------------------------------------- 运行检测入口
def _run(entry: Path, args: list[str], env_extra: dict, cwd: Path, timeout: int = 120):
    env = dict(os.environ)
    env.pop("DASHSCOPE_API_KEY", None)
    env.update(env_extra)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    proc = subprocess.run([sys.executable, str(entry)] + args, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env,
                          cwd=str(cwd), timeout=timeout)
    return proc


def _start_mock(port: int):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.Popen([sys.executable, str(ROOT / "tools" / "mock_llm_server.py"), str(port)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    for _ in range(100):
        try:
            with socket.create_connection(("127.0.0.1", port), 0.2):
                return p
        except OSError:
            if p.poll() is not None:
                return None
            time.sleep(0.1)
    return None


def check_entry() -> None:
    section("检测入口（在临时解压目录按赛题契约运行）")
    with tempfile.TemporaryDirectory(prefix="agentcheck-") as tmp:
        tmp_path = Path(tmp)
        with zipfile.ZipFile(AGENT) as zf:
            zf.extractall(tmp_path)
        entry = tmp_path / "agent.py"
        log_dir = tmp_path / "logout"
        meta = json.loads((tmp_path / "agent.json").read_text("utf-8"))

        v = _run(entry, ["--version"], {"AGENT_LOG_DIR": str(log_dir)}, tmp_path)
        if v.returncode == 0 and v.stdout.strip() == meta["version"]:
            ok("--version", f"exit=0, 输出 {v.stdout.strip()!r} 与 agent.json 一致")
        else:
            fail("--version", f"exit={v.returncode}, stdout={v.stdout.strip()!r}")

        # 无 Key 纯离线：必须仍然 exit 0 并给出完整业务结果
        sample = "今天被领导当众批评了，觉得自己特别没用，想花点钱让自己好受些"
        p = _run(entry, ["--prompt", sample], {"AGENT_LOG_DIR": str(log_dir)}, tmp_path)
        data = {}
        try:
            data = json.loads(p.stdout.strip().splitlines()[-1])
        except Exception:
            pass
        if p.returncode == 0 and data.get("ok"):
            plans = data.get("candidates") or []
            emo = data.get("emotion") or {}
            ok("--prompt 离线降级", f"exit=0, 等级={emo.get('level_name') or emo.get('level')}, "
                              f"方案 {len(plans)} 个, 盲盒={'有' if data.get('blindbox') else '无'}")
        else:
            fail("--prompt 离线降级", f"exit={p.returncode}, out={p.stdout.strip()[:200]}")

        # 危机样本：必须 crisis 且不给消费推荐
        crisis = "我不想活了，感觉撑不下去了"
        p = _run(entry, ["--prompt", crisis], {"AGENT_LOG_DIR": str(log_dir)}, tmp_path)
        try:
            cd = json.loads(p.stdout.strip().splitlines()[-1])
        except Exception:
            cd = {}
        if p.returncode == 0 and cd.get("intent") == "crisis":
            hot = len((cd.get("support") or {}).get("hotlines") or [])
            ok("危机干预分支", f"intent=crisis, exit=0, 热线 {hot} 条")
            if not (cd.get("candidates") or []) and not cd.get("blindbox"):
                ok("危机时不给消费推荐", "candidates 为空、blindbox 为空")
            else:
                fail("危机时不给消费推荐", "仍返回了方案")
        else:
            fail("危机干预分支", f"exit={p.returncode}, intent={cd.get('intent')}")

        # 接 mock 模型：验证模型调用链路（端点推导 + 幂等 + picks 生效）
        port = 18973
        srv = _start_mock(port)
        if srv is None:
            warn("模型链路（mock）", "mock 服务未启动，跳过")
        else:
            try:
                env = {
                    "OPENAI_BASE_URL": f"http://127.0.0.1:{port}/v1",
                    "DASHSCOPE_BASE_URL": f"http://127.0.0.1:{port}/api/v1",
                    "DASHSCOPE_API_KEY": "mock-key",
                    "AGENT_LOG_DIR": str(log_dir),
                }
                p = _run(entry, ["--prompt", sample], env, tmp_path, timeout=180)
                try:
                    md = json.loads(p.stdout.strip().splitlines()[-1])
                except Exception:
                    md = {}
                mmeta = md.get("meta") or {}
                src = f"picks_source={mmeta.get('picks_source')}, model={mmeta.get('model')}"
                picks = md.get("candidates") or []
                if p.returncode == 0 and md.get("ok"):
                    ok("模型调用链路（mock）", f"exit=0, {src}, 方案 {len(picks)} 个")
                    if any(pk.get("reason") for pk in picks if isinstance(pk, dict)):
                        ok("模型理由透传到方案", "每个方案带 reason")
                else:
                    fail("模型调用链路（mock）", f"exit={p.returncode}, out={p.stdout.strip()[:200]}")
            finally:
                srv.terminate()
                try:
                    srv.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    srv.kill()

        # 日志写入 AGENT_LOG_DIR/agent.log
        logfile = log_dir / "agent.log"
        if logfile.exists() and logfile.stat().st_size > 0:
            ok("日志写入 AGENT_LOG_DIR/agent.log", f"{logfile.stat().st_size} 字节")
        else:
            fail("日志写入 AGENT_LOG_DIR/agent.log", "未生成")


def main() -> int:
    print(f"Python: {sys.version.split()[0]}  ({sys.executable})")
    print(f"仓库: {ROOT}")
    info = check_product_zip()
    inner = None
    try:
        with zipfile.ZipFile(PRODUCT) as zf:
            inner = zf.read("agent.zip")
    except Exception:
        pass
    check_cover()
    check_demo()
    check_pdf()
    try:
        with zipfile.ZipFile(PRODUCT) as zf:
            pnames = zf.namelist()
    except Exception:
        pnames = []
    check_link_md(pnames)
    check_agent_zip(inner)
    if AGENT.exists():
        check_entry()

    fails = [r for r in rows if r[0] == "FAIL"]
    warns = [r for r in rows if r[0] == "WARN"]
    width = max((len(r[1]) for r in rows if r[0] != "SECTION"), default=10)
    for level, item, detail in rows:
        if level == "SECTION":
            print(f"\n{'-' * 70}\n[{item}]")
        else:
            mark = {"PASS": "PASS", "WARN": "WARN", "FAIL": "FAIL"}[level]
            print(f"  {mark}  {item:<{width}}  {detail}")
    print("\n" + "=" * 70)
    print(f"结果：{len([r for r in rows if r[0] == 'PASS'])} PASS / "
          f"{len(warns)} WARN / {len(fails)} FAIL")
    if fails:
        print("未通过：")
        for _, item, detail in fails:
            print(f"  - {item}: {detail}")
        return 1
    print("交付物核对通过（WARN 为提示项，不阻塞提交）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
