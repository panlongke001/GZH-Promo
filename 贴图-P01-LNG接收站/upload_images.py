#!/usr/bin/env python3 -u
"""上传生成图片到微信CDN（AI3DTU账号）"""
import re, json, time, random, io, requests
from pathlib import Path

try:
    import browser_cookie3
    jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
    COOKIES = {c.name: c.value for c in jar}
except Exception as e:
    print(f"⚠️ cookie获取失败: {e}")
    COOKIES = {}

BASE_DIR   = Path(__file__).parent
GEN_DIR    = BASE_DIR / "生图"
URL_MAP_F  = BASE_DIR / "url_map.json"

TOKEN      = "469363535"
TICKET_ID  = "gh_a96bfe046444"

def compress_image(img_path, max_kb=4000, quality=85):
    from PIL import Image
    img = Image.open(img_path)
    if img.mode in ('RGBA', 'P', 'LA'):
        img = img.convert('RGB')
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True)
    data = buf.getvalue()
    while len(data) > max_kb * 1024 and quality > 50:
        quality -= 10
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality, optimize=True)
        data = buf.getvalue()
    return data

def upload_image(img_path: Path) -> str | None:
    ticket = COOKIES.get("data_ticket", COOKIES.get("slave_sid", ""))
    if not ticket:
        print(f"  ❌ 无 ticket cookie")
        return None

    file_size = img_path.stat().st_size
    MAX_BYTES = 4 * 1024 * 1024
    if file_size > MAX_BYTES:
        file_data = compress_image(img_path)
        upload_name = img_path.stem + ".jpg"
        mime = "image/jpeg"
        print(f"  📦 压缩: {file_size//1024}KB → {len(file_data)//1024}KB")
    else:
        file_data = img_path.read_bytes()
        upload_name = img_path.name
        mime = "image/png"

    ts  = int(time.time())
    seq = int(time.time() * 1000)
    url = (
        f"https://mp.weixin.qq.com/cgi-bin/filetransfer"
        f"?action=upload_material&f=json&scene=8"
        f"&writetype=doublewrite&groupid=1"
        f"&ticket_id={TICKET_ID}"
        f"&ticket={ticket}&svr_time={ts}&token={TOKEN}&lang=zh_CN&seq={seq}&t={random.random():.16f}"
    )
    headers = {
        "Referer": f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&token={TOKEN}&lang=zh_CN",
        "Origin": "https://mp.weixin.qq.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }
    files = {
        "id":               (None, f"p{seq}"),
        "name":             (None, upload_name),
        "type":             (None, mime),
        "lastModifiedDate": (None, "Wed Mar 25 2026 10:00:00 GMT+0800"),
        "size":             (None, str(len(file_data))),
        "file":             (upload_name, file_data, mime),
    }
    try:
        r = requests.post(url, files=files, cookies=COOKIES, headers=headers, timeout=60)
        r.raise_for_status()
        data = r.json()
        ret = data.get("base_resp", {}).get("ret")
        if ret == 0:
            cdn_url = data.get("cdn_url", "")
            print(f"  ✅ {cdn_url[:70]}...")
            return cdn_url
        else:
            print(f"  ❌ API错误 ret={ret}: {data.get('base_resp', {})}")
            return None
    except Exception as e:
        print(f"  ❌ 请求异常: {e}")
        return None

def main():
    url_map = json.loads(URL_MAP_F.read_text()) if URL_MAP_F.exists() else {}
    data    = json.loads((BASE_DIR / "topic_data.json").read_text())
    steps   = data.get("images", data.get("steps", []))

    print(f"🍪 Cookies: {list(COOKIES.keys())[:8]}")
    print(f"🎫 Ticket: {COOKIES.get('data_ticket', COOKIES.get('slave_sid', 'NOT FOUND'))[:20] if COOKIES else 'NONE'}\n")

    for step in steps:
        num  = step["num"]
        name = step["name"]
        key  = str(num)

        if key in url_map:
            print(f"⏭  [{num:02d}] {name} (已上传)")
            continue

        name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
        img_path  = GEN_DIR / f"{num:02d}_{name_safe}.png"
        if not img_path.exists():
            print(f"⚠️  [{num:02d}] 无图片: {img_path.name}")
            continue

        print(f"\n⬆️  [{num:02d}] {name}")
        cdn_url = upload_image(img_path)
        if cdn_url:
            url_map[key] = cdn_url
            URL_MAP_F.write_text(json.dumps(url_map, ensure_ascii=False, indent=2))
        time.sleep(0.8)

    print(f"\n✅ 完成: {len(url_map)}/{len(steps)} 张图片已上传")
    print(json.dumps(url_map, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
