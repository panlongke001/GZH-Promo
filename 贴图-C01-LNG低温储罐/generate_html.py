#!/usr/bin/env python3 -u
"""生成贴图HTML - 贴图-C01-LNG低温储罐设备拆解"""
import json
from pathlib import Path

BASE_DIR  = Path(__file__).parent
DATA      = json.loads((BASE_DIR / "topic_data.json").read_text())
URL_MAP   = json.loads((BASE_DIR / "url_map.json").read_text()) if (BASE_DIR / "url_map.json").exists() else {}

TITLE   = DATA["title"]
CAPTION = DATA["caption"]
IMAGES  = DATA["images"]

def img_tag(num: int, name: str) -> str:
    url = URL_MAP.get(str(num), "")
    if url:
        return f'<img src="{url}" alt="{name}" style="width:100%;display:block;margin:0 auto;" />'
    return f'<p style="color:#999;font-size:13px;text-align:center;">[图{num} {name} — 待上传]</p>'

imgs_html = ""
for img in IMAGES:
    imgs_html += f"""
    <div style="margin:0 0 4px;">
      {img_tag(img['num'], img['name'])}
    </div>"""

caption_html = CAPTION.replace("\n", "<br/>")

html = f"""<section style="font-family:'PingFang SC','Helvetica Neue',sans-serif;max-width:677px;margin:0 auto;background:#0a1628;padding:0;">

  <!-- 标题 -->
  <div style="padding:20px 24px 12px;background:linear-gradient(180deg,#0d1f3c 0%,#0a1628 100%);">
    <p style="font-size:11px;letter-spacing:3px;color:#4a9fd4;margin:0 0 6px;text-transform:uppercase;">碳氢化工 · 工艺流程图</p>
    <h1 style="font-size:18px;font-weight:800;color:#e8f4ff;margin:0;line-height:1.4;">{TITLE}</h1>
  </div>

  <!-- 图片区 -->
  <div style="background:#000;padding:0;">
    {imgs_html}
  </div>

  <!-- 文字说明 -->
  <div style="padding:20px 24px 24px;background:#0d1f3c;">
    <p style="font-size:14px;line-height:1.85;color:#b8d4ee;margin:0 0 14px;">{caption_html}</p>
    <p style="font-size:12px;color:#4a9fd4;margin:0;letter-spacing:1px;">ai3dtu.com · 流程行业技术可视化</p>
  </div>

</section>"""

out = BASE_DIR / "article.html"
out.write_text(html)
print(f"✅ HTML 已生成: {out}")
print(f"   字符数: {len(html)}")
print(f"\n发布命令：")
print(f"  opencli weixin publish --html {out} --title \"{TITLE}\"")
