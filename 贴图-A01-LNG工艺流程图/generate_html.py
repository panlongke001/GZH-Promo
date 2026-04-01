#!/usr/bin/env python3 -u
"""生成贴图HTML - 科幻蓝风格，LNG工艺流程图系列"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent
URL_MAP  = json.loads((BASE_DIR / "url_map.json").read_text()) if (BASE_DIR / "url_map.json").exists() else {}
DATA     = json.loads((BASE_DIR / "topic_data.json").read_text())

title    = DATA["title"]
subtitle = DATA["subtitle"]
caption  = DATA["caption"]
images   = DATA["images"]

# 科幻蓝配色
C_DARK   = "#0a1628"
C_BLUE_D = "#1565c0"
C_BLUE_M = "#1976d2"
C_BLUE_L = "#64b5f6"
C_ICE    = "#b3e5fc"
C_WHITE  = "#ffffff"
C_BG     = "#f0f8ff"

parts = []

# ── 标题卡 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_DARK} 0%,{C_BLUE_D} 100%);padding:32px 20px;text-align:center;margin-bottom:4px;">
  <section style="display:inline-block;background:rgba(100,181,246,0.15);border:1px solid {C_BLUE_L};border-radius:20px;padding:4px 18px;margin-bottom:14px;">
    <span style="color:{C_BLUE_L};font-size:11px;letter-spacing:3px;font-family:monospace;">AI3DTU · 工艺流程图 · Series A</span>
  </section>
  <h1 style="color:{C_WHITE};font-size:22px;font-weight:900;line-height:1.3;margin:0 0 10px;">{title}</h1>
  <p style="color:{C_ICE};font-size:13px;line-height:1.8;margin:0;">{subtitle}</p>
</section>''')

# ── 每张图 ──
for img in images:
    num     = img["num"]
    name    = img["name"]
    label   = img["label"]
    img_url = URL_MAP.get(str(num), "")

    img_html = (
        f'<img src="{img_url}" style="width:100%;display:block;border-radius:6px;box-shadow:0 4px 20px rgba(21,101,192,0.4);" />'
        if img_url else
        f'<p style="color:#999;text-align:center;padding:40px 0;font-size:13px;">（图片加载中）</p>'
    )

    parts.append(f'''<section style="background:{C_BG};padding:16px 18px;margin-bottom:4px;border-left:3px solid {C_BLUE_D};">
  <p style="color:{C_BLUE_D};font-size:12px;font-weight:bold;margin:0 0 4px;letter-spacing:1px;font-family:monospace;">{num:02d} / {len(images):02d}</p>
  <p style="color:#1a237e;font-size:14px;font-weight:bold;margin:0 0 10px;">{name}</p>
  {img_html}
  <p style="color:#546e7a;font-size:12px;margin:8px 0 0;line-height:1.6;">{label}</p>
</section>''')

# ── 说明文字 ──
caption_html = caption.replace('\n', '<br/>')
parts.append(f'''<section style="background:{C_WHITE};padding:18px 20px;margin-bottom:4px;border-top:3px solid {C_BLUE_D};">
  <p style="font-size:14px;color:#374151;line-height:1.9;text-align:justify;margin:0;">{caption_html}</p>
</section>''')

# ── CTA尾部 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_DARK} 0%,{C_BLUE_D} 100%);padding:28px 20px;text-align:center;">
  <p style="color:{C_WHITE};font-size:15px;font-weight:bold;margin-bottom:8px;">你的工厂/项目，也可以这样可视化</p>
  <p style="color:{C_ICE};font-size:13px;line-height:1.8;margin-bottom:18px;">工艺流程图 · 工业沙盘 · 设备拆解<br/>上传需求 → AI生成 → 4K高清输出</p>
  <section style="display:inline-block;background:linear-gradient(135deg,{C_BLUE_D},{C_BLUE_M});border-radius:24px;padding:10px 36px;margin-bottom:10px;">
    <span style="color:{C_WHITE};font-size:16px;font-weight:bold;letter-spacing:2px;">🌐 ai3dtu.com</span>
  </section>
  <p style="color:#aabbd4;font-size:11px;margin-top:8px;">© AI3DTU · 让工业技术可视化触手可及</p>
</section>''')

html = "\n".join(parts)
out  = BASE_DIR / "article.html"
out.write_text(html, encoding="utf-8")
print(f"✅ HTML生成: {out} ({len(html.encode())} bytes)")
