#!/usr/bin/env python3 -u
"""生图脚本 - 使用 FREE API (Gemini)"""
import base64, json, re, time, requests
from pathlib import Path

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
GEN_DIR.mkdir(exist_ok=True)

# FREE API 配置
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

SCIFI_SUFFIX = "\n严格禁止在图片任何位置出现\"PUNCH\"字样、无关装饰性文字、Logo、水印或品牌标识，仅保留技术标注和参数文字，4K品质。"

def generate_image(prompt: str, save_path: Path) -> bool:
    full_prompt = SCIFI_PREFIX + prompt + SCIFI_SUFFIX
    print(f"  🎨 生成中...", flush=True)
    try:
        r = requests.post(
            f"{API_BASE}/images/generations",
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json={"model": MODEL, "prompt": full_prompt, "size": SIZE, "n": 1},
            timeout=180
        )
        r.raise_for_status()
        data = r.json()
        b64 = data["data"][0]["b64_json"]
        save_path.write_bytes(base64.b64decode(b64))
        print(f"  ✅ 保存: {save_path.name} ({save_path.stat().st_size//1024}KB)", flush=True)
        return True
    except Exception as e:
        print(f"  ❌ 失败: {e}", flush=True)
        if hasattr(e, 'response') and e.response is not None:
            print(f"     响应: {e.response.text[:300]}", flush=True)
        return False

def main():
    data = json.loads((BASE_DIR / "topic_data.json").read_text())
    steps = data["steps"]
    print(f"📋 共 {len(steps)} 张图片需要生成\n", flush=True)

    for step in steps:
        num  = step["num"]
        name = step["name"]
        name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
        save_path = GEN_DIR / f"{num:02d}_{name_safe}.png"

        if save_path.exists() and save_path.stat().st_size > 10000:
            print(f"⏭  [{num:02d}] {name} (已存在)", flush=True)
            continue

        print(f"\n[{num:02d}] {name}", flush=True)
        ok = generate_image(step["prompt"], save_path)
        if ok:
            time.sleep(3)  # 避免频率限制
        else:
            time.sleep(5)

    # 统计结果
    done = sum(1 for s in steps
               if (GEN_DIR / f"{s['num']:02d}_{re.sub(r'[/\\\\:*?\"<>|]', '_', s['name'])}.png").exists())
    print(f"\n✅ 完成: {done}/{len(steps)} 张图片已生成")
    print(f"📁 保存目录: {GEN_DIR}")

if __name__ == "__main__":
    main()
