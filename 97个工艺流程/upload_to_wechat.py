#!/usr/bin/env python3 -u
"""
直接通过HTTP API上传图片到微信公众号图片素材库
使用Chrome的session cookies认证，无需UI自动化

用法:
  python3 upload_to_wechat.py          # 上传生图/目录下前50张
  python3 upload_to_wechat.py --test   # 只测试第1张
"""
import os, re, sys, time, json, base64
from pathlib import Path

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
OUT_JSON = BASE_DIR / "uploaded_images.json"  # 保存上传结果

# ── 从Chrome获取cookies ───────────────────────────
def get_cookies():
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        cookies = {c.name: c.value for c in jar}
        print(f"  🍪 获取到 {len(cookies)} 个cookies", flush=True)
        return cookies
    except Exception as e:
        print(f"  ❌ Cookie获取失败: {e}", flush=True)
        return {}

# ── 获取图片列表 ─────────────────────────────────
def get_images(limit=50):
    images = []
    for f in sorted(GEN_DIR.iterdir()):
        if f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'):
            m = re.match(r'^(\d+)_(.+?)_3D\.(png|jpg|jpeg|webp)$', f.name)
            if m:
                images.append({"num": int(m.group(1)), "name": m.group(2), "path": str(f), "ext": m.group(3)})
    images.sort(key=lambda x: x["num"])
    return images[:limit]

# ── 上传单张图片 ─────────────────────────────────
def upload_image(img, cookies, token, ticket, uin):
    import requests

    url = "https://mp.weixin.qq.com/cgi-bin/filetransfer"
    params = {
        "action": "upload_material",
        "f": "json",
        "scene": "1",      # 1=图文消息内图片
        "writetype": "doublewrite",
        "groupid": "1",
        "ticket_id": uin,
        "ticket": ticket,
        "svr_time": str(int(time.time())),
        "token": token,
        "lang": "zh_CN",
    }

    path = img["path"]
    ext  = img["ext"].lower()
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "image/png")

    with open(path, "rb") as f:
        file_data = f.read()

    # 微信上传接口用multipart/form-data
    files = {"upfile": (os.path.basename(path), file_data, mime)}

    headers = {
        "Referer": "https://mp.weixin.qq.com/",
        "Origin": "https://mp.weixin.qq.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }

    try:
        r = requests.post(url, params=params, files=files, cookies=cookies,
                          headers=headers, timeout=60)
        r.raise_for_status()
        data = r.json()

        if data.get("base_resp", {}).get("ret") == 0:
            cdn_url = data.get("cdn_url", "") or data.get("url", "")
            fileid  = data.get("fileid", "")
            return {"ok": True, "url": cdn_url, "fileid": fileid, "raw": data}
        else:
            err = data.get("base_resp", {}).get("err_msg", "")
            return {"ok": False, "error": f"ret={data.get('base_resp',{}).get('ret')} {err}", "raw": data}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ── 主流程 ───────────────────────────────────────
def main():
    test_mode = "--test" in sys.argv
    limit = 1 if test_mode else 50

    print("=== 微信图片批量上传 ===", flush=True)

    # 读取已有上传结果（续传）
    uploaded = {}
    if OUT_JSON.exists():
        with open(OUT_JSON) as f:
            uploaded = json.load(f)
        print(f"  已有 {len(uploaded)} 张已上传记录", flush=True)

    # 获取cookies和认证参数
    cookies = get_cookies()
    if not cookies:
        print("❌ 无法获取cookies，请确保Chrome已登录微信公众号", flush=True)
        return

    # 从cookies中获取uin
    uin = cookies.get("uin", cookies.get("wxuin", ""))
    # ticket需要从页面获取，这里用cookies里的一个值代替
    # 实际上ticket由页面JS生成，这里尝试几种方式
    ticket = cookies.get("data_ticket", cookies.get("ticket", ""))
    token  = ""  # token从URL获取，稍后手动指定

    # 读取之前保存的token
    token_file = BASE_DIR / "wechat_token.txt"
    if token_file.exists():
        token = token_file.read_text().strip()
        print(f"  使用保存的token: {token}", flush=True)

    if not token:
        token = input("请输入token（从公众号编辑器URL的token=参数）: ").strip()
        token_file.write_text(token)

    # 获取ticket
    if not ticket:
        # 从页面JS可获取，这里让用户输入或从文件读
        ticket_file = BASE_DIR / "wechat_ticket.txt"
        if ticket_file.exists():
            ticket = ticket_file.read_text().strip()

    if not ticket:
        ticket = input("请输入ticket（从页面JS的wx.data.ticket）: ").strip()
        (BASE_DIR / "wechat_ticket.txt").write_text(ticket)

    print(f"  token={token[:20]}...", flush=True)
    print(f"  ticket={ticket[:20]}...", flush=True)
    print(f"  uin={uin}", flush=True)

    # 获取图片列表
    images = get_images(limit)
    print(f"\n📤 准备上传 {len(images)} 张图片...\n", flush=True)

    ok_count = 0
    for img in images:
        key = f"{img['num']:02d}"

        # 跳过已上传
        if key in uploaded and uploaded[key].get("ok"):
            print(f"  [{key}] ✅ 已上传（跳过）: {uploaded[key].get('url','')[:60]}", flush=True)
            ok_count += 1
            continue

        print(f"  [{key}] {img['name']} ({Path(img['path']).stat().st_size//1024}KB)...", flush=True)
        result = upload_image(img, cookies, token, ticket, uin)

        uploaded[key] = {
            "ok": result["ok"],
            "num": img["num"],
            "name": img["name"],
            "url": result.get("url", ""),
            "fileid": result.get("fileid", ""),
            "error": result.get("error", ""),
        }

        if result["ok"]:
            print(f"       ✅ URL: {result.get('url','')[:70]}", flush=True)
            ok_count += 1
        else:
            print(f"       ❌ 失败: {result.get('error','')}", flush=True)
            if "raw" in result:
                print(f"       Raw: {json.dumps(result['raw'])[:200]}", flush=True)

        # 保存进度
        with open(OUT_JSON, "w", encoding="utf-8") as f:
            json.dump(uploaded, f, ensure_ascii=False, indent=2)

        time.sleep(0.5)  # 避免请求太快

    print(f"\n=== 完成: {ok_count}/{len(images)} 成功 ===", flush=True)
    print(f"  结果保存: {OUT_JSON}", flush=True)

    # 生成图片URL列表供后续使用
    urls = [(v["num"], v["name"], v["url"]) for v in sorted(uploaded.values(), key=lambda x: x.get("num",0)) if v.get("ok")]
    print(f"\n📋 成功上传 {len(urls)} 张图片的CDN URL已保存", flush=True)


if __name__ == "__main__":
    main()
