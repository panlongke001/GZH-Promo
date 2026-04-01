#!/usr/bin/env python3 -u
"""
通用生成HTML + 发布脚本
用法：python3 gen_and_publish.py <目录路径> [--publish]
兼容新旧两种 topic_data.json 格式（有/无 subtitle/opening 字段）
"""
import json, subprocess, sys
from pathlib import Path

BASE_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
DO_PUBLISH = "--publish" in sys.argv

DATA_F   = BASE_DIR / "topic_data.json"
URL_MAP_F = BASE_DIR / "url_map.json"

if not DATA_F.exists():
    print(f"❌ topic_data.json 不存在: {BASE_DIR}")
    sys.exit(1)

DATA    = json.loads(DATA_F.read_text())
URL_MAP = json.loads(URL_MAP_F.read_text()) if URL_MAP_F.exists() else {}

TITLE      = DATA.get("title", BASE_DIR.name)
SUBTITLE   = DATA.get("subtitle", "")
OPENING    = DATA.get("opening", "")
INTRO      = DATA.get("intro", DATA.get("description", ""))
CONCLUSION = DATA.get("conclusion", "")
STEPS      = DATA.get("steps", DATA.get("images", []))
IS_STICKER = "images" in DATA  # 贴图格式

def img_tag(num: int, name: str = "") -> str:
    url = URL_MAP.get(str(num), "")
    if url:
        return f'<img src="{url}" alt="{name}" style="width:100%;display:block;margin:0 auto 4px;" />'
    return f'<p style="color:#e55;font-size:13px;text-align:center;padding:20px;background:#fff0f0;">[图{num} {name} — 图片待上传]</p>'

# ── 贴图格式 HTML ──────────────────────────────────────────────
if IS_STICKER:
    CAPTION = DATA.get("caption", "")
    caption_html = CAPTION.replace("\n", "<br/>")
    imgs_html = ""
    for img in STEPS:
        imgs_html += f'\n    <div style="margin:0 0 4px;">{img_tag(img["num"], img.get("name",""))}</div>'

    html = f"""<section style="font-family:'PingFang SC','Helvetica Neue',sans-serif;max-width:677px;margin:0 auto;background:#0a1628;padding:0;">
  <div style="padding:20px 24px 12px;background:linear-gradient(180deg,#0d1f3c 0%,#0a1628 100%);">
    <p style="font-size:11px;letter-spacing:3px;color:#4a9fd4;margin:0 0 6px;">碳氢化工 · 工艺可视化</p>
    <h1 style="font-size:18px;font-weight:800;color:#e8f4ff;margin:0;line-height:1.4;">{TITLE}</h1>
  </div>
  <div style="background:#000;padding:0;">{imgs_html}
  </div>
  <div style="padding:20px 24px 24px;background:#0d1f3c;">
    <p style="font-size:14px;line-height:1.85;color:#b8d4ee;margin:0 0 14px;">{caption_html}</p>
    <p style="font-size:12px;color:#4a9fd4;margin:0;letter-spacing:1px;">ai3dtu.com · 流程行业技术可视化</p>
  </div>
</section>"""

# ── 文章格式 HTML ──────────────────────────────────────────────
else:
    steps_html = ""
    for s in STEPS:
        steps_html += f"""
    <div style="margin:32px 0;">
      <h3 style="font-size:17px;font-weight:700;color:#0a4f7a;margin:0 0 10px;padding-left:10px;border-left:4px solid #1a8fc9;">
        {s['num']}. {s['name']}
      </h3>
      {img_tag(s['num'], s.get('name',''))}
      <p style="font-size:15px;line-height:1.85;color:#333;margin:10px 0 0;">{s.get('desc','')}</p>
    </div>"""

    subtitle_block = f'<p style="font-size:14px;color:#c8e8f8;margin:0;">{SUBTITLE}</p>' if SUBTITLE else ""
    opening_block = f'<div style="background:#fff;padding:24px 28px;border-left:4px solid #1a8fc9;"><p style="font-size:15px;line-height:1.9;color:#444;margin:0;font-style:italic;">{OPENING}</p></div>' if OPENING else ""
    intro_block = f'<div style="background:#e8f4fc;padding:20px 28px;margin:16px 0 0;"><p style="font-size:14px;line-height:1.8;color:#555;margin:0;">{INTRO}</p></div>' if INTRO else ""
    conclusion_block = f'<p style="font-size:14px;line-height:1.8;color:#c8e8f8;margin:0 0 12px;">{CONCLUSION}</p>' if CONCLUSION else ""

    html = f"""<section style="font-family:'PingFang SC','Helvetica Neue',sans-serif;max-width:677px;margin:0 auto;background:#f5f9fc;padding:0;">
  <div style="background:linear-gradient(135deg,#0a4f7a 0%,#1a8fc9 100%);padding:36px 28px 28px;text-align:center;">
    <p style="font-size:13px;letter-spacing:3px;color:#a8d8f0;margin:0 0 10px;">碳氢化工 · 设备内部真相</p>
    <h1 style="font-size:22px;font-weight:800;color:#fff;margin:0 0 8px;line-height:1.4;">{TITLE}</h1>
    {subtitle_block}
  </div>
  {opening_block}
  {intro_block}
  <div style="background:#fff;padding:24px 28px;">{steps_html}
  </div>
  <div style="background:linear-gradient(135deg,#0a4f7a 0%,#1a8fc9 100%);padding:28px;text-align:center;">
    {conclusion_block}
    <p style="font-size:12px;color:#7ec8e8;margin:0;">ai3dtu.com · 流程行业技术可视化</p>
  </div>
</section>"""

out = BASE_DIR / "article.html"
out.write_text(html)
missing = sum(1 for s in STEPS if not URL_MAP.get(str(s["num"])))
print(f"✅ HTML生成: {out.name}  ({len(html)} chars)")
print(f"   图片: {len(STEPS)-missing}/{len(STEPS)} 张有CDN URL" + (f"  ⚠️  {missing}张缺图" if missing else ""))

if not DO_PUBLISH:
    print(f"\n发布命令：")
    print(f"  opencli weixin publish --html \"{out}\" --title \"{TITLE}\"")
    sys.exit(0)

if missing > 0:
    print(f"\n⚠️  有 {missing} 张图片缺少CDN URL，跳过发布（请先运行 upload_images.py）")
    sys.exit(1)

print(f"\n🚀 正在发布...")
cmd = ["opencli", "weixin", "publish", "--html", str(out), "--title", TITLE]
r = subprocess.run(cmd, capture_output=True, text=True, timeout=150)
output = (r.stdout + r.stderr).strip()
print(output[-800:] if output else "(无输出)")
if r.returncode == 0:
    print("✅ 草稿已保存")
else:
    print("❌ 发布失败")
    sys.exit(1)
