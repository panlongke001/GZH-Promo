#!/usr/bin/env python3 -u
"""
Step 2: 批量调用 GRSAI 生成工业灰写实3D图
直接本地调用API，参考图用base64 data URI传递，无需COS上传
"""

import os, sys, time, json, base64, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (PROCESSES, RAW_DIR, GEN_DIR, INDUSTRIAL_GRAY_PROMPT, PROVIDER,
                    ANTIGRAVITY_BASE_URL, ANTIGRAVITY_API_KEY, ANTIGRAVITY_IMAGE_SIZE)

# GRSAI API配置
API_BASE = "https://grsai.dakka.com.cn"
API_KEY = "YOUR_GRSAI_API_KEY"
MODEL = "nano-banana-2"  # 新一代首选模型
IMAGE_SIZE = "4K"
ASPECT_RATIO = "16:9"
STRENGTH = 0.2  # 参考图影响强度，越低越保留原图布局
POLL_INTERVAL = 8
MAX_POLL_TIME = 600  # 10分钟

HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {API_KEY}",
}


def image_to_data_uri(path):
    """本地图片 → base64 data URI"""
    ext = os.path.splitext(path)[1].lower()
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".gif": "image/gif", ".webp": "image/webp"}.get(ext, "image/png")
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{data}"


def find_raw_image(pid):
    """查找原图"""
    for f in os.listdir(RAW_DIR):
        if f.startswith(f"{pid}_") and not f.startswith("."):
            return os.path.join(RAW_DIR, f)
    return None


def create_task(prompt, ref_data_uri=None):
    """创建GRSAI生图任务"""
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "aspectRatio": ASPECT_RATIO,
        "imageSize": IMAGE_SIZE,
        "urls": [ref_data_uri] if ref_data_uri else [],
        "webHook": "-1",
        "shutProgress": False,
    }
    if ref_data_uri:
        payload["strength"] = STRENGTH

    r = requests.post(f"{API_BASE}/v1/draw/nano-banana", headers=HEADERS, json=payload, timeout=60)
    r.raise_for_status()
    data = r.json()
    task_id = data.get("data", {}).get("id")
    if not task_id:
        print(f"  ❌ 无task_id: {json.dumps(data, ensure_ascii=False)[:200]}", flush=True)
        return None
    return task_id


def poll_result(task_id):
    """轮询获取结果"""
    start = time.time()
    while time.time() - start < MAX_POLL_TIME:
        time.sleep(POLL_INTERVAL)
        elapsed = int(time.time() - start)
        try:
            r = requests.post(f"{API_BASE}/v1/draw/result", headers=HEADERS,
                              json={"id": task_id}, timeout=30)
            r.raise_for_status()
            data = r.json().get("data", {})
            status = data.get("status", "unknown")
            progress = data.get("progress", 0)

            if status == "succeeded":
                url = (data.get("results") or [{}])[0].get("url", "")
                if url:
                    print(f"  ✅ 成功! [{elapsed}s]", flush=True)
                    return url
                print(f"  ⚠️ succeeded但无URL", flush=True)
                return None
            elif status == "failed":
                reason = data.get("failure_reason", "")
                error = data.get("error", "")
                print(f"  ❌ 失败: {reason} {error}", flush=True)
                return None
            else:
                print(f"  ⏳ [{elapsed}s] {status} {progress}%", flush=True)
        except Exception as e:
            print(f"  ⚠️ 轮询异常: {e}", flush=True)

    print(f"  ❌ 超时 ({MAX_POLL_TIME}s)", flush=True)
    return None


def download_image(url, save_path):
    """下载生成的图片"""
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    with open(save_path, "wb") as f:
        f.write(r.content)
    print(f"  💾 {os.path.basename(save_path)} ({len(r.content)//1024}KB)", flush=True)
    return True


def generate_one_antigravity(proc):
    """使用 Antigravity 代理生成单个工艺的3D图（同步，免费）
    - 有原图：img2img（参考图 + 提示词，保留布局）
    - 无原图：txt2img（纯文生图）
    """
    pid = proc["id"]
    name_zh = proc["name_zh"]

    print(f"\n{'='*50}", flush=True)
    print(f"[{pid}] {name_zh} [Antigravity]", flush=True)
    print(f"{'='*50}", flush=True)

    # 检查是否已生成
    for f in os.listdir(GEN_DIR):
        if f.startswith(f"{pid}_") and not f.startswith("."):
            print(f"  已存在 {f}，跳过", flush=True)
            return os.path.join(GEN_DIR, f)

    prompt = f"工艺名称：{name_zh}\n\n{INDUSTRIAL_GRAY_PROMPT}\n\n请生成{name_zh}的3D工业可视化图像。所有设备名称和管道标注必须使用简体中文。"

    # 尝试读取参考图
    ref_b64 = None
    raw_path = find_raw_image(pid)
    if raw_path:
        ref_b64 = image_to_data_uri(raw_path)  # data:image/png;base64,...
        mode = f"img2img | 参考:{os.path.basename(raw_path)}"
    else:
        mode = "txt2img（无参考图）"

    print(f"  🎨 {mode} | 模型:gemini-3.1-flash-image | 尺寸:{ANTIGRAVITY_IMAGE_SIZE}", flush=True)

    # 构造请求
    payload = {"prompt": prompt, "n": 1, "size": ANTIGRAVITY_IMAGE_SIZE}
    if ref_b64:
        payload["ref_image_b64"] = ref_b64  # 代理支持 data URI 格式

    try:
        r = requests.post(
            f"{ANTIGRAVITY_BASE_URL}/v1/images/generations",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {ANTIGRAVITY_API_KEY}"},
            json=payload,
            timeout=120,
        )
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"  ❌ 请求失败: {e}", flush=True)
        return None

    item = (data.get("data") or [{}])[0]
    b64_result = item.get("b64_json", "")
    url = item.get("url", "")

    name_safe = name_zh.replace("/", "_").replace("(", "").replace(")", "")
    save_path = os.path.join(GEN_DIR, f"{pid}_{name_safe}_3D.png")

    if b64_result:
        with open(save_path, "wb") as f:
            f.write(base64.b64decode(b64_result))
        print(f"  ✅ 成功! 💾 {os.path.basename(save_path)} ({len(b64_result)//1024}KB b64)", flush=True)
        return save_path
    elif url:
        try:
            img_r = requests.get(url, timeout=60)
            img_r.raise_for_status()
            with open(save_path, "wb") as f:
                f.write(img_r.content)
            print(f"  ✅ 成功! 💾 {os.path.basename(save_path)} ({len(img_r.content)//1024}KB)", flush=True)
            return save_path
        except Exception as e:
            print(f"  ❌ 下载失败: {e}", flush=True)
            return None
    else:
        print(f"  ❌ 无图片数据: {json.dumps(data, ensure_ascii=False)[:200]}", flush=True)
        return None


def generate_one(proc):
    """生成单个工艺的3D图"""
    pid = proc["id"]
    name_zh = proc["name_zh"]

    print(f"\n{'='*50}", flush=True)
    print(f"[{pid}] {name_zh}", flush=True)
    print(f"{'='*50}", flush=True)

    # 检查是否已生成
    for f in os.listdir(GEN_DIR):
        if f.startswith(f"{pid}_") and not f.startswith("."):
            print(f"  已存在 {f}，跳过", flush=True)
            return os.path.join(GEN_DIR, f)

    # 查找原图作为参考
    raw_path = find_raw_image(pid)
    ref_uri = None
    if raw_path:
        print(f"  📎 参考图: {os.path.basename(raw_path)} ({os.path.getsize(raw_path)//1024}KB)", flush=True)
        ref_uri = image_to_data_uri(raw_path)
        mode = "参考图模式"
    else:
        print(f"  📝 无参考图，纯文生图模式", flush=True)
        mode = "文生图模式"

    # 构建全中文提示词
    prompt = f"工艺名称：{name_zh}\n\n{INDUSTRIAL_GRAY_PROMPT}\n\n请生成{name_zh}的3D工业可视化图像。所有设备名称和管道标注必须使用简体中文。"

    print(f"  🎨 {mode} | 模型:{MODEL} | 分辨率:{IMAGE_SIZE}", flush=True)

    # 创建任务
    task_id = create_task(prompt, ref_uri)
    if not task_id:
        return None
    print(f"  📋 Task: {task_id}", flush=True)

    # 轮询结果
    image_url = poll_result(task_id)
    if not image_url:
        return None

    # 下载
    name_safe = name_zh.replace("/", "_").replace("(", "").replace(")", "")
    save_path = os.path.join(GEN_DIR, f"{pid}_{name_safe}_3D.png")
    try:
        download_image(image_url, save_path)
        return save_path
    except Exception as e:
        print(f"  ❌ 下载失败: {e}", flush=True)
        return None


def main():
    os.makedirs(GEN_DIR, exist_ok=True)

    # 已生成的
    done = {f.split("_")[0] for f in os.listdir(GEN_DIR) if not f.startswith(".") and "_" in f}
    todo = [p for p in PROCESSES if p["id"] not in done]

    gen_fn = generate_one_antigravity if PROVIDER == "antigravity" else generate_one
    provider_label = "Antigravity (免费)" if PROVIDER == "antigravity" else f"GRSAI ({MODEL})"

    print(f"=== 批量生图 === 提供商: {provider_label}", flush=True)
    print(f"  已完成: {len(done)} | 待生成: {len(todo)}", flush=True)
    print(f"  原图: {RAW_DIR}", flush=True)
    print(f"  输出: {GEN_DIR}", flush=True)

    ok = 0
    for p in todo:
        r = gen_fn(p)
        if r:
            ok += 1
        time.sleep(2)

    total = len([f for f in os.listdir(GEN_DIR) if not f.startswith(".") and "_" in f])
    print(f"\n=== 完成 本次:{ok}/{len(todo)} 总计:{total}/{len(PROCESSES)} ===", flush=True)


if __name__ == "__main__":
    main()
