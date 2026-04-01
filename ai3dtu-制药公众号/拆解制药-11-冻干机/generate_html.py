#!/usr/bin/env python3 -u
"""生成微信公众号文章HTML（洁净室战场风格 - 冰白+纯净蓝）第三季"""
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

# 洁净室战场配色（第三季）
C_BG_HEADER = "#0a1628"   # 深蓝黑头部
C_BG_LIGHT  = "#f0f8ff"   # 冰蓝白主背景
C_BG_CARD   = "#e8f4fd"   # 淡冰蓝卡片背景
C_BLUE_D    = "#1565c0"   # 深纯净蓝（主色）
C_BLUE_M    = "#1e88e5"   # 中蓝
C_BLUE_L    = "#64b5f6"   # 冷光蓝
C_ICE       = "#b3e5fc"   # 冰蓝高光
C_WHITE     = "#ffffff"   # 纯白
C_TEXT      = "#0d1117"   # 主文字
C_TEXT_SOFT = "#37474f"   # 次文字
C_BORDER    = "#1976d2"   # 蓝色边框
C_SILVER    = "#90a4ae"   # 金属银灰

parts = []

# ── 文章头部 ──
parts.append(f'''<section style="background:linear-gradient(180deg,{C_BG_HEADER} 0%,#0d2137 100%);padding:40px 24px 36px;text-align:center;margin-bottom:0;">
  <section style="display:inline-block;background:linear-gradient(135deg,{C_BLUE_D} 0%,{C_BLUE_M} 100%);padding:4px 20px;border-radius:20px;margin-bottom:20px;border:1px solid {C_BLUE_L};">
    <span style="color:#fff;font-size:11px;letter-spacing:4px;font-family:monospace;font-weight:bold;">AI3DTU · 拆解制药 · 第三季</span>
  </section>
  <h1 style="color:#fff;font-size:26px;font-weight:900;line-height:1.3;margin:0 0 8px;">
    {title}
  </h1>
  <p style="color:{C_ICE};font-size:17px;font-weight:bold;margin:0 0 28px;letter-spacing:1px;">{subtitle}</p>
  <section style="background:rgba(100,181,246,0.12);border:1px solid {C_BLUE_L};border-radius:8px;padding:20px 24px;text-align:left;max-width:580px;margin:0 auto;">
    <p style="color:{C_ICE};font-size:13px;line-height:1.9;margin:0;">{opening}</p>
  </section>
  <p style="color:#445;font-size:11px;margin-top:20px;letter-spacing:2px;">AI3DTU · 无菌制剂可视化系列 · 2026</p>
</section>''')

# ── 引言 ──
parts.append(f'''<section style="background:{C_BG_LIGHT};padding:24px 22px;margin-bottom:4px;border-left:4px solid {C_BLUE_D};">
  <p style="font-size:14px;color:{C_TEXT_SOFT};line-height:1.9;text-align:justify;margin:0;">{intro}</p>
</section>''')

# ── AI3DTU 推介卡 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_BG_HEADER} 0%,#0d2137 100%);padding:24px 20px;margin-bottom:4px;">
  <p style="color:{C_ICE};font-size:14px;font-weight:bold;text-align:center;margin-bottom:16px;">🔬 本文可视化图像由 AI3DTU 生成</p>
  <section style="display:flex;gap:10px;margin-bottom:18px;flex-wrap:wrap;">
    <section style="flex:1;min-width:80px;background:rgba(100,181,246,0.12);border:1px solid {C_BLUE_M};border-radius:8px;padding:12px;text-align:center;">
      <p style="color:{C_ICE};font-size:20px;margin-bottom:4px;">🧊</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">无菌工艺图</p>
      <p style="color:{C_BLUE_L};font-size:10px;">冻干/灌装/灭菌</p>
    </section>
    <section style="flex:1;min-width:80px;background:rgba(100,181,246,0.12);border:1px solid {C_BLUE_M};border-radius:8px;padding:12px;text-align:center;">
      <p style="color:{C_BLUE_L};font-size:20px;margin-bottom:4px;">🏥</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">设备剖视图</p>
      <p style="color:{C_BLUE_L};font-size:10px;">内构3D可视化</p>
    </section>
    <section style="flex:1;min-width:80px;background:rgba(100,181,246,0.12);border:1px solid {C_BLUE_M};border-radius:8px;padding:12px;text-align:center;">
      <p style="color:{C_ICE};font-size:20px;margin-bottom:4px;">📋</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">GMP合规图</p>
      <p style="color:{C_BLUE_L};font-size:10px;">洁净室/验证</p>
    </section>
  </section>
  <section style="text-align:center;">
    <section style="display:inline-block;background:linear-gradient(135deg,{C_BLUE_D} 0%,{C_BLUE_M} 100%);border-radius:20px;padding:8px 28px;">
      <span style="color:#fff;font-size:14px;font-weight:bold;letter-spacing:1px;">🌐 ai3dtu.com</span>
    </section>
  </section>
</section>''')

# ── 目录 ──
toc_items = ""
for s in steps:
    toc_items += f'<p style="font-size:13px;color:{C_TEXT_SOFT};line-height:2.1;margin:0;"><span style="color:{C_BLUE_D};font-weight:bold;font-family:monospace;">{s["num"]:02d}</span>. {s["name"]}</p>'

parts.append(f'''<section style="background:{C_WHITE};border:1px solid {C_ICE};padding:20px 22px;margin-bottom:4px;">
  <p style="font-size:15px;font-weight:bold;color:{C_TEXT};margin-bottom:14px;border-left:3px solid {C_BLUE_D};padding-left:10px;">📋 本文目录</p>
  <section style="columns:2;column-gap:20px;">{toc_items}</section>
</section>''')

# ── 分隔线 ──
parts.append(f'<section style="text-align:center;padding:12px 0;background:{C_WHITE};"><span style="display:inline-block;width:80px;height:3px;background:linear-gradient(90deg,{C_BLUE_D},{C_BLUE_L},{C_BLUE_D});border-radius:20px;"></span></section>')

# ── 正文条目 ──
for step in steps:
    num      = step["num"]
    name     = step["name"]
    desc     = step["desc"]
    img_url  = URL_MAP.get(str(num), "")

    img_html = (
        f'<img src="{img_url}" style="max-width:100%;display:block;border-radius:8px;box-shadow:0 4px 20px rgba(21,101,192,0.25);" />'
        if img_url else
        f'<p style="color:#999;text-align:center;padding:40px 0;">（图片加载中）</p>'
    )

    parts.append(f'''<section style="margin-bottom:4px;">
  <section style="background:linear-gradient(135deg,{C_BG_HEADER} 0%,#0d2137 100%);padding:18px 22px 16px;">
    <section style="display:flex;align-items:center;gap:12px;">
      <section style="background:linear-gradient(135deg,{C_BLUE_D} 0%,{C_BLUE_M} 100%);color:#fff;font-size:14px;font-weight:bold;padding:6px 16px;border-radius:20px;font-family:monospace;white-space:nowrap;">{num:02d}</section>
      <h2 style="margin:0;font-size:20px;color:#fff;font-weight:900;line-height:1.3;">{name}</h2>
    </section>
  </section>
  <section style="background:{C_WHITE};border:1px solid {C_ICE};border-top:3px solid {C_BLUE_D};padding:18px 20px;">
    <p style="font-size:14px;color:{C_TEXT_SOFT};line-height:1.9;text-align:justify;margin:0;">{desc}</p>
  </section>
  <section style="background:{C_BG_LIGHT};padding:16px 20px 20px;text-align:center;border:1px solid {C_ICE};border-top:none;">
    {img_html}
    <p style="font-size:11px;color:{C_SILVER};margin-top:8px;letter-spacing:1px;">▲ {name} · AI3DTU 洁净室可视化</p>
  </section>
</section>''')

# ── 结语 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_BG_HEADER} 0%,#0d2137 100%);padding:28px 22px;margin-top:4px;">
  <section style="border-left:3px solid {C_BLUE_L};padding-left:16px;">
    <p style="color:{C_ICE};font-size:15px;font-weight:bold;margin-bottom:10px;">写在最后</p>
    <p style="color:#8ab;font-size:14px;line-height:1.9;margin:0;">{conclusion}</p>
  </section>
</section>''')

# ── AI3DTU 尾部卡 ──
parts.append(f'''<section style="background:linear-gradient(180deg,{C_BG_HEADER} 0%,#0d2137 100%);padding:32px 20px;text-align:center;margin-top:4px;">
  <p style="color:#445;font-size:11px;letter-spacing:4px;font-family:monospace;margin-bottom:12px;">AI3DTU · 工业技术可视化平台</p>
  <p style="color:#fff;font-size:18px;font-weight:bold;margin-bottom:12px;">想为自己的工厂/项目定制这样的可视化？</p>
  <p style="color:{C_BLUE_L};font-size:13px;line-height:1.9;margin-bottom:22px;">制药 · 生物制药 · 化工 · 医疗器械 · 新能源<br/>工艺流程图 / 设备内构图 / GMP合规图<br/>上传需求 → AI自动生成 → 4K高清输出</p>
  <section style="display:inline-block;background:linear-gradient(135deg,{C_BLUE_D} 0%,{C_BLUE_M} 100%);border-radius:20px;padding:12px 40px;margin-bottom:16px;">
    <span style="color:#fff;font-size:16px;font-weight:bold;letter-spacing:2px;">🌐 ai3dtu.com</span>
  </section>
  <p style="color:#334;font-size:11px;margin-top:8px;">© AI3DTU · 让工业技术可视化触手可及</p>
</section>''')

html = "\n".join(parts)
out_path = BASE_DIR / "article.html"
out_path.write_text(html, encoding='utf-8')
print(f"✅ HTML生成完成: {out_path}")
print(f"   字节数: {len(html.encode('utf-8'))} bytes")
