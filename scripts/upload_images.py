#!/usr/bin/env python3 -u
"""
通用图片上传脚本 —— 使用 opencli weixin upload
用法：从任意文章/贴图目录调用，自动扫描 生图/ 目录，上传到微信CDN，写入 url_map.json

opencli weixin upload 会自动从已登录的浏览器提取 cookie/token，无需手动配置。
若要指定公众号，可加 --ticket-id 参数（碳氢化工: gh_a96bfe046444，ai3dtu制药: gh_cca6cbb2967d）
"""
import json, re, subprocess, sys
from pathlib import Path

BASE_DIR  = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent.parent / "设备内部-05-螺旋板换热器"
GEN_DIR   = BASE_DIR / "生图"
URL_MAP_F = BASE_DIR / "url_map.json"
TICKET_ID = sys.argv[2] if len(sys.argv) > 2 else ""   # 可选：指定公众号

def upload_one(img_path: Path) -> str:
    cmd = ["opencli", "weixin", "upload", "--image", str(img_path), "--format", "json"]
    if TICKET_ID:
        cmd += ["--ticket-id", TICKET_ID]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            print(f"  ❌ {r.stderr.strip()[:200]}")
            return ""
        data = json.loads(r.stdout)
        rows = data if isinstance(data, list) else [data]
        for row in rows:
            url = row.get("cdn_url", "")
            if url:
                print(f"  ✅ {url[:70]}...")
                return url
        print(f"  ⚠️  无 cdn_url: {r.stdout[:200]}")
    except Exception as e:
        print(f"  ❌ {e}")
    return ""

def main():
    if not GEN_DIR.exists():
        print(f"❌ 生图目录不存在: {GEN_DIR}")
        return

    url_map = json.loads(URL_MAP_F.read_text()) if URL_MAP_F.exists() else {}
    data    = json.loads((BASE_DIR / "topic_data.json").read_text())
    steps   = data.get("steps", data.get("images", []))

    print(f"📂 目录: {BASE_DIR.name}")
    print(f"🖼  共 {len(steps)} 张图片待处理\n")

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
        cdn_url = upload_one(img_path)
        if cdn_url:
            url_map[key] = cdn_url
            URL_MAP_F.write_text(json.dumps(url_map, ensure_ascii=False, indent=2))

    print(f"\n✅ 完成: {len(url_map)}/{len(steps)} 张图片已上传")

if __name__ == "__main__":
    main()
