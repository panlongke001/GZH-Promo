#!/usr/bin/env python3
"""
Step 3: 将生成的图片和工艺描述排版为微信公众号HTML文章

运行方式: python step3_create_html.py
"""

import os
import sys
import base64
from pathlib import Path
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import PROCESSES, GEN_DIR, RAW_DIR, HTML_OUTPUT, PROCESS_DESCRIPTIONS


def image_to_base64(path: str) -> str:
    """将图片转为 base64 data URI（微信公众号编辑器不支持外部图片链接）"""
    ext = os.path.splitext(path)[1].lower()
    mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}
    mime = mime_map.get(ext, "image/png")
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return f"data:{mime};base64,{data}"


def find_generated_image(pid: str) -> str | None:
    """查找生成的图片"""
    for f in os.listdir(GEN_DIR):
        if f.startswith(f"{pid}_") and not f.startswith("."):
            return os.path.join(GEN_DIR, f)
    return None


def find_raw_image(pid: str) -> str | None:
    """查找原图（作为备用）"""
    for f in os.listdir(RAW_DIR):
        if f.startswith(f"{pid}_") and not f.startswith("."):
            return os.path.join(RAW_DIR, f)
    return None


def generate_html():
    """生成微信公众号排版的HTML文件"""

    today = datetime.now().strftime("%Y年%m月%d日")

    sections_html = ""
    count = 0

    html_base = os.path.dirname(HTML_OUTPUT)

    for proc in PROCESSES:
        pid = proc["id"]
        name_zh = proc["name_zh"]
        name_en = proc["name_en"]
        description = PROCESS_DESCRIPTIONS.get(pid, "")

        gen_path = find_generated_image(pid)
        raw_path = find_raw_image(pid)

        if not gen_path and not raw_path:
            print(f"  ⚠️  [{pid}] {name_zh} 没有可用图片，跳过")
            continue

        count += 1

        raw_rel = f"./{os.path.relpath(raw_path, html_base)}" if raw_path else ""
        gen_rel = f"./{os.path.relpath(gen_path, html_base)}" if gen_path else ""

        # 图片区域：原图 + 生成图上下排列
        if raw_path and gen_path:
            images_html = f"""
      <section style="text-align: center; margin-bottom: 6px;">
        <img src="{raw_rel}" alt="{name_zh} 原图" style="max-width: 100%; border-radius: 6px; border: 1px solid #e5e7eb;" />
        <p style="font-size: 11px; color: #9ca3af; margin: 4px 0 14px 0;">▲ 原始P&ID/PFD</p>
      </section>
      <section style="text-align: center; margin-bottom: 8px;">
        <img src="{gen_rel}" alt="{name_zh} 3D" style="max-width: 100%; border-radius: 6px; box-shadow: 0 2px 12px rgba(0,0,0,0.08);" />
        <p style="font-size: 11px; color: #9ca3af; margin-top: 4px;">▲ AI 3D工业灰写实</p>
      </section>"""
        elif gen_path:
            images_html = f"""
      <section style="text-align: center; margin-bottom: 8px;">
        <img src="{gen_rel}" alt="{name_zh} 3D" style="max-width: 100%; border-radius: 6px; box-shadow: 0 2px 12px rgba(0,0,0,0.08);" />
        <p style="font-size: 11px; color: #9ca3af; margin-top: 4px;">AI 3D工业灰写实</p>
      </section>"""
        else:
            images_html = f"""
      <section style="text-align: center; margin-bottom: 8px;">
        <img src="{raw_rel}" alt="{name_zh} 原图" style="max-width: 100%; border-radius: 6px; border: 1px solid #e5e7eb;" />
        <p style="font-size: 11px; color: #9ca3af; margin-top: 4px;">原始P&ID/PFD</p>
      </section>"""

        sections_html += f"""
    <!-- 第{count}个工艺 -->
    <section style="margin-bottom: 40px;">
      <section style="display: flex; align-items: center; margin-bottom: 12px;">
        <section style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); color: #fff; font-size: 14px; font-weight: bold; padding: 4px 14px; border-radius: 20px; margin-right: 10px; white-space: nowrap;">
          {pid}
        </section>
        <section style="flex: 1;">
          <h2 style="margin: 0; padding: 0; font-size: 18px; color: #1a1a2e; line-height: 1.4; font-weight: bold;">
            {name_zh}
          </h2>
          <p style="margin: 2px 0 0 0; font-size: 13px; color: #6b7280; line-height: 1.3;">
            {name_en}
          </p>
        </section>
      </section>

      <section style="background: #f8f9fa; border-radius: 8px; padding: 14px 16px; margin-bottom: 14px; border-left: 3px solid #3b82f6;">
        <p style="margin: 0; font-size: 14px; color: #374151; line-height: 1.8; text-align: justify;">
          {description}
        </p>
      </section>
{images_html}

      <section style="border-bottom: 1px dashed #e5e7eb; margin-top: 20px;"></section>
    </section>
"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>20种化工核心工艺流程3D可视化</title>
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
      background: #fff;
      color: #333;
      max-width: 100%;
      overflow-x: hidden;
    }}
    img {{ max-width: 100% !important; height: auto !important; }}
  </style>
</head>
<body>
  <section style="max-width: 680px; margin: 0 auto; padding: 20px 16px;">

    <!-- 文章头部 -->
    <section style="text-align: center; margin-bottom: 30px;">
      <section style="display: inline-block; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 2px 20px; border-radius: 20px; margin-bottom: 16px;">
        <span style="color: #fff; font-size: 12px; letter-spacing: 2px;">流程行业技术可视化</span>
      </section>
      <h1 style="font-size: 22px; color: #1a1a2e; line-height: 1.5; font-weight: bold; margin-bottom: 10px;">
        20种化工核心工艺流程<br/>3D工业灰写实可视化
      </h1>
      <p style="font-size: 13px; color: #9ca3af; margin-bottom: 6px;">
        从传统P&ID图纸到沉浸式3D工业摄影级渲染
      </p>
      <p style="font-size: 12px; color: #d1d5db;">
        {today} · AI3DTU
      </p>
    </section>

    <!-- 引言 -->
    <section style="background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 100%); border-radius: 10px; padding: 18px 20px; margin-bottom: 30px; border: 1px solid #e0e7ff;">
      <p style="font-size: 14px; color: #374151; line-height: 1.9; text-align: justify;">
        化工工艺流程图（PFD/P&ID）是工程师的核心语言，但传统的二维黑白线图对非专业人员而言晦涩难懂。本文运用<strong style="color: #4f46e5;">AI 3D可视化技术</strong>，将20种最重要的化工核心工艺流程图转化为<strong style="color: #4f46e5;">工业灰写实风格</strong>的3D渲染图——保留完整的设备布局与管道走向，同时用金属银灰质感、彩色管道编码和内部介质可视化，让每一张工艺图都如同工业摄影大片。
      </p>
    </section>

    <!-- 声明 -->
    <section style="background: #fffbeb; border-radius: 8px; padding: 12px 16px; margin-bottom: 20px; border: 1px solid #fde68a;">
      <p style="font-size: 12px; color: #92400e; line-height: 1.8; text-align: justify; margin: 0;">
        <strong>声明：</strong>本文3D可视化图片由 <a href="https://ai3dtu.com/" style="color: #4f46e5; text-decoration: none;">AI3DTU</a> AI辅助生成，可能存在标注、布局等方面的偏差，因此将原始工艺流程图一并附上，请读者仔细鉴别，仅供参考，不作为工程设计依据。原始流程图均来源于网络，如有侵权请联系删除。转载请注明出处。
      </p>
    </section>

    <!-- 目录 -->
    <section style="background: #f9fafb; border-radius: 8px; padding: 16px 20px; margin-bottom: 30px;">
      <p style="font-size: 15px; font-weight: bold; color: #1a1a2e; margin-bottom: 10px;">📋 目录</p>
      <section style="columns: 2; column-gap: 16px;">
"""

    for proc in PROCESSES:
        html += f'        <p style="font-size: 13px; color: #4b5563; line-height: 2; break-inside: avoid;">{proc["id"]}. {proc["name_zh"]}</p>\n'

    html += f"""      </section>
    </section>

    <!-- 分隔线 -->
    <section style="text-align: center; margin: 25px 0;">
      <span style="display: inline-block; width: 40px; height: 3px; background: linear-gradient(90deg, #667eea, #764ba2); border-radius: 2px;"></span>
    </section>

    <!-- 正文内容 -->
{sections_html}

    <!-- 结尾 -->
    <section style="background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%); border-radius: 10px; padding: 24px 20px; text-align: center; margin-top: 30px;">
      <p style="color: #94a3b8; font-size: 14px; line-height: 1.8; margin-bottom: 12px;">
        以上20种化工核心工艺流程图均由<br/>
        <strong style="color: #818cf8;">AI 3D可视化引擎</strong> 自动渲染生成
      </p>
      <p style="color: #64748b; font-size: 12px; line-height: 1.6;">
        风格：工业灰写实 | 分辨率：4K
      </p>
      <section style="margin-top: 16px; padding-top: 16px; border-top: 1px solid #334155;">
        <p style="color: #475569; font-size: 12px;">
          🏭 AI3DTU · 流程行业技术可视化
        </p>
      </section>
    </section>

    <!-- 版权 -->
    <section style="text-align: center; margin-top: 20px; padding: 10px;">
      <p style="font-size: 11px; color: #d1d5db;">
        © AI3DTU · 流程行业技术可视化
      </p>
    </section>

  </section>
</body>
</html>"""

    with open(HTML_OUTPUT, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n✅ HTML文件已生成: {HTML_OUTPUT}")
    print(f"   包含 {count} 个工艺流程")
    print(f"   文件大小: {os.path.getsize(HTML_OUTPUT) / 1024:.1f} KB")


def main():
    print("=" * 60)
    print("📝 微信公众号排版HTML生成")
    print(f"   生图目录: {GEN_DIR}")
    print(f"   原图目录: {RAW_DIR} (备用)")
    print(f"   输出文件: {HTML_OUTPUT}")
    print("=" * 60)

    gen_count = len([f for f in os.listdir(GEN_DIR) if not f.startswith(".")]) if os.path.exists(GEN_DIR) else 0
    raw_count = len([f for f in os.listdir(RAW_DIR) if not f.startswith(".")]) if os.path.exists(RAW_DIR) else 0
    print(f"\n📁 生图: {gen_count} 张, 原图: {raw_count} 张")

    generate_html()


if __name__ == "__main__":
    main()
