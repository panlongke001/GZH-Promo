#!/usr/bin/env python3 -u
"""生成微信文章HTML - 新能源-02-碱性电解槽vs PEM（培训用半透明风格）"""
import json
from pathlib import Path

BASE_DIR  = Path(__file__).parent
DATA      = json.loads((BASE_DIR / "topic_data.json").read_text())
URL_MAP   = json.loads((BASE_DIR / "url_map.json").read_text()) if (BASE_DIR / "url_map.json").exists() else {}

TITLE      = DATA["title"]
SUBTITLE   = DATA["subtitle"]
OPENING    = DATA["opening"]
INTRO      = DATA["intro"]
CONCLUSION = DATA["conclusion"]
STEPS      = DATA["steps"]

def img_tag(num: int) -> str:
    url = URL_MAP.get(str(num), "")
    if url:
        return f'<img src="{url}" style="width:100%;display:block;margin:0 auto 8px;" />'
    return f'<p style="color:#999;font-size:13px;text-align:center;">[图{num} 待上传]</p>'

steps_html = ""
for s in STEPS:
    steps_html += f"""
    <div style="margin:32px 0;">
      <h3 style="font-size:17px;font-weight:700;color:#0a4f7a;margin:0 0 10px;padding-left:10px;border-left:4px solid #1a8fc9;">
        {s['num']}. {s['name']}
      </h3>
      {img_tag(s['num'])}
      <p style="font-size:15px;line-height:1.85;color:#333;margin:10px 0 0;">{s['desc']}</p>
    </div>"""

html = f"""<section style="font-family:'PingFang SC','Helvetica Neue',sans-serif;max-width:677px;margin:0 auto;background:#f5f9fc;padding:0;">

  <!-- 标题区 -->
  <div style="background:linear-gradient(135deg,#0a4f7a 0%,#1a8fc9 100%);padding:36px 28px 28px;text-align:center;">
    <p style="font-size:13px;letter-spacing:3px;color:#a8d8f0;margin:0 0 10px;text-transform:uppercase;">碳氢化工 · 设备内部真相</p>
    <h1 style="font-size:22px;font-weight:800;color:#fff;margin:0 0 8px;line-height:1.4;">{TITLE}</h1>
    <p style="font-size:14px;color:#c8e8f8;margin:0;">{SUBTITLE}</p>
  </div>

  <!-- 开场 -->
  <div style="background:#fff;padding:24px 28px;margin:0;border-left:4px solid #1a8fc9;">
    <p style="font-size:15px;line-height:1.9;color:#444;margin:0;font-style:italic;">{OPENING}</p>
  </div>

  <!-- 导语 -->
  <div style="background:#e8f4fc;padding:20px 28px;margin:16px 0 0;">
    <p style="font-size:14px;line-height:1.8;color:#555;margin:0;">{INTRO}</p>
  </div>

  <!-- 正文步骤 -->
  <div style="background:#fff;padding:24px 28px;">
    {steps_html}
  </div>

  <!-- 结尾 -->
  <div style="background:linear-gradient(135deg,#0a4f7a 0%,#1a8fc9 100%);padding:28px;text-align:center;margin-top:0;">
    <p style="font-size:14px;line-height:1.8;color:#c8e8f8;margin:0 0 12px;">{CONCLUSION}</p>
    <p style="font-size:12px;color:#7ec8e8;margin:0;">ai3dtu.com · 流程行业技术可视化</p>
  </div>

</section>"""

out = BASE_DIR / "article.html"
out.write_text(html)
print(f"✅ HTML 已生成: {out}")
print(f"   字符数: {len(html)}")
print(f"\n发布命令：")
print(f"  opencli weixin publish --html {out} --title \"{TITLE}\"")
