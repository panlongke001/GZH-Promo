#!/usr/bin/env python3
"""
将文章中背景非白的原图替换为已修复白色背景的版本
流程：
1. 读取固定好的GIF (原图/)
2. 通过浏览器中的fetch上传到微信CDN (session已在浏览器中)
3. 替换文章中对应的img src
4. 保存草稿

需要先在Playwright浏览器中打开文章编辑页
"""
import asyncio, base64, os, re, sys

# 需要替换的条目 (文章36-70，原图索引从0开始每隔2个，名称→文章内图片索引)
NEEDS_FIX = {
    36: 0,   # 曝气生物滤池
    37: 2,   # 气流动力流化床
    38: 4,   # 全溶气气浮
    39: 6,   # 三相生物流化床
    40: 8,   # 射流式空气扩散
    48: 24,  # 顺流加料蒸发流程
    49: 26,  # 脱氮除磷
    50: 28,  # 完全混合法
    51: 30,  # 污泥堆肥
    52: 32,  # 污泥高温干馏裂解
    53: 34,  # 污泥水分
    54: 36,  # 污泥最终处置利用
    55: 38,  # 污水处理厂流程
    68: 64,  # 带式干燥器
    69: 66,  # 电渗折装置
}

RAW_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "原图")
TOKEN = "570105986"
UPLOAD_URL = f"https://mp.weixin.qq.com/cgi-bin/filetransfer?action=upload_cdn_file&f=json&token={TOKEN}&lang=zh_CN"


def get_gif_path(num):
    for f in os.listdir(RAW_DIR):
        if f.startswith(f"{num}_") and f.endswith('.gif'):
            return os.path.join(RAW_DIR, f)
    return None


def get_gif_b64(num):
    path = get_gif_path(num)
    if not path:
        return None
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode()


async def upload_and_replace():
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        # 连接到已有浏览器（需要已在运行）
        # 通过CDP endpoint或直接启动
        browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        pages = browser.contexts[0].pages
        page = next((pg for pg in pages if 'appmsg' in pg.url), pages[0])
        print(f"使用页面: {page.url}")

        results = {}

        for num, img_idx in NEEDS_FIX.items():
            b64 = get_gif_b64(num)
            if not b64:
                print(f"  ❌ 找不到 {num}.gif")
                continue

            print(f"  上传 {num} (img_idx={img_idx})...", flush=True)

            # 在浏览器中上传
            result = await page.evaluate(f"""async (b64Data) => {{
                const bytes = Uint8Array.from(atob(b64Data), c => c.charCodeAt(0));
                const blob = new Blob([bytes], {{type: 'image/gif'}});
                const fd = new FormData();
                fd.append('file', blob, 'image.gif');
                const resp = await fetch('{UPLOAD_URL}', {{
                    method: 'POST',
                    credentials: 'include',
                    body: fd
                }});
                return await resp.json();
            }}""", b64)

            print(f"    响应: {result}", flush=True)

            # 提取URL
            url = (result or {}).get('cdn_url') or (result or {}).get('url') or ''
            if url:
                results[img_idx] = url
                print(f"    ✅ {url[:60]}")
            else:
                print(f"    ❌ 无URL返回")

        if not results:
            print("没有成功上传任何图片")
            return

        # 替换文章中的img src
        print(f"\n替换 {len(results)} 张图片...")
        replace_js = f"""(urlMap) => {{
            const imgs = Array.from(document.querySelectorAll('img.wxw-img, img.rich_pages'));
            let count = 0;
            for (const [idxStr, newUrl] of Object.entries(urlMap)) {{
                const idx = parseInt(idxStr);
                if (imgs[idx]) {{
                    imgs[idx].src = newUrl;
                    imgs[idx].setAttribute('data-src', newUrl);
                    count++;
                }}
            }}
            return count;
        }}"""
        replaced = await page.evaluate(replace_js, {str(k): v for k, v in results.items()})
        print(f"替换了 {replaced} 张图片")

        # 保存草稿
        await page.click('button:has-text("保存为草稿")')
        await asyncio.sleep(2)
        print("✅ 草稿已保存")


if __name__ == "__main__":
    asyncio.run(upload_and_replace())
