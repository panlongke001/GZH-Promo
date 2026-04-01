#!/usr/bin/env python3 -u
"""
微信公众号自动发布脚本 v3
复用Chrome已有登录会话（browser_cookie3提取cookies）

用法:
  python3 publish_wechat.py debug   # 调试：截图查看页面结构
  python3 publish_wechat.py draft   # 保存草稿
  python3 publish_wechat.py publish # 直接发布
"""
import os, re, time, sys, json
from pathlib import Path

BASE_DIR   = Path(__file__).parent
GEN_DIR    = BASE_DIR / "生图"
SHOT_DIR   = BASE_DIR / "screenshots"
SHOT_DIR.mkdir(exist_ok=True)

ARTICLE_TITLE = "97个石化炼油工艺流程图3D可视化（1-50）"
NAV_TIMEOUT  = 60000
ELEM_TIMEOUT = 10000


def get_generated_images(limit=50):
    images = []
    for f in sorted(GEN_DIR.iterdir()):
        if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'):
            m = re.match(r'^(\d+)_(.+?)_3D\.(png|jpg|jpeg|webp)$', f.name)
            if m:
                images.append({"num": int(m.group(1)), "name": m.group(2), "path": str(f)})
    images.sort(key=lambda x: x["num"])
    return images[:limit]


def shot(page, name):
    p = SHOT_DIR / f"{name}.png"
    try:
        page.screenshot(path=str(p), full_page=False)
        print(f"  📸 {p.name}", flush=True)
    except:
        pass


def get_chrome_cookies_for_weixin():
    """从Chrome提取mp.weixin.qq.com的cookies"""
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        cookies = []
        for c in jar:
            cookies.append({
                "name":   c.name,
                "value":  c.value,
                "domain": c.domain,
                "path":   c.path or "/",
                "secure": bool(c.secure),
                "httpOnly": bool(getattr(c, 'has_nonstandard_attr', lambda x: False)('HttpOnly')),
                "sameSite": "Lax",
            })
        print(f"  🍪 提取到 {len(cookies)} 个微信cookies", flush=True)
        return cookies
    except Exception as e:
        print(f"  ⚠️ Cookie提取失败: {e}", flush=True)
        return []


# ─── 登录等待（备用）────────────────────────────────
def wait_for_login(page):
    print("\n🔐 请用微信扫码并在手机上确认（最多10分钟）...", flush=True)
    deadline = time.time() + 600
    last_print = time.time()
    while time.time() < deadline:
        time.sleep(2)
        url = page.url
        # 方式1：URL包含token或进入后台
        if "token=" in url or ("/cgi-bin/" in url and url != "https://mp.weixin.qq.com/cgi-bin/"):
            print(f"✅ 登录成功（URL跳转）：{url[:80]}", flush=True)
            time.sleep(2)
            return True
        # 方式2：页面上不再显示QR码（登录二维码消失）
        try:
            qr_visible = page.locator("text=微信扫一扫").count() > 0 or \
                         page.locator("text=扫码关注").count() > 0
            # 检查是否出现了后台元素
            logged_in = (page.locator("text=写文章").count() > 0 or
                         page.locator("text=内容管理").count() > 0 or
                         page.locator("text=图文消息").count() > 0 or
                         page.locator(".weui-desktop-hd").count() > 0)
            if logged_in:
                print(f"✅ 登录成功（检测到后台元素）！URL: {url[:80]}", flush=True)
                time.sleep(1)
                return True
        except:
            pass
        now = time.time()
        if now - last_print >= 15:
            elapsed = int(now - (deadline - 600))
            print(f"  等待 {elapsed}s... URL={url[:80]}", flush=True)
            shot(page, f"login_wait_{elapsed}")
            last_print = now
    print("❌ 登录超时", flush=True)
    return False


# ─── 导航到编辑器 ────────────────────────────────
def open_editor(context, page):
    """打开图文编辑器，可能会开新标签页，返回 (成功?, 编辑器page)"""
    print("\n📝 打开图文编辑器...", flush=True)
    shot(page, "10_home")

    # 方式1：从首页点击"新建内容"→图文
    try:
        # 监听新页面
        with context.expect_page(timeout=10000) as new_page_info:
            # 点击"新建内容"
            page.get_by_text("新建内容", exact=True).first.click(timeout=5000)
        new_page = new_page_info.value
        new_page.wait_for_load_state("domcontentloaded", timeout=20000)
        time.sleep(3)
        shot(new_page, "11_newpage")
        if _is_editor_page(new_page):
            print("  ✅ 新标签页打开编辑器", flush=True)
            return True, new_page
    except Exception as e:
        print(f"  新建内容失败: {e}", flush=True)

    # 方式2：直接URL跳转（在当前页）
    current_url = page.url
    token_match = re.search(r'token=(\d+)', current_url)
    if token_match:
        token = token_match.group(1)
        editor_url = (
            f"https://mp.weixin.qq.com/cgi-bin/appmsg"
            f"?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN"
        )
        print(f"  直接跳转编辑器（token={token}）...", flush=True)
        try:
            with context.expect_page(timeout=5000) as np_info:
                page.evaluate(f"window.open('{editor_url}', '_blank')")
            new_page = np_info.value
            new_page.wait_for_load_state("domcontentloaded", timeout=20000)
            time.sleep(3)
            shot(new_page, "11_editor_direct")
            if _is_editor_page(new_page):
                print("  ✅ 直接URL打开编辑器", flush=True)
                return True, new_page
        except:
            # 在当前页跳转
            try:
                page.goto(editor_url, timeout=NAV_TIMEOUT, wait_until="domcontentloaded")
                time.sleep(4)
                shot(page, "11_editor_same")
                if _is_editor_page(page):
                    return True, page
            except Exception as e:
                print(f"  编辑器跳转失败: {e}", flush=True)

    shot(page, "11_fail")
    return False, page


def _is_editor_page(page):
    for sel in ["#title", "[contenteditable]", "#ueditor_0"]:
        try:
            page.locator(sel).first.wait_for(state="visible", timeout=2000)
            return True
        except:
            pass
    return False


# ─── 编辑器操作 ──────────────────────────────────
def find_editor(page):
    """找到正文编辑区"""
    for sel in [
        "#ueditor_0",
        ".ProseMirror",
        "#js_editor_editable",
        "[contenteditable='true']",
        ".rich_media_content [contenteditable]",
    ]:
        try:
            loc = page.locator(sel).first
            loc.wait_for(state="visible", timeout=3000)
            print(f"  ✅ 编辑器: {sel}", flush=True)
            return loc, sel
        except:
            pass

    # 检查iframe
    for frame in page.frames:
        for sel in ["#ueditor_0", "[contenteditable='true']", ".ProseMirror"]:
            try:
                loc = frame.locator(sel).first
                loc.wait_for(state="visible", timeout=2000)
                print(f"  ✅ 编辑器(iframe): {sel}", flush=True)
                return loc, sel
            except:
                pass

    return None, None


def set_title(page, title):
    # 新版微信编辑器标题框
    for sel in [
        "[placeholder='请在这里输入标题']",
        "#title",
        "input[placeholder*='标题']",
        "div[placeholder*='标题']",
        ".js_title",
    ]:
        try:
            loc = page.locator(sel).first
            loc.wait_for(state="visible", timeout=3000)
            loc.click()
            page.keyboard.press("Control+a")
            page.keyboard.type(title)
            print(f"  ✅ 标题已填入: {title[:20]}...", flush=True)
            return True
        except:
            pass
    print("  ⚠️ 未找到标题框", flush=True)
    return False


def click_editor_end(page, editor_sel):
    try:
        page.locator(editor_sel).last.click()
        page.keyboard.press("Control+End")
    except:
        pass


def type_text(page, editor_sel, text):
    click_editor_end(page, editor_sel)
    page.keyboard.press("Enter")
    for i in range(0, len(text), 100):
        page.keyboard.type(text[i:i+100])
    time.sleep(0.2)


def insert_image(page, editor_sel, image_path):
    """插入一张图片到编辑器光标处"""
    click_editor_end(page, editor_sel)
    time.sleep(0.3)

    # 新版微信编辑器：顶部菜单栏的"图片"按钮
    img_btn_found = False
    try:
        # 精确匹配顶部"图片"按钮（不含子菜单的▼）
        btn = page.get_by_role("menuitem", name="图片").first
        btn.wait_for(state="visible", timeout=3000)
        btn.click()
        img_btn_found = True
        print(f"    ✅ 点击顶部图片按钮", flush=True)
    except:
        pass

    if not img_btn_found:
        # 备用：locator text精确匹配顶栏
        for sel in [
            "a:has-text('图片'):not(:has-text('视频'))",
            ".toolbar_item:has-text('图片')",
        ]:
            try:
                btn = page.locator(sel).first
                btn.wait_for(state="visible", timeout=2000)
                btn.click()
                img_btn_found = True
                break
            except:
                pass

    if not img_btn_found:
        print(f"    ⚠️ 图片按钮未找到，跳过", flush=True)
        return False

    time.sleep(1.5)

    # 弹出对话框后，选择本地上传
    # 新版微信编辑器图片对话框
    for text in ["本地上传", "本地图片", "上传图片"]:
        try:
            page.get_by_text(text, exact=True).first.click(timeout=3000)
            time.sleep(0.5)
            print(f"    点击'{text}'", flush=True)
            break
        except:
            pass

    # 等待文件选择器（有时是隐藏的input[type=file]）
    try:
        with page.expect_file_chooser(timeout=8000) as fc_info:
            # 尝试触发：点击上传按钮或者已有的file input
            try:
                page.locator("input[type='file']").last.click(force=True)
            except:
                pass
        fc_info.value.set_files(image_path)
        time.sleep(5)  # 等待上传完成
        print(f"    ✅ 图片已上传: {Path(image_path).name}", flush=True)

        # 确认插入
        for confirm in ["确定插入", "确定", "完成", "插入"]:
            try:
                page.get_by_text(confirm, exact=True).first.click(timeout=3000)
                time.sleep(1)
                print(f"    ✅ 确认插入", flush=True)
                break
            except:
                pass
        return True
    except Exception as e:
        print(f"    ⚠️ 文件上传失败: {e}", flush=True)
        # 按Esc关闭可能的对话框
        page.keyboard.press("Escape")
        time.sleep(0.5)
        return False


def save_draft(page):
    try:
        page.get_by_text("保存为草稿", exact=True).first.click(timeout=5000)
        time.sleep(2)
        print("✅ 已保存草稿", flush=True)
        return True
    except:
        pass
    for sel in [".js_save_draft", "#js_save_draft"]:
        try:
            page.locator(sel).first.click(timeout=3000)
            time.sleep(2)
            print("✅ 已保存草稿", flush=True)
            return True
        except:
            pass
    print("⚠️ 保存草稿失败", flush=True)
    return False


def do_publish(page):
    try:
        page.get_by_text("发表", exact=True).first.click(timeout=5000)
        time.sleep(2)
        for confirm in ["确认发表", "确定"]:
            try:
                page.get_by_text(confirm, exact=True).first.click(timeout=3000)
                break
            except:
                pass
        print("✅ 已发布！", flush=True)
        return True
    except:
        pass
    print("⚠️ 发布失败", flush=True)
    return False


# ════════════════════════════════════════════════════
def main():
    from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

    mode  = sys.argv[1] if len(sys.argv) > 1 else "draft"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 50

    images = get_generated_images(limit)
    print(f"=== 微信公众号发布 v3 ===", flush=True)
    print(f"  模式: {mode} | 图片: {len(images)}张", flush=True)

    # 提取Chrome的微信cookies
    wx_cookies = get_chrome_cookies_for_weixin()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=["--start-maximized"],
            slow_mo=150,
        )
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.set_default_timeout(NAV_TIMEOUT)
        page.set_default_navigation_timeout(NAV_TIMEOUT)

        # 注入Chrome cookies
        if wx_cookies:
            print(f"  🍪 注入 {len(wx_cookies)} 个WeChat cookies...", flush=True)
            try:
                context.add_cookies(wx_cookies)
                print(f"  ✅ cookies已注入", flush=True)
            except Exception as e:
                print(f"  ⚠️ cookies注入失败: {e}", flush=True)

        print("\n🌐 打开 mp.weixin.qq.com ...", flush=True)
        page.goto("https://mp.weixin.qq.com/", wait_until="domcontentloaded", timeout=NAV_TIMEOUT)
        time.sleep(3)
        shot(page, "00_start")

        # 检测登录状态
        if "token=" not in page.url:
            print(f"  当前URL: {page.url}", flush=True)
            print("  Cookie注入未生效，需要扫码登录", flush=True)
            if not wait_for_login(page):
                browser.close()
                return
        else:
            print(f"✅ 已登录！URL: {page.url[:80]}", flush=True)

        # DEBUG模式
        if mode == "debug":
            _, epage = open_editor(context, page)
            time.sleep(3)
            shot(epage, "debug_editor")
            # 打印元素
            try:
                els = epage.eval_on_selector_all(
                    "input, button, [contenteditable], a.btn",
                    "els => els.slice(0,30).map(e => ({tag:e.tagName,id:e.id||'',cls:(e.className||'').substr(0,50),text:(e.innerText||e.value||'').trim().substr(0,30)}))"
                )
                print("\n页面关键元素:")
                for el in els:
                    if el.get('text') or el.get('id'):
                        print(f"  {el}", flush=True)
            except Exception as e:
                print(f"  分析失败: {e}", flush=True)
            print("\n浏览器保持30秒供检查...", flush=True)
            time.sleep(30)
            browser.close()
            return

        # 打开编辑器
        ok, epage = open_editor(context, page)
        if not ok:
            print("❌ 无法打开编辑器，查看截图", flush=True)
            browser.close()
            return

        page = epage  # 后续操作用编辑器页面
        time.sleep(2)

        # 找编辑器
        editor_loc, editor_sel = find_editor(page)
        if not editor_loc:
            shot(page, "ERROR_no_editor")
            print("❌ 未找到编辑器", flush=True)
            browser.close()
            return

        shot(page, "20_editor_ready")
        set_title(page, ARTICLE_TITLE)
        time.sleep(0.5)

        # 开头文字
        type_text(page, editor_sel,
            "本文收录97个石化炼油核心工艺流程图的3D可视化效果（第1-50期），"
            "将传统2D P&ID/PFD图纸转化为工业灰写实3D渲染，涵盖乙烯裂解、"
            "常减压蒸馏、催化裂化、加氢裂化等石化行业全链条工艺。"
        )

        # 插入图片
        print(f"\n📤 插入 {len(images)} 张图片...", flush=True)
        failed = []
        for i, img in enumerate(images):
            print(f"  [{i+1}/{len(images)}] #{img['num']:02d} {img['name']}", flush=True)
            type_text(page, editor_sel, f"\n── #{img['num']:02d} {img['name']}")
            ok = insert_image(page, editor_sel, img["path"])
            if not ok:
                failed.append(img["num"])

        type_text(page, editor_sel, "\n── 待续：#51-97 即将发布 ──")
        shot(page, "30_done")

        if failed:
            print(f"\n⚠️  失败图片: {failed}", flush=True)

        print(f"\n✅ 内容完成！等待20秒后{mode}...", flush=True)
        time.sleep(20)

        if mode == "publish":
            do_publish(page)
        else:
            save_draft(page)

        shot(page, "40_final")
        time.sleep(5)
        browser.close()

    print("\n🎉 完成！", flush=True)


if __name__ == "__main__":
    main()
