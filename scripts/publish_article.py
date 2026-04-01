#!/usr/bin/env python3 -u
"""
通用发布脚本 —— 使用 opencli weixin publish
用法：python3 publish_article.py <文章目录路径>

opencli weixin publish 自动从已登录浏览器提取 token，无需手动配置。
"""
import json, subprocess, sys
from pathlib import Path

BASE_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
HTML_F   = BASE_DIR / "article.html"
DATA_F   = BASE_DIR / "topic_data.json"

def main():
    if not HTML_F.exists():
        print(f"❌ article.html 不存在: {HTML_F}")
        return
    if not DATA_F.exists():
        print(f"❌ topic_data.json 不存在: {DATA_F}")
        return

    data  = json.loads(DATA_F.read_text())
    title = data.get("title", BASE_DIR.name)

    print(f"🚀 发布: {title}")
    print(f"   HTML: {HTML_F}")

    cmd = [
        "opencli", "weixin", "publish",
        "--html",  str(HTML_F),
        "--title", title,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=150)
        print(r.stdout[-800:] if r.stdout else "")
        if r.returncode != 0:
            print(f"❌ {r.stderr.strip()[-300:]}")
        else:
            print("✅ 草稿已保存到微信编辑器")
    except Exception as e:
        print(f"❌ {e}")

if __name__ == "__main__":
    main()
