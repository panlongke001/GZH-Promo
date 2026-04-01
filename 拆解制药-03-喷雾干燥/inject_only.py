#!/usr/bin/env python3
"""
单独注入脚本 - 将已生成的HTML注入微信编辑器
使用已有的 url_map.json 和 topic_data.json
"""
import json, re, sys, time
from pathlib import Path

BASE_DIR = Path(__file__).parent
URL_MAP_FILE = BASE_DIR / "url_map.json"
DATA_FILE = BASE_DIR / "topic_data.json"

TICKET_ID = "gh_a96bfe046444"


def generate_html(topic_data, steps, url_map):
    title = topic_data["title"]
    intro = topic_data["intro"]
    conclusion = topic_data.get("conclusion", "")
    parts = []

    parts.append(
        f'<section style="text-align:center;margin-bottom:30px;">'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#0a0d1a 0%,#1a237e 50%,#0d47a1 100%);'
        f'padding:3px 22px;border-radius:20px;margin-bottom:16px;border:1px solid #1565c0;">'
        f'<span style="color:#64b5f6;font-size:12px;letter-spacing:3px;font-family:monospace;">AI3DTU · 工业可视化</span>'
        f'</section>'
        f'<h1 style="font-size:22px;color:#0d1117;line-height:1.5;font-weight:bold;margin-bottom:10px;">'
        f'{title}<br/><span style="font-size:16px;color:#1565c0;">工程剖面可视化解析</span></h1>'
        f'<p style="font-size:12px;color:#9ca3af;">AI3DTU · 工业技术可视化系列 · 2026</p>'
        f'</section>'
    )

    parts.append(
        f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#0d1b3e 100%);'
        f'border-radius:12px;padding:20px 22px;margin-bottom:24px;border:1px solid #1565c0;">'
        f'<p style="font-size:14px;color:#90caf9;line-height:1.9;text-align:justify;">{intro}</p>'
        f'</section>'
    )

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

    parts.append(
        '<section style="text-align:center;margin:20px 0;">'
        '<span style="display:inline-block;width:60px;height:2px;'
        'background:linear-gradient(90deg,#1565c0,#42a5f5,#1565c0);border-radius:2px;"></span>'
        '</section>'
    )

    for step in steps:
        num = step["num"]
        name = step["name"]
        desc = step["desc"]
        img_url = url_map.get(str(num), "")

        img_html = (
            f'<img src="{img_url}" style="max-width:100%;border-radius:8px;'
            f'box-shadow:0 4px 20px rgba(21,101,192,0.3);" />'
            if img_url else '<p style="color:#ccc;text-align:center;padding:40px 0;">（图片生成中）</p>'
        )

        parts.append(f"""<section style="margin-bottom:44px;">
  <section style="display:flex;align-items:center;margin-bottom:14px;">
    <section style="background:linear-gradient(135deg,#0a0d1a 0%,#1565c0 100%);color:#64b5f6;
      font-size:13px;font-weight:bold;padding:5px 15px;border-radius:20px;margin-right:12px;
      white-space:nowrap;font-family:monospace;border:1px solid #1e88e5;">{num:02d}</section>
    <h2 style="margin:0;padding:0;font-size:18px;color:#0d1117;line-height:1.4;font-weight:bold;">{name}</h2>
  </section>
  <section style="background:#f8faff;border-radius:8px;padding:14px 18px;margin-bottom:16px;
    border-left:3px solid #1565c0;border:1px solid #e8eaf6;">
    <p style="margin:0;font-size:14px;color:#374151;line-height:1.85;text-align:justify;">{desc}</p>
  </section>
  <section style="text-align:center;margin-bottom:8px;">
    {img_html}
    <p style="font-size:11px;color:#9ca3af;margin-top:6px;">▲ {name} · AI3DTU 工程剖面可视化</p>
  </section>
  <section style="border-bottom:1px dashed #c5cae9;margin-top:22px;"></section>
</section>""")

    if conclusion:
        parts.append(
            f'<section style="background:linear-gradient(135deg,#0a0d1a 0%,#0d1b3e 100%);'
            f'border-radius:10px;padding:20px 22px;margin-top:30px;border:1px solid #1565c0;">'
            f'<p style="color:#90caf9;font-size:14px;line-height:1.85;margin-bottom:0;">{conclusion}</p>'
            f'</section>'
        )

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


def inject_to_wechat(html_content, token, article_title):
    import re as re2
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://localhost:9222")
        print(f"已连接 Chrome", flush=True)

        # 找已有 MP 页面 or 用第一个context
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()

        # 找 token
        cur_token = token
        for pg in ctx.pages:
            m = re2.search(r'token=(\d+)', pg.url)
            if m:
                cur_token = m.group(1)
                print(f"从页面获取 token: {cur_token}", flush=True)
                break

        editor_url = (f"https://mp.weixin.qq.com/cgi-bin/appmsg"
                      f"?t=media/appmsg_edit&action=edit&type=10&token={cur_token}&lang=zh_CN")

        print(f"打开编辑器: {editor_url[:80]}", flush=True)
        try:
            with ctx.expect_page(timeout=10000) as np_info:
                ctx.pages[0].evaluate(f"window.open('{editor_url}', '_blank')")
            ep = np_info.value
        except Exception as e:
            print(f"新标签异常，直接导航: {e}", flush=True)
            ep = ctx.new_page()
            ep.goto(editor_url, timeout=60000, wait_until="domcontentloaded")

        print("等待页面加载 (30s)...", flush=True)
        time.sleep(30)

        # 尝试等待编辑器
        try:
            ep.wait_for_selector('.ProseMirror', timeout=30000)
            print("编辑器找到！", flush=True)
        except Exception as e:
            print(f"等待编辑器: {e}", flush=True)
            # 截图看看状态
            ep.screenshot(path=str(BASE_DIR / "screenshots" / "debug.png"))
            print("截图已保存到 screenshots/debug.png", flush=True)

        # 设置标题
        ep.evaluate(f"""() => {{
            const t = document.querySelector("#title") ||
                      document.querySelector("[placeholder='请在这里输入标题']");
            if (t) {{
                t.focus(); t.value = {repr(article_title)};
                t.dispatchEvent(new Event('input', {{bubbles:true}}));
                console.log('标题设置成功');
            }} else {{
                console.log('未找到标题框');
            }}
        }}""")
        print(f"标题处理完成", flush=True)
        time.sleep(1)

        # 注入内容
        result = ep.evaluate("""(html) => {
            const editor = document.querySelector('.ProseMirror');
            if (!editor) return 'no editor - available: ' + document.body.innerHTML.substring(0,200);
            editor.focus();
            document.execCommand('selectAll', false, null);
            document.execCommand('delete', false, null);
            editor.innerHTML = html;
            editor.dispatchEvent(new InputEvent('input', {bubbles: true, cancelable: true}));
            return 'ok:' + editor.innerHTML.length;
        }""", html_content)
        print(f"注入结果: {result[:200]}", flush=True)
        time.sleep(3)

        # 保存草稿
        saved = ep.evaluate("""() => {
            const btns = Array.from(document.querySelectorAll('button,.btn,span'));
            const btn = btns.find(el => el.textContent.trim() === '保存为草稿');
            if (btn) { btn.click(); return 'clicked'; }
            return 'not found - buttons: ' + btns.slice(0,5).map(b=>b.textContent.trim()).join('|');
        }""")
        print(f"保存草稿: {saved}", flush=True)
        time.sleep(4)

        (BASE_DIR / "screenshots").mkdir(exist_ok=True)
        ep.screenshot(path=str(BASE_DIR / "screenshots" / "article.png"))
        print("截图已保存", flush=True)


def main():
    topic_data = json.loads(DATA_FILE.read_text())
    url_map = json.loads(URL_MAP_FILE.read_text())
    steps = topic_data["steps"]

    print(f"生成HTML... ({len(steps)} 步骤, {len(url_map)} 张图)", flush=True)
    html = generate_html(topic_data, steps, url_map)
    print(f"HTML长度: {len(html)} 字符", flush=True)

    token_file = BASE_DIR / "wechat_token.txt"
    token = token_file.read_text().strip() if token_file.exists() else ""

    article_title = f"{topic_data['title']} | AI3DTU工程剖面可视化"
    print(f"注入微信: {article_title}", flush=True)
    inject_to_wechat(html, token, article_title)
    print("✅ 完成！", flush=True)


if __name__ == "__main__":
    main()
