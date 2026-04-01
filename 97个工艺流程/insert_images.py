#!/usr/bin/env python3 -u
"""
微信公众号编辑器图片批量插入脚本 v4
基于 Chrome DevTools MCP 实测的页面结构精准版

用法:
  python3 insert_images.py           # 保存草稿（插入全部50张）
  python3 insert_images.py publish   # 直接发布
  python3 insert_images.py --from 2  # 从第2张开始（断点续传）
"""
import os, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
RAW_DIR  = BASE_DIR / "原图"
SHOT_DIR = BASE_DIR / "screenshots"
SHOT_DIR.mkdir(exist_ok=True)

ARTICLE_TITLE = "97个石化炼油工艺流程图3D可视化（1-50）"
ARTICLE_INTRO = (
    "化工工艺流程图（PFD/P&ID）是工程师的核心语言，但传统的二维黑白线图对非专业人员"
    "而言晦涩难懂。本文将97个最重要的石化炼油工艺流程图转化为工业灰写实风格的3D渲染"
    "图——保留完整的设备布局与管道走向，同时用金属银灰质感、彩色管道编码和内部介质"
    "可视化，让每一张工艺图都如同工业摄影大片。"
)
DISCLAIMER = (
    "声明：本文3D可视化图片由 ai3dtu.com AI辅助生成，可能存在标注、布局等方面的偏差，"
    "仅供参考，不作为工程设计依据。原始流程图均来源于网络，如有侵权请联系删除。"
    "转载请注明出处。"
)


def get_images(start=1, limit=50):
    images = []
    for f in sorted(GEN_DIR.iterdir()):
        if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'):
            m = re.match(r'^(\d+)_(.+?)_3D\.(png|jpg|jpeg|webp)$', f.name)
            if m:
                num = int(m.group(1))
                if num >= start:
                    images.append({"num": num, "name": m.group(2), "path": str(f)})
    images.sort(key=lambda x: x["num"])
    return images[:limit]


def get_raw_image(num):
    """获取原始P&ID图路径"""
    for f in RAW_DIR.iterdir():
        m = re.match(rf'^{num:02d}_', f.name)
        if m:
            return str(f)
    return None


def shot(page, name):
    p = SHOT_DIR / f"{name}.png"
    try:
        page.screenshot(path=str(p))
    except:
        pass


def get_cookies():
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
                "httpOnly": False,
                "sameSite": "Lax",
            })
        return cookies
    except:
        return []


def wait_login(page):
    """等待扫码登录"""
    print("🔐 请扫码登录（10分钟）...", flush=True)
    deadline = time.time() + 600
    while time.time() < deadline:
        time.sleep(2)
        url = page.url
        if "token=" in url:
            print(f"✅ 登录成功 token={re.search(r'token=(\d+)', url).group(1)}", flush=True)
            return True
    print("❌ 超时", flush=True)
    return False


def open_editor(page, context):
    """打开新建图文编辑器"""
    print("📝 打开编辑器...", flush=True)
    token_m = re.search(r'token=(\d+)', page.url)
    if not token_m:
        return None
    token = token_m.group(1)

    editor_url = (
        f"https://mp.weixin.qq.com/cgi-bin/appmsg"
        f"?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN"
    )

    # 用window.open在新标签页打开
    try:
        with context.expect_page(timeout=8000) as np_info:
            page.evaluate(f"window.open('{editor_url}', '_blank')")
        ep = np_info.value
        ep.wait_for_load_state("domcontentloaded", timeout=30000)
        time.sleep(4)
        shot(ep, "editor_open")
        return ep
    except:
        # 在当前页跳转
        page.goto(editor_url, timeout=60000, wait_until="domcontentloaded")
        time.sleep(4)
        return page


def set_title(ep, title):
    """设置文章标题"""
    for sel in ["[placeholder='请在这里输入标题']", "#title", "div[placeholder*='标题']"]:
        try:
            loc = ep.locator(sel).first
            loc.wait_for(state="visible", timeout=5000)
            loc.click()
            ep.keyboard.press("Control+a")
            ep.keyboard.type(title)
            print(f"  ✅ 标题: {title[:30]}", flush=True)
            return True
        except:
            pass
    print("  ⚠️ 标题框未找到", flush=True)
    return False


def get_editor_sel(ep):
    """找正文编辑器选择器"""
    for sel in [".ProseMirror", "#ueditor_0", "[contenteditable='true']"]:
        try:
            ep.locator(sel).first.wait_for(state="visible", timeout=3000)
            return sel
        except:
            pass
    return ".ProseMirror"


def click_end(ep, editor_sel):
    """点击编辑器末尾"""
    try:
        ep.locator(editor_sel).last.click()
        ep.keyboard.press("Control+End")
    except:
        pass


def type_text(ep, editor_sel, text):
    """向编辑器末尾输入文字"""
    click_end(ep, editor_sel)
    ep.keyboard.press("Enter")
    ep.keyboard.type(text)
    time.sleep(0.2)


def insert_image_to_editor(ep, editor_sel, img_path, img_name, img_num):
    """
    在编辑器末尾插入一张图片
    流程：click editor → click 图片 button → click 选择文件 → upload → confirm
    """
    # 0. 确保光标在末尾
    click_end(ep, editor_sel)

    # 1. 点击顶部「图片」按钮（关键步骤）
    clicked = False
    # 方法A：直接用JS找并点击（最可靠）
    try:
        result = ep.evaluate("""
            () => {
                // 找到包含'图片'文字的顶部菜单项（不是音频、视频等其他菜单项）
                const allA = Array.from(document.querySelectorAll('a, button, li, span'));
                const imgBtn = allA.find(el => {
                    const rect = el.getBoundingClientRect();
                    const text = el.textContent.trim();
                    return rect.top < 60 && rect.height > 0 && text.startsWith('图片');
                });
                if (imgBtn) {
                    imgBtn.click();
                    return imgBtn.tagName + ':' + imgBtn.className.substr(0,30);
                }
                return null;
            }
        """)
        if result:
            clicked = True
            print(f"    JS点击图片按钮: {result}", flush=True)
    except:
        pass

    # 方法B：Playwright定位器
    if not clicked:
        for loc_expr in [
            ep.get_by_text("图片", exact=False).first,
            ep.locator("text=图片").first,
        ]:
            try:
                loc_expr.click(timeout=3000)
                clicked = True
                break
            except:
                pass

    if not clicked:
        print(f"    ❌ 未找到图片按钮，跳过 #{img_num}", flush=True)
        return False

    time.sleep(1.2)

    # 2. 找文件选择器并上传
    # 微信编辑器的文件输入框是隐藏的input[type=file]
    try:
        with ep.expect_file_chooser(timeout=6000) as fc_info:
            # 点击"本地上传"或"选择文件"
            for text in ["本地上传", "选择文件", "上传图片"]:
                try:
                    ep.get_by_text(text, exact=True).first.click(timeout=2000)
                    break
                except:
                    pass
            else:
                # 直接点击隐藏的file input
                try:
                    ep.locator("input[type='file']").last.click(force=True)
                except:
                    pass

        fc_info.value.set_files(img_path)
        print(f"    📤 上传中: {Path(img_path).name}", flush=True)

        # 等待上传（大图需要更长时间）
        size_kb = Path(img_path).stat().st_size // 1024
        wait_time = max(8, min(30, size_kb // 500))
        time.sleep(wait_time)

        # 3. 确认插入（有些版本需要点确认）
        for confirm in ["确定插入", "确定", "完成", "插入图片"]:
            try:
                ep.get_by_text(confirm, exact=True).first.click(timeout=2000)
                time.sleep(1)
                break
            except:
                pass

        print(f"    ✅ #{img_num:02d} {img_name[:20]} 插入成功", flush=True)
        return True

    except Exception as e:
        print(f"    ❌ #{img_num:02d} 上传失败: {e}", flush=True)
        # 关闭可能残留的对话框
        try:
            ep.keyboard.press("Escape")
        except:
            pass
        time.sleep(0.5)
        return False


def save_draft(ep):
    """保存为草稿"""
    try:
        ep.get_by_text("保存为草稿", exact=True).first.click(timeout=8000)
        time.sleep(3)
        shot(ep, "saved_draft")
        print("✅ 已保存为草稿！", flush=True)
        return True
    except Exception as e:
        print(f"⚠️ 保存失败: {e}", flush=True)
        return False


def do_publish(ep):
    """发表文章"""
    try:
        ep.get_by_text("发表", exact=True).first.click(timeout=8000)
        time.sleep(2)
        for confirm in ["确认发表", "确定"]:
            try:
                ep.get_by_text(confirm, exact=True).first.click(timeout=3000)
                break
            except:
                pass
        shot(ep, "published")
        print("✅ 文章已发布！", flush=True)
        return True
    except Exception as e:
        print(f"⚠️ 发布失败: {e}", flush=True)
        return False


# ════════════════════════════════════════════════════
def main():
    mode     = "draft"
    start_from = 1
    for arg in sys.argv[1:]:
        if arg == "publish":
            mode = "publish"
        elif arg == "--from" and sys.argv.index(arg) + 1 < len(sys.argv):
            start_from = int(sys.argv[sys.argv.index(arg) + 1])

    images = get_images(start=start_from, limit=50)
    print(f"=== 微信图文批量插入 v4 ===", flush=True)
    print(f"  模式: {mode} | 从第{start_from}张开始 | 共{len(images)}张", flush=True)

    cookies = get_cookies()
    print(f"  🍪 cookies: {len(cookies)} 个", flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=100)
        context = browser.new_context(viewport={"width": 1440, "height": 900})

        if cookies:
            context.add_cookies(cookies)

        page = context.new_page()
        page.set_default_timeout(60000)

        print("\n🌐 打开公众号...", flush=True)
        page.goto("https://mp.weixin.qq.com/", wait_until="domcontentloaded")
        time.sleep(3)
        shot(page, "start")

        if "token=" not in page.url:
            if not wait_login(page):
                browser.close()
                return

        # 打开编辑器
        ep = open_editor(page, context)
        if not ep:
            print("❌ 编辑器打开失败", flush=True)
            browser.close()
            return

        editor_sel = get_editor_sel(ep)
        print(f"  编辑器: {editor_sel}", flush=True)

        # 设置标题（仅从第1张开始时）
        if start_from == 1:
            set_title(ep, ARTICLE_TITLE)
            time.sleep(0.5)

            # 插入简介文字
            type_text(ep, editor_sel, ARTICLE_INTRO)
            time.sleep(0.3)
            type_text(ep, editor_sel, DISCLAIMER)

        # ── 逐张插入图片 ─────────────────────────────
        print(f"\n📤 开始插入图片...", flush=True)
        failed = []

        for i, img in enumerate(images):
            num  = img["num"]
            name = img["name"]

            print(f"\n  [{i+1}/{len(images)}] #{num:02d} {name}", flush=True)

            # 在图片前添加标题
            type_text(ep, editor_sel, f"#{num:02d}  {name}")

            # 插入3D可视化图
            ok = insert_image_to_editor(ep, editor_sel, img["path"], name, num)
            if not ok:
                failed.append(num)

            # 每10张保存一次进度
            if (i + 1) % 10 == 0:
                print(f"\n  💾 自动保存进度（已完成{i+1}张）...", flush=True)
                try:
                    ep.get_by_text("保存为草稿", exact=True).first.click(timeout=5000)
                    time.sleep(2)
                    print(f"  ✅ 草稿已保存", flush=True)
                except:
                    pass

            time.sleep(0.5)

        # 结尾文字
        type_text(ep, editor_sel, "—— 续篇 #51~97 即将发布 ——")

        shot(ep, "content_done")

        if failed:
            print(f"\n⚠️ 插入失败: {failed}", flush=True)

        print(f"\n✅ 内容完成！失败{len(failed)}张", flush=True)

        # 最终保存/发布
        time.sleep(3)
        if mode == "publish":
            do_publish(ep)
        else:
            save_draft(ep)

        print("\n浏览器保持10秒...", flush=True)
        time.sleep(10)
        browser.close()

    print("\n🎉 完成！", flush=True)


if __name__ == "__main__":
    main()
