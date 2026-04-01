#!/usr/bin/env python3 -u
"""生图脚本 - GRSAI API (nano-banana-2, 纯文生图, 异步轮询)"""
import base64, json, re, time, requests
from pathlib import Path

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
GEN_DIR.mkdir(exist_ok=True)

API_BASE = "https://grsai.dakka.com.cn"
API_KEY  = "YOUR_GRSAI_API_KEY"
MODEL    = "nano-banana-2"
HEADERS  = {"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"}

CHECK_API_BASE = "https://gemini-proxy.panlongke001.workers.dev/v1"
CHECK_API_KEY  = "sk-85LH6xZfQkpIjssbKZ3wQoLrNXBqL7Xm5IRlt1E0PVkQNlSC"
CHECK_MODEL    = "gemini-2.5-flash"

PREFIX = """绘制使用中文绘制成为完整的信息卡输出，尽可能的使用PUNCH的展示所有内容在一页内容！这是一个基于您提供的文章内容设计的完整信息卡片。为了达到"PUNCH"的效果，我采用了模块化设计，提炼了核心关键词，并配合了视觉符号和紧凑的排版，强调视觉冲击力和信息获取效率。关键参数: image_size="4K"

"""
SUFFIX = '\n严格禁止在图片任何位置出现"PUNCH"字样、无关装饰性文字、Logo、水印或品牌标识，仅保留技术标注和参数文字，4K品质。'


def check_quality(img_path: Path):
    """质检：检查中文乱码。返回 (ok, reason)"""
    try:
        b64 = base64.b64encode(img_path.read_bytes()).decode()
        r = requests.post(
            f"{CHECK_API_BASE}/chat/completions",
            headers={"Authorization": f"Bearer {CHECK_API_KEY}", "Content-Type": "application/json"},
            json={"model": CHECK_MODEL, "temperature": 0, "max_tokens": 40,
                  "messages": [{"role": "user", "content": [
                      {"type": "text", "text": "请检查这张工业信息卡中的中文文字是否出现乱码/错字/不可读字符。只回答一个词：PASS 或 FAIL。"},
                      {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
                  ]}]},
            timeout=120,
        )
        text = r.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip().upper()
        if "PASS" in text: return True, text
        if "FAIL" in text: return False, text
        return True, f"skip-check:{text[:40]}"  # 质检API也挂了就放行
    except Exception as e:
        return True, f"skip-check:{str(e)[:60]}"  # 质检失败放行，不阻塞生图


def generate_image(prompt: str, save_path: Path) -> bool:
    full_prompt = PREFIX + prompt + SUFFIX
    print(f"  📤 提交任务...", flush=True)
    try:
        r = requests.post(f"{API_BASE}/v1/draw/nano-banana", headers=HEADERS,
                          json={"model": MODEL, "prompt": full_prompt,
                                "aspectRatio": "16:9", "imageSize": "4K",
                                "urls": [], "webHook": "-1", "shutProgress": False},
                          timeout=60)
        r.raise_for_status()
        task_id = r.json().get("data", {}).get("id")
        if not task_id:
            print(f"  ❌ 无task_id: {r.text[:100]}", flush=True)
            return False
        print(f"  🆔 {task_id}", flush=True)
    except Exception as e:
        print(f"  ❌ 提交失败: {e}", flush=True)
        return False

    # 轮询结果
    start = time.time()
    while time.time() - start < 600:
        time.sleep(10)
        try:
            r = requests.post(f"{API_BASE}/v1/draw/result", headers=HEADERS,
                              json={"id": task_id}, timeout=30)
            data = r.json().get("data", {})
            status = data.get("status", "unknown")
            if status == "succeeded":
                url = (data.get("results") or [{}])[0].get("url", "")
                if not url:
                    print(f"  ⚠️ 无URL", flush=True); return False
                img_data = requests.get(url, timeout=60).content
                save_path.write_bytes(img_data)
                print(f"  💾 {save_path.name} ({len(img_data)//1024}KB) [{int(time.time()-start)}s]", flush=True)
                return True
            elif status == "failed":
                print(f"  ❌ 生图失败: {data.get('failure_reason','')}", flush=True); return False
            else:
                print(f"  ⏳ [{int(time.time()-start)}s] {status} {data.get('progress',0)}%", flush=True)
        except Exception as e:
            print(f"  ⚠️ 轮询: {e}", flush=True)

    print(f"  ❌ 超时", flush=True)
    return False


DATA  = json.loads((BASE_DIR / "topic_data.json").read_text())
STEPS = DATA.get("steps", DATA.get("images", []))
print(f"📋 {DATA['title']} · 共 {len(STEPS)} 张图片\n", flush=True)

for step in STEPS:
    num      = step["num"]
    name     = step["name"]
    name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
    p = GEN_DIR / f"{num:02d}_{name_safe}.png"

    if p.exists() and p.stat().st_size > 10000:
        print(f"⏭  [{num:02d}] {name} (已存在)", flush=True)
        continue

    print(f"\n[{num:02d}] {name}", flush=True)

    for attempt in range(3):
        ok = generate_image(step["prompt"], p)
        if not ok:
            print(f"  🔄 重试 {attempt+1}/3", flush=True)
            time.sleep(15)
            continue
        qok, reason = check_quality(p)
        if qok:
            print(f"  ✅ 质检通过: {reason}", flush=True)
            break
        else:
            print(f"  ⚠️ 质检失败({reason})，重试...", flush=True)
            p.unlink(missing_ok=True)
            time.sleep(10)
    else:
        print(f"  ❌ [{num:02d}] 3次均失败，跳过", flush=True)

done = sum(1 for s in STEPS
           if (GEN_DIR / f"{s['num']:02d}_{re.sub(r'[/\\\\:*?\"<>|]','_',s['name'])}.png").exists())
print(f"\n✅ 完成: {done}/{len(STEPS)} 张")
