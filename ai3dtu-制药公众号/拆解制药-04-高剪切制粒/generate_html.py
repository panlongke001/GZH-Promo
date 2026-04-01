#!/usr/bin/env python3 -u
"""生成微信公众号文章HTML（钢铁工厂风格 - 橙色+钢铁灰）"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent
URL_MAP  = json.loads((BASE_DIR / "url_map.json").read_text())
DATA     = json.loads((BASE_DIR / "topic_data.json").read_text())

steps      = DATA["steps"]
title      = DATA["title"]
subtitle   = DATA["subtitle"]
opening    = DATA["opening"]
intro      = DATA["intro"]
conclusion = DATA["conclusion"]

# 钢铁工厂配色
C_BG_DARK   = "#0d0d0d"   # 深黑车间背景
C_BG_CARD   = "#1a1a1a"   # 卡片背景
C_BG_LIGHT  = "#f5f5f0"   # 浅色内容背景
C_ORANGE    = "#e65c00"   # 工业橙主色
C_ORANGE_L  = "#ff8c42"   # 浅橙
C_AMBER     = "#d4860a"   # 琥珀色
C_STEEL     = "#8a9bb0"   # 钢铁蓝灰
C_STEEL_L   = "#c5cdd8"   # 浅钢铁
C_TEXT      = "#1a1a1a"   # 主文字
C_TEXT_SOFT = "#4a4a4a"   # 次文字
C_BORDER    = "#d4860a"   # 橙色边框

parts = []

# ── 文章头部：震撼开篇 ──
parts.append(f'''<section style="background:linear-gradient(180deg,{C_BG_DARK} 0%,#1a0a00 100%);padding:40px 24px 36px;text-align:center;margin-bottom:0;">
  <section style="display:inline-block;background:linear-gradient(135deg,{C_ORANGE} 0%,{C_AMBER} 100%);padding:4px 20px;border-radius:2px;margin-bottom:20px;">
    <span style="color:#fff;font-size:11px;letter-spacing:4px;font-family:monospace;font-weight:bold;">AI3DTU · 拆解制药 · 第一季</span>
  </section>
  <h1 style="color:#fff;font-size:26px;font-weight:900;line-height:1.3;margin:0 0 8px;">
    {title}
  </h1>
  <p style="color:{C_ORANGE_L};font-size:17px;font-weight:bold;margin:0 0 28px;letter-spacing:1px;">{subtitle}</p>
  <section style="background:rgba(230,92,0,0.12);border:1px solid {C_ORANGE};border-radius:4px;padding:20px 24px;text-align:left;max-width:580px;margin:0 auto;">
    <p style="color:{C_ORANGE_L};font-size:13px;line-height:1.9;margin:0;">{opening}</p>
  </section>
  <p style="color:#555;font-size:11px;margin-top:20px;letter-spacing:2px;">AI3DTU · 制药可视化系列 · 2026</p>
</section>''')

# ── 引言 ──
parts.append(f'''<section style="background:{C_BG_LIGHT};padding:24px 22px;margin-bottom:4px;border-left:4px solid {C_ORANGE};">
  <p style="font-size:14px;color:{C_TEXT_SOFT};line-height:1.9;text-align:justify;margin:0;">{intro}</p>
</section>''')

# ── AI3DTU 推介卡 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_BG_DARK} 0%,#2a1500 100%);padding:24px 20px;margin-bottom:4px;">
  <p style="color:{C_ORANGE_L};font-size:14px;font-weight:bold;text-align:center;margin-bottom:16px;">🔬 本文可视化图像由 AI3DTU 生成</p>
  <section style="display:flex;gap:10px;margin-bottom:18px;flex-wrap:wrap;">
    <section style="flex:1;min-width:80px;background:rgba(230,92,0,0.15);border:1px solid {C_AMBER};border-radius:4px;padding:12px;text-align:center;">
      <p style="color:{C_ORANGE_L};font-size:20px;margin-bottom:4px;">🏭</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">工艺流程图</p>
      <p style="color:{C_STEEL};font-size:10px;">全流程3D可视化</p>
    </section>
    <section style="flex:1;min-width:80px;background:rgba(230,92,0,0.15);border:1px solid {C_AMBER};border-radius:4px;padding:12px;text-align:center;">
      <p style="color:{C_ORANGE_L};font-size:20px;margin-bottom:4px;">🏗️</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">设备内构图</p>
      <p style="color:{C_STEEL};font-size:10px;">剖视图/爆炸图</p>
    </section>
    <section style="flex:1;min-width:80px;background:rgba(230,92,0,0.15);border:1px solid {C_AMBER};border-radius:4px;padding:12px;text-align:center;">
      <p style="color:{C_ORANGE_L};font-size:20px;margin-bottom:4px;">🔩</p>
      <p style="color:#fff;font-size:11px;font-weight:bold;">工业沙盒</p>
      <p style="color:{C_STEEL};font-size:10px;">游戏级园区全景</p>
    </section>
  </section>
  <section style="text-align:center;">
    <section style="display:inline-block;background:linear-gradient(135deg,{C_ORANGE} 0%,{C_AMBER} 100%);border-radius:2px;padding:8px 28px;">
      <span style="color:#fff;font-size:14px;font-weight:bold;letter-spacing:1px;">🌐 ai3dtu.com</span>
    </section>
  </section>
</section>''')

# ── 目录 ──
toc_items = ""
for s in steps:
    toc_items += f'<p style="font-size:13px;color:{C_TEXT_SOFT};line-height:2.1;margin:0;"><span style="color:{C_ORANGE};font-weight:bold;font-family:monospace;">{s["num"]:02d}</span>. {s["name"]}</p>'

parts.append(f'''<section style="background:#fff;border:1px solid #e8e8e0;padding:20px 22px;margin-bottom:4px;">
  <p style="font-size:15px;font-weight:bold;color:{C_TEXT};margin-bottom:14px;border-left:3px solid {C_ORANGE};padding-left:10px;">📋 本文目录</p>
  <section style="columns:2;column-gap:20px;">{toc_items}</section>
</section>''')

# ── 分隔线 ──
parts.append(f'<section style="text-align:center;padding:12px 0;background:#fff;"><span style="display:inline-block;width:80px;height:3px;background:linear-gradient(90deg,{C_ORANGE},{C_AMBER},{C_ORANGE});"></span></section>')

# ── 正文条目 ──
for step in steps:
    num      = step["num"]
    name     = step["name"]
    desc     = step["desc"]
    img_url  = URL_MAP.get(str(num), "")

    img_html = (
        f'<img src="{img_url}" style="max-width:100%;display:block;border-radius:3px;box-shadow:0 4px 20px rgba(230,92,0,0.25);" />'
        if img_url else
        f'<p style="color:#999;text-align:center;padding:40px 0;">（图片加载中）</p>'
    )

    # 从desc中提取参数卡片数据（找数字+单位组合）
    parts.append(f'''<section style="margin-bottom:4px;">
  <section style="background:linear-gradient(135deg,{C_BG_DARK} 0%,#1a0800 100%);padding:18px 22px 16px;">
    <section style="display:flex;align-items:center;gap:12px;">
      <section style="background:linear-gradient(135deg,{C_ORANGE} 0%,{C_AMBER} 100%);color:#fff;font-size:14px;font-weight:bold;padding:6px 16px;border-radius:2px;font-family:monospace;white-space:nowrap;">{num:02d}</section>
      <h2 style="margin:0;font-size:20px;color:#fff;font-weight:900;line-height:1.3;">{name}</h2>
    </section>
  </section>
  <section style="background:#fff;border:1px solid #e8e8e0;border-top:3px solid {C_ORANGE};padding:18px 20px;">
    <p style="font-size:14px;color:{C_TEXT_SOFT};line-height:1.9;text-align:justify;margin:0;">{desc}</p>
  </section>
  <section style="background:{C_BG_DARK};padding:16px 20px 20px;text-align:center;">
    {img_html}
    <p style="font-size:11px;color:#555;margin-top:8px;letter-spacing:1px;">▲ {name} · AI3DTU 钢铁工厂可视化</p>
  </section>
</section>''')

# ── 结语 ──
parts.append(f'''<section style="background:linear-gradient(135deg,{C_BG_DARK} 0%,#1a0800 100%);padding:28px 22px;margin-top:4px;">
  <section style="border-left:3px solid {C_ORANGE};padding-left:16px;">
    <p style="color:{C_ORANGE_L};font-size:15px;font-weight:bold;margin-bottom:10px;">写在最后</p>
    <p style="color:{C_STEEL_L};font-size:14px;line-height:1.9;margin:0;">{conclusion}</p>
  </section>
</section>''')

# ── AI3DTU 尾部卡 ──
parts.append(f'''<section style="background:linear-gradient(180deg,{C_BG_DARK} 0%,#200800 100%);padding:32px 20px;text-align:center;margin-top:4px;">
  <p style="color:{C_STEEL};font-size:11px;letter-spacing:4px;font-family:monospace;margin-bottom:12px;">AI3DTU · 工业技术可视化平台</p>
  <p style="color:#fff;font-size:18px;font-weight:bold;margin-bottom:12px;">想为自己的工厂/项目定制这样的可视化？</p>
  <p style="color:{C_STEEL};font-size:13px;line-height:1.9;margin-bottom:22px;">制药 · 化工 · 石油 · 矿业 · 能源 · 机械<br/>工艺流程图 / 设备内构图 / 工业沙盒<br/>上传需求 → AI自动生成 → 4K高清输出</p>
  <section style="display:inline-block;background:linear-gradient(135deg,{C_ORANGE} 0%,{C_AMBER} 100%);border-radius:2px;padding:12px 40px;margin-bottom:16px;">
    <span style="color:#fff;font-size:16px;font-weight:bold;letter-spacing:2px;">🌐 ai3dtu.com</span>
  </section>
  <p style="color:#444;font-size:11px;margin-top:8px;">© AI3DTU · 让工业技术可视化触手可及</p>
</section>''')

html = "\n".join(parts)
out_path = BASE_DIR / "article.html"
out_path.write_text(html, encoding='utf-8')
print(f"✅ HTML生成完成: {out_path}")
print(f"   字节数: {len(html.encode('utf-8'))} bytes")
