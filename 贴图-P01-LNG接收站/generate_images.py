#!/usr/bin/env python3 -u
"""贴图生图脚本 - P01 LNG接收站"""
import base64, json, re, time, requests
from pathlib import Path

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
GEN_DIR.mkdir(exist_ok=True)

API_BASE = "https://gemini-proxy.panlongke001.workers.dev/v1"
API_KEY  = "sk-85LH6xZfQkpIjssbKZ3wQoLrNXBqL7Xm5IRlt1E0PVkQNlSC"
MODEL    = "gemini-3.1-flash-image"
SIZE     = "4096x2304"

CHECK_MODEL = "gemini-2.5-flash"


def check_image_text_quality(image_path: Path):
    """Return (ok, reason). ok=False means suspected garbled text."""
    try:
        b64 = base64.b64encode(image_path.read_bytes()).decode('ascii')
        payload = {
            "model": CHECK_MODEL,
            "temperature": 0,
            "max_tokens": 40,
            "messages": [{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请检查这张工业信息卡中的中文文字是否出现乱码/错字/不可读字符。只回答一个词：PASS 或 FAIL。"
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"}
                    }
                ]
            }]
        }
        r = requests.post(
            f"{API_BASE}/chat/completions",
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json=payload,
            timeout=120,
        )
        r.raise_for_status()
        content = (
            r.json()
             .get("choices", [{}])[0]
             .get("message", {})
             .get("content", "")
        )
        text = str(content).strip().upper()
        if "PASS" in text:
            return True, text
        if "FAIL" in text:
            return False, text
        return False, f"unexpected-check-result:{text[:80]}"
    except Exception as e:
        return False, f"quality-check-error:{str(e)[:120]}"


SCIFI_PREFIX = """绘制使用中文绘制成为完整的信息卡输出，尽可能的使用PUNCH的展示所有内容在一页内容！这是一个基于您提供的文章内容设计的完整信息卡片。为了达到"PUNCH"的效果，我采用了模块化设计，提炼了核心关键词，并配合了视觉符号和紧凑的排版，强调视觉冲击力和信息获取效率。关键参数: image_size="4K"

"""
SCIFI_SUFFIX = '\n严格禁止在图片任何位置出现"PUNCH"字样、无关装饰性文字、Logo、水印或品牌标识，仅保留技术标注和参数文字，4K品质。'

DATA = json.loads((BASE_DIR / "topic_data.json").read_text())
print(f"📋 {DATA['title']} · 共 {len(DATA['images'])} 张图片\n")

for img in DATA["images"]:
    num  = img["num"]
    mode = img["mode"]
    name = img["name"]
    name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
    p = GEN_DIR / f"{num:02d}_{name_safe}.png"

    if p.exists() and p.stat().st_size > 10000:
        print(f"⏭  [{num:02d}] {name} (已存在)")
        continue

    print(f"\n[{num:02d}] {mode} · {name}")
    full_prompt = SCIFI_PREFIX + img["prompt"] + SCIFI_SUFFIX

    for attempt in range(5):
        try:
            r = requests.post(
                f"{API_BASE}/images/generations",
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json={"model": MODEL, "prompt": full_prompt, "size": SIZE, "n": 1},
                timeout=180,
            )
            r.raise_for_status()
            p.write_bytes(base64.b64decode(r.json()["data"][0]["b64_json"]))
            ok, reason = check_image_text_quality(p)
            if not ok:
                try:
                    p.unlink()
                except Exception:
                    pass
                print(f"  ⚠️  质检失败（疑似乱码）: {reason}")
                time.sleep(8)
                continue
            print(f"  ✅ {p.stat().st_size // 1024}KB | 质检通过")
            time.sleep(5)
            break
        except Exception as e:
            msg = str(e)[:120]
            print(f"  ❌ {attempt+1}/5: {msg}")
            time.sleep(30 if "403" in msg else 12)

print("\n✅ 生图完成")
