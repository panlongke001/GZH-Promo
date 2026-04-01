#!/usr/bin/env python3 -u
"""生成微信公众号文章HTML - 设备内部-05-螺旋板换热器（科幻蓝风格）"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent
URL_MAP  = json.loads((BASE_DIR / "url_map.json").read_text()) if (BASE_DIR / "url_map.json").exists() else {}
DATA     = json.loads((BASE_DIR / "topic_data.json").read_text())

steps      = DATA["steps"]
title      = DATA["title"]
subtitle   = DATA["subtitle"]
opening    = DATA["opening"]
intro      = DATA["intro"]
conclusion = DATA["conclusion"]

# 科幻蓝配色（碳氢化工系列统一风格）
C_DARK   = "#0a0d1a"
C_BLUE_D = "#1565c0"
C_BLUE_M = "#1976d2"
C_BLUE_L = "#64b5f6"
C_ICE    = "#b3e5fc"
C_WHITE  = "#ffffff"
C_BG     = "#f0f4ff"
C_TEXT   = "#0d1117"
C_SOFT   = "#374151"

parts = []

# ── 文章头部 ──
parts.append(f'''<section style="text-align:center;margin-bottom:30px;">
  <section style="display:inline-block;background:linear-gradient(135deg,{C_DARK} 0%,#1a237e 50%,{C_BLUE_D} 100%);padding:3px 22px;border-radius:20px;margin-bottom:16px;border:1px solid {C_BLUE_D};">
    <span style="color:{C_BLUE_L};font-size:12px;letter-spacing:3px;font-family:monospace;">AI3DTU · 设备内部真相 · 第05期</span>
  </section>
  <h1 style="font-size:22px;color:{C_TEXT};line-height:1.5;font-weight:bold;margin-bottom:10px;">{title}</h1>
  <p style="font-size:15px;color:{C_BLUE_D};font-weight:bold;margin-bottom:8px;">{subtitle}</p>
  <p style="font-size:12px;color:#9ca3af;">AI3DTU · 工业技术可视化系列 · 2026</p>
</section>''')

# ── 震撼开篇 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_DARK} 0%,#0d1b3e 100%);border-radius:12px;padding:24px 22px;margin-bottom:24px;border:1px solid {C_BLUE_D};">
  <p style="font-size:16px;font-weight:bold;color:#ff8c42;line-height:1.7;margin:0;">{opening}</p>
</section>''')

# ── 引言 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_DARK} 0%,#0d1b3e 100%);border-radius:12px;padding:20px 22px;margin-bottom:24px;border:1px solid {C_BLUE_D};">
  <p style="font-size:14px;color:{C_ICE};line-height:1.9;text-align:justify;">{intro}</p>
</section>''')

# ── AI3DTU 推介卡 ──
parts.append(f'''<section style="background:linear-gradient(135deg,#1a237e 0%,{C_BLUE_D} 100%);border-radius:10px;padding:16px 20px;margin-bottom:24px;">
  <p style="color:#fff;font-size:15px;font-weight:bold;margin-bottom:10px;text-align:center;">🔬 本文可视化图像由 AI3DTU 生成</p>
  <section style="display:flex;gap:10px;margin-bottom:14px;flex-wrap:wrap;">
    <section style="flex:1;min-width:80px;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">
      <p style="color:{C_BLUE_L};font-size:18px;margin-bottom:4px;">🏭</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">工艺流程图</p>
      <p style="color:{C_ICE};font-size:10px;">全流程3D可视化</p>
    </section>
    <section style="flex:1;min-width:80px;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">
      <p style="color:#ffb74d;font-size:18px;margin-bottom:4px;">🏗️</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">工业沙盒</p>
      <p style="color:{C_ICE};font-size:10px;">游戏级园区全景</p>
    </section>
    <section style="flex:1;min-width:80px;background:rgba(255,255,255,0.1);border-radius:8px;padding:10px;text-align:center;">
      <p style="color:#ce93d8;font-size:18px;margin-bottom:4px;">🔩</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">设备内构图</p>
      <p style="color:{C_ICE};font-size:10px;">剖视图/爆炸图</p>
    </section>
  </section>
  <section style="text-align:center;">
    <section style="display:inline-block;background:#fff;border-radius:20px;padding:6px 20px;">
      <span style="color:{C_BLUE_D};font-size:13px;font-weight:bold;">🌐 ai3dtu.com</span>
    </section>
  </section>
</section>''')

# ── 目录 ──
toc_items = "".join(
    f'<p style="font-size:13px;color:{C_SOFT};line-height:2;">'
    f'<span style="color:{C_BLUE_D};font-weight:bold;">{s["num"]:02d}</span>. {s["name"]}</p>'
    for s in steps
)
parts.append(f'''<section style="background:{C_BG};border-radius:10px;padding:16px 20px;margin-bottom:28px;border:1px solid #c5cae9;">
  <p style="font-size:15px;font-weight:bold;color:{C_TEXT};margin-bottom:10px;">📋 本文目录</p>
  <section style="columns:2;column-gap:16px;">{toc_items}</section>
</section>''')

# ── 分隔线 ──
parts.append(f'<section style="text-align:center;margin:20px 0;"><span style="display:inline-block;width:60px;height:2px;background:linear-gradient(90deg,{C_BLUE_D},#42a5f5,{C_BLUE_D});border-radius:2px;"></span></section>')

# ── 正文条目 ──
for step in steps:
    num, name, desc = step["num"], step["name"], step["desc"]
    img_url = URL_MAP.get(str(num), "")
    img_html = (
        f'<img src="{img_url}" style="max-width:100%;border-radius:8px;box-shadow:0 4px 20px rgba(21,101,192,0.3);" />'
        if img_url else '<p style="color:#ccc;text-align:center;padding:40px 0;">（图片生成中）</p>'
    )
    # 处理desc中的换行
    desc_html = desc.replace('\n', '<br/>')
    parts.append(f'''<section style="margin-bottom:44px;">
  <section style="display:flex;align-items:center;margin-bottom:14px;">
    <section style="background:linear-gradient(135deg,{C_DARK} 0%,{C_BLUE_D} 100%);color:{C_BLUE_L};font-size:13px;font-weight:bold;padding:5px 15px;border-radius:20px;margin-right:12px;white-space:nowrap;font-family:monospace;border:1px solid #1e88e5;">{num:02d}</section>
    <h2 style="margin:0;padding:0;font-size:18px;color:{C_TEXT};line-height:1.4;font-weight:bold;">{name}</h2>
  </section>
  <section style="background:#f8faff;border-radius:8px;padding:14px 18px;margin-bottom:16px;border-left:3px solid {C_BLUE_D};border:1px solid #e8eaf6;">
    <p style="margin:0;font-size:14px;color:{C_SOFT};line-height:1.85;text-align:justify;">{desc_html}</p>
  </section>
  <section style="text-align:center;margin-bottom:8px;">
    {img_html}
    <p style="font-size:11px;color:#9ca3af;margin-top:6px;">▲ {name} · AI3DTU 科幻蓝可视化</p>
  </section>
  <section style="border-bottom:1px dashed #c5cae9;margin-top:22px;"></section>
</section>''')

# ── 结语 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_DARK} 0%,#0d1b3e 100%);border-radius:10px;padding:20px 22px;margin-top:30px;border:1px solid {C_BLUE_D};">
  <p style="color:{C_ICE};font-size:14px;line-height:1.85;margin-bottom:0;">{conclusion}</p>
</section>''')

# ── AI3DTU 尾部卡 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_DARK} 0%,#1a237e 50%,{C_BLUE_D} 100%);border-radius:12px;padding:26px 20px;text-align:center;margin-top:28px;border:1px solid #1e88e5;">
  <p style="color:{C_BLUE_L};font-size:12px;letter-spacing:3px;font-family:monospace;margin-bottom:10px;">AI3DTU · 工业技术可视化平台</p>
  <p style="color:#fff;font-size:17px;font-weight:bold;margin-bottom:10px;">想为自己的工厂/项目定制这样的可视化？</p>
  <p style="color:{C_ICE};font-size:13px;line-height:1.8;margin-bottom:18px;">AI3DTU 支持石化 · 石油 · 矿业 · 能源 · 机械 · 汽车等行业<br/>三大模式：工艺流程图 / 工业沙盒 / 设备内构图<br/>上传需求 → AI自动生成 → 4K高清输出</p>
  <section style="display:inline-block;background:linear-gradient(135deg,#fff 0%,#e3f2fd 100%);border-radius:24px;padding:10px 32px;margin-bottom:14px;">
    <span style="color:{C_BLUE_D};font-size:15px;font-weight:bold;">🌐 ai3dtu.com</span>
  </section>
  <p style="color:#42a5f5;font-size:11px;margin-top:6px;">© AI3DTU · 让工业技术可视化触手可及</p>
</section>''')

html = "\n".join(parts)
out = BASE_DIR / "article.html"
out.write_text(html, encoding='utf-8')
print(f"✅ HTML生成: {out} ({len(html.encode())} bytes)")
