#!/usr/bin/env python3 -u
"""
将已生成的 article_1_50.html 注入微信编辑器
方法：打开草稿 → JS DataTransfer paste 注入 HTML → 保存
"""
import re, sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).parent
HTML_FILE = BASE_DIR / "article_1_50.html"
SHOT_DIR  = BASE_DIR / "screenshots"
SHOT_DIR.mkdir(exist_ok=True)


def get_cookies():
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        return [{"name": c.name, "value": c.value, "domain": c.domain,
                 "path": c.path or "/", "secure": bool(c.secure),
                 "httpOnly": False, "sameSite": "Lax"} for c in jar]
    except:
        return []


def wait_login(page):
    print("🔐 请扫码登录（10分钟）...", flush=True)
    deadline = time.time() + 600
    while time.time() < deadline:
        time.sleep(2)
        if "token=" in page.url:
            print("✅ 登录成功", flush=True)
            return True
    return False


def open_editor(page, context):
    token_m = re.search(r'token=(\d+)', page.url)
    if not token_m:
        return None
    token = token_m.group(1)
    url = (f"https://mp.weixin.qq.com/cgi-bin/appmsg"
           f"?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN")
    try:
        with context.expect_page(timeout=8000) as np_info:
            page.evaluate(f"window.open('{url}', '_blank')")
        ep = np_info.value
        ep.wait_for_load_state("domcontentloaded", timeout=30000)
        time.sleep(4)
        return ep
    except:
        page.goto(url, timeout=60000, wait_until="domcontentloaded")
        time.sleep(4)
        return page


def set_title(ep, title):
    for sel in ["[placeholder='请在这里输入标题']", "#title", "div[placeholder*='标题']"]:
        try:
            loc = ep.locator(sel).first
            loc.wait_for(state="visible", timeout=5000)
            loc.click()
            ep.keyboard.press("Control+a")
            ep.keyboard.type(title)
            print(f"  ✅ 标题: {title}", flush=True)
            return True
        except:
            pass
    return False


def inject_html_to_editor(ep, html_content):
    """用 JS DataTransfer 将 HTML 粘贴进 ProseMirror 编辑器"""
    print("  📋 注入HTML到编辑器...", flush=True)

    # 1. 先选中/聚焦编辑器
    for sel in [".ProseMirror", "[contenteditable='true']"]:
        try:
            editor = ep.locator(sel).first
            editor.wait_for(state="visible", timeout=5000)
            editor.click()
            ep.keyboard.press("Control+a")  # 全选现有内容
            time.sleep(0.3)
            break
        except:
            pass

    # 2. 用 JS 构造 ClipboardEvent 并分发（text/html MIME）
    # 需要转义 HTML 中的反引号和反斜杠
    escaped = html_content.replace("\\", "\\\\").replace("`", "\\`")

    result = ep.evaluate(f"""
        () => {{
            const html = `{escaped}`;

            // 方法A: execCommand (兼容性最好)
            const activeEl = document.activeElement;
            if (activeEl && activeEl.isContentEditable) {{
                document.execCommand('selectAll', false, null);
                const ok = document.execCommand('insertHTML', false, html);
                if (ok) return 'execCommand:ok';
            }}

            // 方法B: ClipboardEvent DataTransfer
            const editor = document.querySelector('.ProseMirror') ||
                           document.querySelector('[contenteditable="true"]');
            if (!editor) return 'no editor found';

            editor.focus();
            document.execCommand('selectAll', false, null);

            const dt = new DataTransfer();
            dt.setData('text/html', html);
            dt.setData('text/plain', html.replace(/<[^>]*>/g, ''));

            const ev = new ClipboardEvent('paste', {{
                clipboardData: dt,
                bubbles: true,
                cancelable: true
            }});
            editor.dispatchEvent(ev);
            return 'ClipboardEvent:dispatched';
        }}
    """)
    print(f"    结果: {result}", flush=True)

    time.sleep(2)

    # 3. 截图确认
    try:
        ep.screenshot(path=str(SHOT_DIR / "after_inject.png"))
    except:
        pass

    return result and "ok" in result or "dispatched" in result


def try_source_code_mode(ep, html_content):
    """备用：尝试找源码按钮，通过剪贴板粘贴"""
    import subprocess

    print("  🔧 尝试源码模式...", flush=True)

    # 截图看工具栏
    try:
        ep.screenshot(path=str(SHOT_DIR / "toolbar.png"))
    except:
        pass

    # 扫描所有可点击元素，打印 title/text 供调试
    elements = ep.evaluate("""
        () => {
            const res = [];
            for (const el of document.querySelectorAll('[title], button, a')) {
                const rect = el.getBoundingClientRect();
                if (rect.top < 120 && rect.height > 0 && rect.width > 0) {
                    res.push({
                        tag: el.tagName,
                        text: el.textContent.trim().slice(0, 30),
                        title: el.getAttribute('title') || '',
                        class: el.className.slice(0, 40)
                    });
                }
            }
            return res;
        }
    """)
    print("  工具栏元素:", flush=True)
    for e in elements[:30]:
        if e['text'] or e['title']:
            print(f"    {e['tag']} text='{e['text']}' title='{e['title']}' class='{e['class']}'", flush=True)

    # 尝试点击含"代码"/"源"的按钮
    clicked = ep.evaluate("""
        () => {
            const keywords = ['源代码', '代码', 'HTML', '源码', 'Code'];
            for (const el of document.querySelectorAll('*')) {
                const t = el.textContent.trim();
                const title = el.getAttribute('title') || '';
                const cls = el.className || '';
                if (keywords.some(k =>
                        t === k || title.includes(k) ||
                        cls.includes('code') || cls.includes('source') || cls.includes('html')
                   ) && el.getBoundingClientRect().height > 0) {
                    el.click();
                    return t || title || cls;
                }
            }
            return null;
        }
    """)
    if clicked:
        print(f"  找到源码按钮: {clicked}", flush=True)
        time.sleep(1.5)

        # 写剪贴板
        proc = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
        proc.communicate(html_content.encode('utf-8'))

        # 全选粘贴
        for sel in ["textarea", ".source-editor textarea"]:
            try:
                ta = ep.locator(sel).first
                ta.wait_for(state="visible", timeout=3000)
                ta.click()
                ep.keyboard.press("Meta+a")
                ep.keyboard.press("Meta+v")
                time.sleep(1)
                # 确认
                for c in ["确定", "OK"]:
                    try:
                        ep.get_by_text(c, exact=True).first.click(timeout=2000)
                        break
                    except:
                        pass
                print("  ✅ 源码模式粘贴完成", flush=True)
                return True
            except:
                pass

    return False


def main():
    html_content = HTML_FILE.read_text(encoding="utf-8")
    print(f"=== 注入HTML到微信编辑器 ===", flush=True)
    print(f"  HTML: {len(html_content)} 字符，来自 {HTML_FILE.name}", flush=True)

    cookies = get_cookies()
    print(f"  🍪 cookies: {len(cookies)} 个", flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=80)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        if cookies:
            context.add_cookies(cookies)

        page = context.new_page()
        page.set_default_timeout(60000)

        print("\n🌐 打开公众号...", flush=True)
        page.goto("https://mp.weixin.qq.com/", wait_until="domcontentloaded")
        time.sleep(3)

        if "token=" not in page.url:
            if not wait_login(page):
                browser.close()
                return

        ep = open_editor(page, context)
        if not ep:
            print("❌ 编辑器打开失败", flush=True)
            browser.close()
            return

        # 设置标题
        set_title(ep, "97个石化炼油工艺流程图3D可视化（1-50）")
        time.sleep(0.5)

        # 方法1：DataTransfer注入
        ok = inject_html_to_editor(ep, html_content)

        # 方法2：尝试源码模式（备用）
        if not ok:
            ok = try_source_code_mode(ep, html_content)

        if not ok:
            print("\n⚠️ 自动注入失败，请手动操作：", flush=True)
            print(f"  1. 在编辑器找到源码/HTML按钮", flush=True)
            print(f"  2. 打开后 Cmd+A 全选 → Cmd+V 粘贴", flush=True)
            print(f"  3. HTML已复制到剪贴板", flush=True)
            import subprocess
            proc = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
            proc.communicate(html_content.encode('utf-8'))
            print(f"\n浏览器保持60秒供手动操作...", flush=True)
            time.sleep(60)
        else:
            # 保存草稿
            time.sleep(3)
            try:
                ep.get_by_text("保存为草稿", exact=True).first.click(timeout=8000)
                time.sleep(3)
                print("✅ 已保存为草稿！", flush=True)
            except Exception as e:
                print(f"⚠️ 保存失败: {e}", flush=True)
            print("\n浏览器保持15秒...", flush=True)
            time.sleep(15)

        browser.close()
    print("\n🎉 完成！", flush=True)


if __name__ == "__main__":
    main()
