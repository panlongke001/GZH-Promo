#!/usr/bin/env python3 -u
"""
文生图发布公众号文章 - AI3DTU引流
用法：python3 text2img_wechat.py --topic "集成电路芯片工艺流程" --inject
"""
import os, re, sys, time, json, random, argparse
from pathlib import Path
import requests

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
URL_MAP_FILE = BASE_DIR / "url_map.json"

# ── 配置 ─────────────────────────────────────────────
TICKET_ID     = "gh_cca6cbb2967d"
GRSAI_BASE    = "https://grsai.dakka.com.cn"
GRSAI_KEY     = "YOUR_GRSAI_API_KEY"
GRSAI_MODEL   = "nano-banana-2"
IMAGE_SIZE    = "4K"
ASPECT_RATIO  = "16:9"
CLAUDE_MODEL  = "claude-sonnet-4-6"

def _get_anthropic_client():
    import anthropic
    return anthropic.Anthropic()

ANTHROPIC_CLIENT = None  # lazy init

GRSAI_HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {GRSAI_KEY}",
}

SCIFI_PREFIX = """绘制使用中文绘制成为完整的信息卡输出，尽可能的使用PUNCH的展示所有内容在一页内容！这是一个基于您提供的文章内容设计的完整信息卡片。为了达到"PUNCH"的效果，我采用了模块化设计，提炼了核心关键词，并配合了视觉符号和紧凑的排版，强调视觉冲击力和信息获取效率。关键参数: image_size="4K"

"""

SCIFI_SUFFIX = '严格禁止在图片任何位置出现"PUNCH"字样、无关装饰性文字、Logo、水印或品牌标识，仅保留技术标注和参数文字，4K品质。'

ANALYSIS_SYSTEM = """你是一位工业技术可视化专家，擅长将复杂技术主题拆解为可视化步骤，并生成符合科幻蓝风格的图片提示词。

科幻蓝风格核心特征：
- 发光的电光蓝网络线条勾勒设备/系统内部结构与原理
- 深色工业背景（科技感深色调，#0a0d1a至#000510）
- 关键核心部位用暖色调（红/橙/琥珀）强调
- 工艺参数以全息读数漂浮展示
- 融合工程文档与科幻美学"""

ANALYSIS_PROMPT_TEMPLATE = """用户输入主题：{topic}

请分析该主题，拆解为10-12个核心流程步骤（要全面覆盖从原材料到最终产品的完整流程）。

输出以下JSON格式：
{{
  "title": "主题标题（用于文章标题，简洁有力）",
  "intro": "文章引言（120-150字，介绍本主题在现代工业中的重要性、技术难度和本文的可视化方法）",
  "steps": [
    {{
      "num": 1,
      "name": "步骤名称（简洁，4-8字）",
      "desc": "步骤描述（150-200字，介绍该步骤的技术原理、关键设备/材料、工艺参数范围、技术难点，专业且通俗易懂）",
      "prompt": "科幻蓝风格图片提示词（不含前缀，250-350字，中文，严格遵循七层结构：①设备/系统主体描述②运行状态③发光蓝色网络线条勾勒内部系统④剖面/框架结构细节⑤深色背景（如semiconductor fabrication darkness/chip plant black）⑥浮动全息参数（温度/压力/精度数据）⑦暖色强调核心部位+详细技术原理说明，结尾加：风格融合半导体工程文档与科幻芯片美学，图片中不得出现PUNCH字样或无关装饰性文字，4K品质）"
    }}
  ],
  "conclusion": "文章结语（100-120字，总结本主题技术链条的精密性，引导读者访问ai3dtu.com探索更多工业技术可视化内容）"
}}

只输出JSON，不要其他内容。"""


def analyze_topic(topic: str) -> dict:
    global ANTHROPIC_CLIENT
    if ANTHROPIC_CLIENT is None:
        ANTHROPIC_CLIENT = _get_anthropic_client()
    print(f"\n🧠 Claude 分析主题: {topic}", flush=True)
    msg = ANTHROPIC_CLIENT.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=8192,
        system=ANALYSIS_SYSTEM,
        messages=[{"role": "user", "content": ANALYSIS_PROMPT_TEMPLATE.format(topic=topic)}],
    )
    raw = msg.content[0].text.strip()
    m = re.search(r'\{[\s\S]*\}', raw)
    if not m:
        raise ValueError(f"Claude未返回有效JSON: {raw[:300]}")
    data = json.loads(m.group())
    print(f"  ✅ 获得 {len(data['steps'])} 个步骤", flush=True)
    return data


def create_task(prompt: str) -> str | None:
    payload = {
        "model": GRSAI_MODEL,
        "prompt": prompt,
        "aspectRatio": ASPECT_RATIO,
        "imageSize": IMAGE_SIZE,
        "urls": [],
        "webHook": "-1",
        "shutProgress": False,
    }
    for attempt in range(3):
        try:
            r = requests.post(f"{GRSAI_BASE}/v1/draw/nano-banana",
                              headers=GRSAI_HEADERS, json=payload, timeout=120)
            r.raise_for_status()
            data = r.json()
            task_id = data.get("data", {}).get("id")
            if not task_id:
                print(f"  ❌ 无task_id: {json.dumps(data, ensure_ascii=False)[:200]}", flush=True)
            return task_id
        except Exception as e:
            print(f"  ⚠️ 提交失败(attempt {attempt+1}/3): {e}", flush=True)
            if attempt < 2:
                time.sleep(10)
    return None


def poll_result(task_id: str, max_wait=600, interval=8) -> str | None:
    start = time.time()
    while time.time() - start < max_wait:
        time.sleep(interval)
        elapsed = int(time.time() - start)
        try:
            r = requests.post(f"{GRSAI_BASE}/v1/draw/result",
                              headers=GRSAI_HEADERS, json={"id": task_id}, timeout=30)
            r.raise_for_status()
            data = r.json().get("data", {})
            status = data.get("status", "unknown")
            progress = data.get("progress", 0)
            if status == "succeeded":
                url = (data.get("results") or [{}])[0].get("url", "")
                if url:
                    print(f"  ✅ 成功! [{elapsed}s]", flush=True)
                    return url
                print(f"  ⚠️ succeeded但无URL", flush=True)
                return None
            elif status == "failed":
                print(f"  ❌ 失败: {data.get('failure_reason','')} {data.get('error','')}", flush=True)
                return None
            else:
                print(f"  ⏳ [{elapsed}s] {status} {progress}%", flush=True)
        except Exception as e:
            print(f"  ⚠️ 轮询异常: {e}", flush=True)
    print(f"  ❌ 超时 ({max_wait}s)", flush=True)
    return None


def download_image(url: str, save_path: Path):
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    save_path.write_bytes(r.content)
    print(f"  💾 {save_path.name} ({len(r.content)//1024}KB)", flush=True)


def generate_images(steps: list) -> None:
    GEN_DIR.mkdir(exist_ok=True)
    for step in steps:
        num  = step["num"]
        name = step["name"]
        name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
        local_path = GEN_DIR / f"{num:02d}_{name_safe}.png"

        if local_path.exists() and local_path.stat().st_size > 10000:
            print(f"  ⏭ [{num:02d}] {name} (本地已存在)", flush=True)
            continue

        print(f"\n[{num:02d}] {name}", flush=True)
        full_prompt = SCIFI_PREFIX + step["prompt"] + "\n" + SCIFI_SUFFIX
        task_id = create_task(full_prompt)
        if not task_id:
            continue
        print(f"  📋 Task: {task_id}", flush=True)
        img_url = poll_result(task_id)
        if not img_url:
            continue
        try:
            download_image(img_url, local_path)
        except Exception as e:
            print(f"  ❌ 下载失败: {e}", flush=True)
        time.sleep(2)


def get_cookies():
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        return {c.name: c.value for c in jar}
    except Exception as e:
        print(f"  ⚠️ cookie获取失败: {e}", flush=True)
        return {}


def get_token():
    tf = BASE_DIR / "wechat_token.txt"
    if tf.exists():
        t = tf.read_text().strip()
        if t:
            return t
    return ""


def compress_image(img_path, max_size_kb=4000, quality=85):
    from PIL import Image
    import io
    img = Image.open(img_path)
    if img.mode in ('RGBA', 'P', 'LA'):
        img = img.convert('RGB')
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True)
    data = buf.getvalue()
    while len(data) > max_size_kb * 1024 and quality > 50:
        quality -= 10
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality, optimize=True)
        data = buf.getvalue()
    return data, Path(img_path).stem + ".jpg", "image/jpeg"


def upload_image(img_path: Path, cookies: dict, token: str, ticket: str) -> str | None:
    file_size = img_path.stat().st_size
    MAX_BYTES = 4 * 1024 * 1024
    if file_size > MAX_BYTES:
        file_data, upload_name, mime = compress_image(img_path)
        print(f"      压缩: {file_size//1024}KB → {len(file_data)//1024}KB", flush=True)
    else:
        ext = img_path.suffix.lower().lstrip('.')
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg"}.get(ext, "image/jpeg")
        file_data = img_path.read_bytes()
        upload_name = img_path.name

    ts = int(time.time())
    seq = int(time.time() * 1000)
    url = (
        f"https://mp.weixin.qq.com/cgi-bin/filetransfer"
        f"?action=upload_material&f=json&scene=8"
        f"&writetype=doublewrite&groupid=1"
        f"&ticket_id={TICKET_ID}"
        f"&ticket={ticket}&svr_time={ts}&token={token}&lang=zh_CN&seq={seq}&t={random.random():.16f}"
    )
    headers = {
        "Referer": f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN",
        "Origin": "https://mp.weixin.qq.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }
    files = {
        "id": (None, f"p{seq}"), "name": (None, upload_name),
        "type": (None, mime), "lastModifiedDate": (None, "Wed Mar 18 2026 14:31:43 GMT+0800"),
        "size": (None, str(len(file_data))), "file": (upload_name, file_data, mime),
    }
    try:
        r = requests.post(url, files=files, cookies=cookies, headers=headers, timeout=60)
        r.raise_for_status()
        data = r.json()
        if data.get("base_resp", {}).get("ret") == 0:
            return data.get("cdn_url", "")
        print(f"    API错误: {data.get('base_resp', {})}", flush=True)
        return None
    except Exception as e:
        print(f"    请求异常: {e}", flush=True)
        return None


def upload_all_images(steps: list, cookies: dict, token: str, ticket: str) -> dict:
    url_map = json.loads(URL_MAP_FILE.read_text()) if URL_MAP_FILE.exists() else {}
    for step in steps:
        num  = step["num"]
        name = step["name"]
        key  = str(num)
        if key in url_map:
            print(f"  ⏭ [{num:02d}] {name} (已上传)", flush=True)
            continue
        name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
        img_path = GEN_DIR / f"{num:02d}_{name_safe}.png"
        if not img_path.exists():
            print(f"  ⚠️ [{num:02d}] {name} 无本地文件，跳过", flush=True)
            continue
        print(f"  ⬆️  [{num:02d}] {name}", flush=True)
        cdn_url = upload_image(img_path, cookies, token, ticket)
        if cdn_url:
            url_map[key] = cdn_url
            URL_MAP_FILE.write_text(json.dumps(url_map, ensure_ascii=False, indent=2))
            print(f"    ✅ {cdn_url[:60]}...", flush=True)
        time.sleep(0.5)
    return url_map


def generate_html(topic_data: dict, steps: list, url_map: dict) -> str:
    title      = topic_data["title"]
    intro      = topic_data["intro"]
    conclusion = topic_data.get("conclusion", "")
    parts = []

    # ── 头部 ──
    parts.append(
        f'<section style="text-align:center;margin-bottom:30px;">'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#0a0d1a 0%,#1a237e 50%,#0d47a1 100%);'
        f'padding:3px 22px;border-radius:20px;margin-bottom:16px;border:1px solid #1565c0;">'
        f'<span style="color:#64b5f6;font-size:12px;letter-spacing:3px;font-family:monospace;">AI3DTU · 工业可视化</span>'
        f'</section>'
        f'<h1 style="font-size:22px;color:#0d1117;line-height:1.5;font-weight:bold;margin-bottom:10px;">'
        f'{title}<br/><span style="font-size:16px;color:#1565c0;">科幻蓝可视化全解析</span></h1>'
        f'<p style="font-size:12px;color:#9ca3af;">AI3DTU · 工业技术可视化系列 · 2026</p>'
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
        f'<section style="display:flex;gap:8px;margin-bottom:14px;">'
        f'<section style="flex:1;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#64b5f6;font-size:16px;margin-bottom:4px;">🏭</p>'
        f'<p style="color:#fff;font-size:11px;font-weight:bold;">工艺流程图</p>'
        f'<p style="color:#90caf9;font-size:10px;">全流程3D渲染</p>'
        f'</section>'
        f'<section style="flex:1;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#ffb74d;font-size:16px;margin-bottom:4px;">🏗️</p>'
        f'<p style="color:#fff;font-size:11px;font-weight:bold;">工业沙盒</p>'
        f'<p style="color:#90caf9;font-size:10px;">游戏级园区全景</p>'
        f'</section>'
        f'<section style="flex:1;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#ce93d8;font-size:16px;margin-bottom:4px;">🔩</p>'
        f'<p style="color:#fff;font-size:11px;font-weight:bold;">设备内构图</p>'
        f'<p style="color:#90caf9;font-size:10px;">剖视图/爆炸图</p>'
        f'</section>'
        f'</section>'
        f'<section style="text-align:center;">'
        f'<section style="display:inline-block;background:#fff;border-radius:20px;padding:6px 24px;">'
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
        num  = step["num"]
        name = step["name"]
        desc = step["desc"]
        img_url = url_map.get(str(num), "")
        img_html = (
            f'<img src="{img_url}" style="max-width:100%;border-radius:8px;'
            f'box-shadow:0 4px 24px rgba(21,101,192,0.35);" />'
            if img_url else '<p style="color:#ccc;text-align:center;padding:40px 0;">（图片生成中）</p>'
        )
        parts.append(f"""<section style="margin-bottom:44px;">
  <section style="display:flex;align-items:center;margin-bottom:14px;">
    <section style="background:linear-gradient(135deg,#0a0d1a 0%,#1565c0 100%);color:#64b5f6;
      font-size:13px;font-weight:bold;padding:5px 16px;border-radius:20px;margin-right:12px;
      white-space:nowrap;font-family:monospace;border:1px solid #1e88e5;">{num:02d}</section>
    <h2 style="margin:0;padding:0;font-size:18px;color:#0d1117;line-height:1.4;font-weight:bold;">{name}</h2>
  </section>
  <section style="background:#f8faff;border-radius:8px;padding:14px 18px;margin-bottom:16px;
    border-left:3px solid #1565c0;border:1px solid #e8eaf6;">
    <p style="margin:0;font-size:14px;color:#374151;line-height:1.85;text-align:justify;">{desc}</p>
  </section>
  <section style="text-align:center;margin-bottom:8px;">
    {img_html}
    <p style="font-size:11px;color:#9ca3af;margin-top:6px;">▲ {name} · AI3DTU 科幻蓝可视化</p>
  </section>
  <section style="border-bottom:1px dashed #c5cae9;margin-top:22px;"></section>
</section>""")

    # ── 结语 ──
    if conclusion:
        parts.append(
            f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#0d1b3e 100%);'
            f'border-radius:10px;padding:20px 22px;margin-top:30px;border:1px solid #1565c0;">'
            f'<p style="color:#90caf9;font-size:14px;line-height:1.85;margin-bottom:0;">{conclusion}</p>'
            f'</section>'
        )

    # ── 尾部引流大卡 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#1a237e 50%,#0d47a1 100%);'
        f'border-radius:12px;padding:26px 20px;text-align:center;margin-top:24px;border:1px solid #1e88e5;">'
        f'<p style="color:#64b5f6;font-size:12px;letter-spacing:3px;font-family:monospace;margin-bottom:10px;">AI3DTU · 工业技术可视化平台</p>'
        f'<p style="color:#fff;font-size:17px;font-weight:bold;margin-bottom:10px;">想为自己的工厂/项目定制这样的可视化？</p>'
        f'<p style="color:#90caf9;font-size:13px;line-height:1.8;margin-bottom:18px;">'
        f'AI3DTU 支持石化 · 半导体 · 矿业 · 能源 · 机械 · 汽车等行业<br/>'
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


def inject_and_save(html_content: str, token: str, article_title: str):
    import time as t2
    import re as re2
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://localhost:9222")
        print(f"  已连接 Chrome", flush=True)

        mp_page = None; cur_token = None
        for ctx in browser.contexts:
            for pg in ctx.pages:
                if 'mp.weixin.qq.com' in pg.url:
                    m = re2.search(r'token=(\d+)', pg.url)
                    if m:
                        mp_page = pg; cur_token = m.group(1); break
            if mp_page: break

        if not mp_page:
            print("  无微信页面，新建标签...", flush=True)
            ctx = browser.contexts[0] if browser.contexts else browser.new_context()
            mp_page = ctx.new_page()
            mp_page.goto("https://mp.weixin.qq.com/", timeout=30000, wait_until="domcontentloaded")
            t2.sleep(5)
            m = re2.search(r'token=(\d+)', mp_page.url)
            cur_token = m.group(1) if m else token

        if not cur_token:
            cur_token = token
        print(f"  Token: {cur_token}", flush=True)

        editor_url = (f"https://mp.weixin.qq.com/cgi-bin/appmsg"
                      f"?t=media/appmsg_edit&action=edit&type=10&token={cur_token}&lang=zh_CN")
        try:
            with mp_page.context.expect_page(timeout=8000) as np_info:
                mp_page.evaluate(f"window.open('{editor_url}', '_blank')")
            ep = np_info.value
            ep.wait_for_load_state("domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"  新标签失败，当前页导航: {e}", flush=True)
            mp_page.goto(editor_url, timeout=60000, wait_until="domcontentloaded")
            ep = mp_page
        t2.sleep(5)

        try:
            ep.wait_for_selector('.ProseMirror', timeout=15000)
        except:
            print("  ⚠️ 等待编辑器超时", flush=True)
        t2.sleep(1)

        ep.evaluate(f"""() => {{
            const t = document.querySelector("#title") ||
                      document.querySelector("[placeholder='请在这里输入标题']");
            if (t) {{ t.focus(); t.value = {repr(article_title)};
                       t.dispatchEvent(new Event('input', {{bubbles:true}})); }}
        }}""")
        print(f"  ✅ 标题: {article_title}", flush=True)
        t2.sleep(0.5)

        result = ep.evaluate("""(html) => {
            const editor = document.querySelector('.ProseMirror');
            if (!editor) return 'no editor';
            editor.focus();
            document.execCommand('selectAll', false, null);
            document.execCommand('delete', false, null);
            editor.innerHTML = html;
            editor.dispatchEvent(new InputEvent('input', {bubbles: true, cancelable: true}));
            return 'ok:' + editor.innerHTML.length;
        }""", html_content)
        print(f"  注入: {result}", flush=True)
        t2.sleep(3)

        saved = ep.evaluate("""() => {
            const btns = Array.from(document.querySelectorAll('button,.btn,span'));
            const btn = btns.find(el => el.textContent.trim() === '保存为草稿');
            if (btn) { btn.click(); return 'clicked'; }
            return 'not found';
        }""")
        print(f"  保存: {saved}", flush=True)
        t2.sleep(4)

        (BASE_DIR / "screenshots").mkdir(exist_ok=True)
        ep.screenshot(path=str(BASE_DIR / "screenshots" / "article.png"))
        print(f"  📸 截图已保存", flush=True)
        # ⚠️ 不调用 browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", default="集成电路芯片工艺流程", help="主题")
    parser.add_argument("--inject", action="store_true", help="生成完毕后注入微信编辑器")
    parser.add_argument("--no-generate", action="store_true", help="跳过生图")
    args = parser.parse_args()

    GEN_DIR.mkdir(exist_ok=True)

    # Step 1：分析主题
    data_file = BASE_DIR / "topic_data.json"
    if data_file.exists():
        topic_data = json.loads(data_file.read_text())
        print(f"📂 读取已有分析: {len(topic_data['steps'])} 步骤", flush=True)
    else:
        topic_data = analyze_topic(args.topic)
        data_file.write_text(json.dumps(topic_data, ensure_ascii=False, indent=2))

    steps = topic_data["steps"]

    # Step 2：生图
    if not args.no_generate:
        print(f"\n🎨 开始文生图（{len(steps)} 张）...", flush=True)
        generate_images(steps)

    # Step 3 & 4：上传+注入
    if args.inject:
        print(f"\n⬆️  上传图片到微信...", flush=True)
        cookies = get_cookies()
        token   = get_token()
        ticket  = cookies.get("data_ticket", cookies.get("slave_sid", ""))
        url_map = upload_all_images(steps, cookies, token, ticket)

        print(f"\n📄 生成HTML并注入...", flush=True)
        html = generate_html(topic_data, steps, url_map)
        article_title = f"{topic_data['title']} · AI3DTU科幻蓝可视化"
        inject_and_save(html, token, article_title)

    print(f"\n✅ 完成！", flush=True)


if __name__ == "__main__":
    main()
