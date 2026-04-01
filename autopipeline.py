#!/usr/bin/env python3 -u
"""
碳氢化工公众号 · 自动流水线
完成一篇文章后自动开始下一篇，不停止。

用法：python3 autopipeline.py [--start 02] [--dry-run]
"""
import os, re, sys, json, time, base64, random, subprocess, argparse
from pathlib import Path
import requests

BASE_ROOT = Path(__file__).parent
TICKET_ID = "gh_a96bfe046444"   # 碳氢化工

# FREE Gemini API
API_BASE = "https://gemini-proxy.panlongke001.workers.dev/v1"
API_KEY  = "sk-85LH6xZfQkpIjssbKZ3wQoLrNXBqL7Xm5IRlt1E0PVkQNlSC"
MODEL    = "gemini-3.1-flash-image"
IMG_SIZE = "4096x2304"

SCIFI_PREFIX = """绘制使用中文绘制成为完整的信息卡输出，尽可能的使用PUNCH的展示所有内容在一页内容！这是一个基于您提供的文章内容设计的完整信息卡片。为了达到"PUNCH"的效果，我采用了模块化设计，提炼了核心关键词，并配合了视觉符号和紧凑的排版，强调视觉冲击力和信息获取效率。关键参数: image_size="4K"

"""
SCIFI_SUFFIX = '\n严格禁止在图片任何位置出现"PUNCH"字样、无关装饰性文字、Logo、水印或品牌标识，仅保留技术标注和参数文字，4K品质。'

MAX_BYTES = 4 * 1024 * 1024

# ── 文章队列（按顺序） ──────────────────────────────────────────────
ARTICLE_QUEUE = [
    {
        "id": "02",
        "dir": "设备内部-02-精馏塔浮阀",
        "title": "精馏塔浮阀塔板：气液是怎么接触的",
        "series": "设备内部真相 · 第02期",
    },
    {
        "id": "03",
        "dir": "设备内部-03-离心泵气蚀",
        "title": "离心泵气蚀：叶轮是怎么被悄悄蚀穿的",
        "series": "设备内部真相 · 第03期",
        "topic": "离心泵气蚀现象与叶轮破坏机理",
    },
    {
        "id": "04",
        "dir": "设备内部-04-板框压滤机",
        "title": "板框压滤机：滤饼是怎么一层层堆起来的",
        "series": "设备内部真相 · 第04期",
        "topic": "板框压滤机内部结构与滤饼形成机理",
    },
    {
        "id": "E01",
        "dir": "事故原理-01-BLEVE",
        "title": "BLEVE：沸腾液体膨胀蒸气爆炸的5秒全过程",
        "series": "事故原理可视化 · 第01期",
        "topic": "BLEVE沸腾液体膨胀蒸气爆炸原理与全过程",
    },
    {
        "id": "N01",
        "dir": "新能源-01-PEM电解槽",
        "title": "PEM电解槽：质子膜是怎么把水分解的",
        "series": "新能源化工装备 · 第01期",
        "topic": "PEM质子交换膜电解水制氢装置内部结构与原理",
    },
]

# ── 图片生成 ──────────────────────────────────────────────────────
def generate_image(prompt: str, save_path: Path) -> bool:
    full = SCIFI_PREFIX + prompt + SCIFI_SUFFIX
    try:
        r = requests.post(
            f"{API_BASE}/images/generations",
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json={"model": MODEL, "prompt": full, "size": IMG_SIZE, "n": 1},
            timeout=180
        )
        r.raise_for_status()
        b64 = r.json()["data"][0]["b64_json"]
        save_path.write_bytes(base64.b64decode(b64))
        print(f"  ✅ {save_path.name} ({save_path.stat().st_size//1024}KB)", flush=True)
        return True
    except Exception as e:
        print(f"  ❌ {e}", flush=True)
        return False


def generate_all_images(article_dir: Path, steps: list):
    gen_dir = article_dir / "生图"
    gen_dir.mkdir(exist_ok=True)
    for step in steps:
        num, name = step["num"], step["name"]
        name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
        path = gen_dir / f"{num:02d}_{name_safe}.png"
        if path.exists() and path.stat().st_size > 10000:
            print(f"  ⏭  [{num:02d}] {name} (已存在)", flush=True)
            continue
        print(f"\n  [{num:02d}] {name}", flush=True)
        generate_image(step["prompt"], path)
        time.sleep(2)


# ── 图片上传 ──────────────────────────────────────────────────────
def get_cookies():
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        return {c.name: c.value for c in jar}
    except Exception as e:
        print(f"  ⚠️  cookie: {e}", flush=True)
        return {}


def compress_image(img_path: Path):
    from PIL import Image
    import io
    img = Image.open(img_path)
    if img.mode in ('RGBA', 'P', 'LA'):
        img = img.convert('RGB')
    q = 85
    while q > 50:
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=q, optimize=True)
        if len(buf.getvalue()) < MAX_BYTES:
            break
        q -= 10
    return buf.getvalue(), img_path.stem + ".jpg", "image/jpeg"


def upload_image(img_path: Path, cookies: dict, token: str) -> str:
    ticket = cookies.get("data_ticket", cookies.get("slave_sid", ""))
    ts, seq = int(time.time()), int(time.time() * 1000)
    url = (f"https://mp.weixin.qq.com/cgi-bin/filetransfer"
           f"?action=upload_material&f=json&scene=8&writetype=doublewrite&groupid=1"
           f"&ticket_id={TICKET_ID}&ticket={ticket}&svr_time={ts}&token={token}"
           f"&lang=zh_CN&seq={seq}&t={random.random():.16f}")
    headers = {
        "Referer": f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN",
        "Origin": "https://mp.weixin.qq.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }
    file_size = img_path.stat().st_size
    if file_size > MAX_BYTES:
        file_data, fname, mime = compress_image(img_path)
        print(f"    压缩: {file_size//1024}KB → {len(file_data)//1024}KB", flush=True)
    else:
        ext = img_path.suffix.lower().lstrip('.')
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}.get(ext, "image/jpeg")
        file_data = img_path.read_bytes()
        fname = img_path.name
    files = {
        "id": (None, f"p{seq}"), "name": (None, fname), "type": (None, mime),
        "lastModifiedDate": (None, "Wed Mar 18 2026 14:31:43 GMT+0800"),
        "size": (None, str(len(file_data))), "file": (fname, file_data, mime),
    }
    try:
        r = requests.post(url, files=files, cookies=cookies, headers=headers, timeout=60)
        r.raise_for_status()
        data = r.json()
        if data.get("base_resp", {}).get("ret") == 0:
            return data.get("cdn_url", "")
        print(f"    API错误: {data.get('base_resp',{})}", flush=True)
    except Exception as e:
        print(f"    上传异常: {e}", flush=True)
    return ""


def upload_all(article_dir: Path, steps: list, cookies: dict, token: str) -> dict:
    url_map_file = article_dir / "url_map.json"
    url_map = json.loads(url_map_file.read_text()) if url_map_file.exists() else {}
    gen_dir = article_dir / "生图"
    for step in steps:
        num, name = step["num"], step["name"]
        key = str(num)
        if key in url_map:
            print(f"  ⏭  [{num:02d}] {name} (已上传)", flush=True)
            continue
        name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
        img_path = gen_dir / f"{num:02d}_{name_safe}.png"
        if not img_path.exists():
            print(f"  ⚠️  [{num:02d}] 无图片", flush=True)
            continue
        print(f"  ⬆️  [{num:02d}] {name}", flush=True)
        cdn = upload_image(img_path, cookies, token)
        if cdn:
            url_map[key] = cdn
            url_map_file.write_text(json.dumps(url_map, ensure_ascii=False, indent=2))
            print(f"    ✅ {cdn[:60]}...", flush=True)
        time.sleep(0.5)
    return url_map


# ── HTML 生成（科幻蓝风格：深色头部 + 白色正文，与换热器01一致） ──────
def generate_html(topic_data: dict, steps: list, url_map: dict) -> str:
    title      = topic_data["title"]
    intro      = topic_data.get("intro", "")
    conclusion = topic_data.get("conclusion", "")
    subtitle   = topic_data.get("subtitle", "")
    opening    = topic_data.get("opening", "")
    parts = []

    # ── 文章头部 ──
    parts.append(
        f'<section style="text-align:center;margin-bottom:30px;">'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#0a0d1a 0%,#1a237e 50%,#0d47a1 100%);'
        f'padding:3px 22px;border-radius:20px;margin-bottom:16px;border:1px solid #1565c0;">'
        f'<span style="color:#64b5f6;font-size:12px;letter-spacing:3px;font-family:monospace;">AI3DTU · 工业可视化</span>'
        f'</section>'
        f'<h1 style="font-size:22px;color:#0d1117;line-height:1.5;font-weight:bold;margin-bottom:10px;">'
        f'{title}</h1>'
        f'{"<p style=\"font-size:15px;color:#1565c0;font-weight:bold;margin-bottom:8px;\">"+subtitle+"</p>" if subtitle else ""}'
        f'<p style="font-size:12px;color:#9ca3af;">AI3DTU · 工业技术可视化系列 · 2026</p>'
        f'</section>'
    )

    # ── 震撼开篇 ──
    if opening:
        parts.append(
            f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#0d1b3e 100%);'
            f'border-radius:12px;padding:24px 22px;margin-bottom:24px;border:1px solid #1565c0;">'
            f'<p style="font-size:16px;font-weight:bold;color:#ff8c42;line-height:1.7;margin:0;">{opening}</p>'
            f'</section>'
        )

    # ── 引言 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#0d1b3e 100%);'
        f'border-radius:12px;padding:20px 22px;margin-bottom:24px;border:1px solid #1565c0;">'
        f'<p style="font-size:14px;color:#90caf9;line-height:1.9;text-align:justify;">{intro}</p>'
        f'</section>'
    )

    # ── AI3DTU 推介卡 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#1a237e 0%,#0d47a1 100%);'
        f'border-radius:10px;padding:16px 20px;margin-bottom:24px;">'
        f'<p style="color:#fff;font-size:15px;font-weight:bold;margin-bottom:10px;text-align:center;">🔬 本文可视化图像由 AI3DTU 生成</p>'
        f'<section style="display:flex;gap:10px;margin-bottom:14px;flex-wrap:wrap;">'
        f'<section style="flex:1;min-width:80px;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#64b5f6;font-size:18px;margin-bottom:4px;">🏭</p>'
        f'<p style="color:#fff;font-size:11px;font-weight:bold;">工艺流程图</p>'
        f'<p style="color:#90caf9;font-size:10px;">全流程3D可视化</p>'
        f'</section>'
        f'<section style="flex:1;min-width:80px;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#ffb74d;font-size:18px;margin-bottom:4px;">🏗️</p>'
        f'<p style="color:#fff;font-size:11px;font-weight:bold;">工业沙盒</p>'
        f'<p style="color:#90caf9;font-size:10px;">游戏级园区全景</p>'
        f'</section>'
        f'<section style="flex:1;min-width:80px;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#ce93d8;font-size:18px;margin-bottom:4px;">🔩</p>'
        f'<p style="color:#fff;font-size:11px;font-weight:bold;">设备内构图</p>'
        f'<p style="color:#90caf9;font-size:10px;">剖视图/爆炸图</p>'
        f'</section>'
        f'</section>'
        f'<section style="text-align:center;">'
        f'<section style="display:inline-block;background:#fff;border-radius:20px;padding:6px 20px;">'
        f'<span style="color:#1565c0;font-size:13px;font-weight:bold;">🌐 ai3dtu.com</span>'
        f'</section>'
        f'</section>'
        f'</section>'
    )

    # ── 目录 ──
    toc_items = "".join(
        f'<p style="font-size:13px;color:#374151;line-height:2;">'
        f'<span style="color:#1565c0;font-weight:bold;">{s["num"]:02d}</span>. {s["name"]}</p>'
        for s in steps
    )
    parts.append(
        f'<section style="background:#f0f4ff;border-radius:10px;padding:16px 20px;margin-bottom:28px;border:1px solid #c5cae9;">'
        f'<p style="font-size:15px;font-weight:bold;color:#0d1117;margin-bottom:10px;">📋 流程目录</p>'
        f'<section style="columns:2;column-gap:16px;">{toc_items}</section>'
        f'</section>'
    )

    # ── 分隔线 ──
    parts.append(
        '<section style="text-align:center;margin:20px 0;">'
        '<span style="display:inline-block;width:60px;height:2px;'
        'background:linear-gradient(90deg,#1565c0,#42a5f5,#1565c0);border-radius:2px;"></span>'
        '</section>'
    )

    # ── 正文条目 ──
    for step in steps:
        num, name, desc = step["num"], step["name"], step["desc"]
        img_url = url_map.get(str(num), "")
        img_html = (
            f'<img src="{img_url}" style="max-width:100%;border-radius:8px;'
            f'box-shadow:0 4px 20px rgba(21,101,192,0.3);" />'
            if img_url else '<p style="color:#ccc;text-align:center;padding:40px 0;">（图片生成中）</p>'
        )
        parts.append(
            f'<section style="margin-bottom:44px;">'
            f'<section style="display:flex;align-items:center;margin-bottom:14px;">'
            f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#1565c0 100%);color:#64b5f6;'
            f'font-size:13px;font-weight:bold;padding:5px 15px;border-radius:20px;margin-right:12px;'
            f'white-space:nowrap;font-family:monospace;border:1px solid #1e88e5;">{num:02d}</section>'
            f'<h2 style="margin:0;padding:0;font-size:18px;color:#0d1117;line-height:1.4;font-weight:bold;">{name}</h2>'
            f'</section>'
            f'<section style="background:#f8faff;border-radius:8px;padding:14px 18px;margin-bottom:16px;'
            f'border-left:3px solid #1565c0;border:1px solid #e8eaf6;">'
            f'<p style="margin:0;font-size:14px;color:#374151;line-height:1.85;text-align:justify;">{desc}</p>'
            f'</section>'
            f'<section style="text-align:center;margin-bottom:8px;">'
            f'{img_html}'
            f'<p style="font-size:11px;color:#9ca3af;margin-top:6px;">▲ {name} · AI3DTU 科幻蓝可视化</p>'
            f'</section>'
            f'<section style="border-bottom:1px dashed #c5cae9;margin-top:22px;"></section>'
            f'</section>'
        )

    # ── 结语 ──
    if conclusion:
        parts.append(
            f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#0d1b3e 100%);'
            f'border-radius:10px;padding:20px 22px;margin-top:30px;border:1px solid #1565c0;">'
            f'<p style="color:#90caf9;font-size:14px;line-height:1.85;margin-bottom:0;">{conclusion}</p>'
            f'</section>'
        )

    # ── AI3DTU 尾部卡 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#1a237e 50%,#0d47a1 100%);'
        f'border-radius:12px;padding:26px 20px;text-align:center;margin-top:28px;border:1px solid #1e88e5;">'
        f'<p style="color:#64b5f6;font-size:12px;letter-spacing:3px;font-family:monospace;margin-bottom:10px;">AI3DTU · 工业技术可视化平台</p>'
        f'<p style="color:#fff;font-size:17px;font-weight:bold;margin-bottom:10px;">想为自己的工厂/项目定制这样的可视化？</p>'
        f'<p style="color:#90caf9;font-size:13px;line-height:1.8;margin-bottom:18px;">'
        f'AI3DTU 支持石化 · 石油 · 矿业 · 能源 · 机械 · 汽车等行业<br/>'
        f'三大模式：工艺流程图 / 工业沙盒 / 设备内构图<br/>'
        f'上传需求 → AI自动生成 → 4K高清输出</p>'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#fff 0%,#e3f2fd 100%);'
        f'border-radius:24px;padding:10px 32px;margin-bottom:14px;">'
        f'<span style="color:#1565c0;font-size:15px;font-weight:bold;">🌐 ai3dtu.com</span>'
        f'</section>'
        f'<p style="color:#42a5f5;font-size:11px;margin-top:6px;">© AI3DTU · 让工业技术可视化触手可及</p>'
        f'</section>'
    )

    return "\n".join(parts)


# ── 保存提示词 ─────────────────────────────────────────────────────
def save_prompts(article_dir: Path, topic_data: dict):
    steps = topic_data["steps"]
    lines = [
        f'# 图片提示词 - 碳氢化工 · {topic_data["title"]}', '',
        f'**风格**：钢铁工厂 / 工业橙+钢铁灰，琥珀核心',
        f'**API**：FREE API (gemini-3.1-flash-image)',
        f'**尺寸**：4096x2304 (4K 16:9)', '',
        '---', '',
        '## 前缀（SCIFI_PREFIX）', '', '```', SCIFI_PREFIX.strip(), '```', '',
        '## 后缀（SCIFI_SUFFIX）', '', '```', SCIFI_SUFFIX.strip(), '```', '', '---', '',
    ]
    for s in steps:
        num, name, prompt = s['num'], s['name'], s['prompt']
        name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
        lines += [
            f'## {num:02d} {name}', '',
            f'**文件**：`生图/{num:02d}_{name_safe}.png`', '',
            '**提示词核心**：', '```', prompt, '```', '', '---', '',
        ]
    lines.append('> 完整提示词 = SCIFI_PREFIX + 提示词核心 + SCIFI_SUFFIX')
    (article_dir / "image_prompts.md").write_text('\n'.join(lines), encoding='utf-8')
    print(f"  💾 image_prompts.md 已保存", flush=True)


# ── 获取 token ────────────────────────────────────────────────────
def get_token(cookies: dict) -> str:
    """从微信 MP 页面获取当前 token"""
    try:
        r = requests.get(
            "https://mp.weixin.qq.com/",
            cookies=cookies,
            headers={"User-Agent": "Mozilla/5.0"},
            allow_redirects=True, timeout=15
        )
        m = re.search(r'token[=\s:"\']+(\d{6,12})', r.url + r.text)
        if m:
            return m.group(1)
    except Exception as e:
        print(f"  ⚠️  token: {e}", flush=True)
    return ""


# ── 注入文章（用 opencli）────────────────────────────────────────
def inject_article(article_dir: Path, title: str, token: str) -> bool:
    html_path = article_dir / "article.html"
    if not html_path.exists():
        print(f"  ❌ article.html 不存在", flush=True)
        return False
    env = os.environ.copy()
    env["OPENCLI_BROWSER_COMMAND_TIMEOUT"] = "120000"
    cmd = ["opencli", "weixin", "publish",
           "--html", str(html_path),
           "--title", title,
           "--token", token]
    print(f"  🚀 opencli weixin publish ...", flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=150, env=env)
    print(r.stdout[-500:] if r.stdout else "", flush=True)
    if r.returncode != 0:
        print(f"  ❌ {r.stderr[-300:]}", flush=True)
        return False
    return "success" in r.stdout or "clicked" in r.stdout


# ── 单篇文章完整流程 ──────────────────────────────────────────────
def process_article(article: dict, dry_run: bool = False):
    article_dir = BASE_ROOT / article["dir"]
    article_dir.mkdir(parents=True, exist_ok=True)
    (article_dir / "生图").mkdir(exist_ok=True)
    (article_dir / "screenshots").mkdir(exist_ok=True)

    print(f"\n{'='*60}", flush=True)
    print(f"📰 {article['title']}", flush=True)
    print(f"{'='*60}", flush=True)

    # Step 1: 读取或生成 topic_data
    data_file = article_dir / "topic_data.json"
    if data_file.exists():
        topic_data = json.loads(data_file.read_text())
        print(f"📂 topic_data.json 已有 ({len(topic_data['steps'])} 步骤)", flush=True)
    else:
        print(f"⚠️  缺少 topic_data.json，跳过 {article['dir']}", flush=True)
        return False

    steps = topic_data["steps"]
    save_prompts(article_dir, topic_data)

    if dry_run:
        print(f"[dry-run] 跳过生图/上传/注入", flush=True)
        return True

    # Step 2: 生成图片
    print(f"\n🎨 生图阶段（{len(steps)} 张）", flush=True)
    generate_all_images(article_dir, steps)

    # Step 3: 上传图片
    print(f"\n⬆️  上传阶段", flush=True)
    cookies = get_cookies()
    token = get_token(cookies)
    if not token:
        print(f"  ❌ 无法获取 token，跳过上传", flush=True)
        return False
    url_map = upload_all(article_dir, steps, cookies, token)

    # Step 4: 生成 HTML
    print(f"\n📄 生成 HTML", flush=True)
    html = generate_html(topic_data, steps, url_map)
    (article_dir / "article.html").write_text(html, encoding='utf-8')
    print(f"  ✅ article.html ({len(html)} 字节)", flush=True)

    # Step 5: 注入微信编辑器
    print(f"\n🚀 注入微信编辑器", flush=True)
    ok = inject_article(article_dir, article["title"], token)
    print(f"  {'✅ 草稿已保存' if ok else '⚠️  注入完成（请手动确认）'}", flush=True)
    return True


# ── 主流程 ────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="碳氢化工公众号自动流水线")
    parser.add_argument("--start", default="02", help="从哪篇开始（id，如 02 / E01）")
    parser.add_argument("--dry-run", action="store_true", help="仅打印流程，不实际执行")
    args = parser.parse_args()

    # 找到起始位置
    queue = ARTICLE_QUEUE
    start_idx = 0
    for i, a in enumerate(queue):
        if a["id"] == args.start:
            start_idx = i
            break

    print(f"\n🏭 碳氢化工公众号自动流水线 启动", flush=True)
    print(f"   起始: {queue[start_idx]['id']} - {queue[start_idx]['title']}", flush=True)
    print(f"   队列: {len(queue) - start_idx} 篇待处理\n", flush=True)

    for article in queue[start_idx:]:
        print(f"\n⏩ 开始处理: [{article['id']}] {article['title']}", flush=True)
        try:
            ok = process_article(article, dry_run=args.dry_run)
            if ok:
                print(f"\n✅ [{article['id']}] 完成！自动进入下一篇...", flush=True)
                time.sleep(3)
            else:
                print(f"\n⚠️  [{article['id']}] 处理失败，继续下一篇", flush=True)
        except Exception as e:
            print(f"\n❌ [{article['id']}] 异常: {e}，继续下一篇", flush=True)

    print(f"\n🎉 所有文章处理完成！", flush=True)


if __name__ == "__main__":
    main()
