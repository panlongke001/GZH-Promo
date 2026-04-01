#!/usr/bin/env python3 -u
"""
70张水处理工艺流程图批量生成3D可视化
读取原图/ -> GRSAI -> 生图/
用法：python3 generate.py [最大数量，默认70]
"""
import os, sys, time, json, base64, re, requests

# ── 路径 ──────────────────────────────────────────────
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
RAW_DIR   = os.path.join(BASE_DIR, "原图")
GEN_DIR   = os.path.join(BASE_DIR, "生图")

# ── API配置 ───────────────────────────────────────────
API_BASE  = "https://grsai.dakka.com.cn"
API_KEY   = "YOUR_GRSAI_API_KEY"
MODEL     = "nano-banana-2"
IMAGE_SIZE    = "4K"
ASPECT_RATIO  = "16:9"
STRENGTH      = 0.2
POLL_INTERVAL = 8
MAX_POLL_TIME = 600

HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {API_KEY}",
}

# ── 提示词 ────────────────────────────────────────────
PROMPT_TEMPLATE = """绘制使用中文绘制成为完整的信息卡输出，尽可能的使用PUNCH的展示所有内容在一页内容！这是一个基于您提供的文章内容设计的完整信息卡片。为了达到"PUNCH"的效果，我采用了模块化设计，提炼了核心关键词，并配合了视觉符号和紧凑的排版，强调视觉冲击力和信息获取效率。关键参数: image_size="4K"

工艺名称：{name}

基于参考的工艺流程图，生成高品质3D工业可视化图像。

【总体风格】
工业级写实3D渲染的水处理工艺流程图。将参考的2D流程图纸转化为精美的3D可视化，同时严格保持原图的全部设备布局、管道走向和流向完全不变。

【语言要求——全部使用中文】
🔴 所有设备名称、管道标注、介质名称、参数文字必须使用简体中文，不允许出现英文标签。

【背景环境】
纯白色(#ffffff)背景，无渐变、无网格线、无纹理、无地面。干净纯净，模拟工业产品摄影棚的高品质纯白无缝背景纸效果。

【配色——工业灰主色调 + 管道彩色编码】
设备主体：拉丝不锈钢银灰色，顶部高光冷白色，侧面渐变至钢铁灰，形成强烈金属立体感。
管道颜色编码（行业标准）：污水主流管暖棕橙色、曝气管翠绿色、污泥管深棕色、出水管冰蓝色、化学药剂管紫罗兰色。

【材质与质感】
设备表面高品质拉丝不锈钢质感，管道完整3D圆管效果，法兰盘结构可见。

【设备立体化】
池体、罐体突出圆柱体或方体的体积感，主光源左前上方45°冷白光，副光源右后下方柔和补光。

【剖面效果】
对核心设备进行剖切展示，内部结构（填料层/格栅/转盘/布气管）清晰可见。

【介质流动可视化】
所有管道半透明处理（管壁透明度30%），内部流动介质清晰可见，带方向性流动粒子。

【设备内部流体动态渲染——核心特色】
对所有设备内部进行精细的多相流可视化渲染：
- 曝气池/氧化沟：底部微孔曝气器产生细密气泡群，水体呈蓝绿色湍流状态，气液混合界面清晰；
- 沉淀池/二沉池：上清液区域清澈透明，污泥区呈深棕色沉积层，泥水界面明显；
- 生物滤池/接触氧化池：填料表面生物膜可见（黄绿色薄膜），气泡在填料间穿行；
- 气浮池：水面漂浮大量白色微气泡浮渣层，清水区与浮渣区分界清晰；
- 污泥浓缩/脱水设备：污泥呈深棕色高粘度流体，含水率变化体现在颜色深浅上；
- 焚烧炉：炉膛内橙红色火焰，烟气呈灰白色向上流动；
- 蒸发器：液体沸腾气泡，蒸汽呈白色半透明向上蒸发。

🔴 管线箭头严禁规则：管道的终端已经有箭头的，禁止在管线内或管线周围额外添加箭头或者三角箭头。仅使用管内流动粒子表示方向。

🔴 严格禁止：承重架、落地支腿、脚手架、钢结构底座、管廊支撑结构、地面阴影、工人人物、底部参数面板。设备悬浮在干净背景中。

严格禁止在图片任何位置出现"PUNCH"字样、无关装饰性文字、Logo、水印或品牌标识，仅保留技术标注和参数文字，4K品质。

请生成{name}的3D工业可视化图像。所有设备名称和管道标注必须使用简体中文。"""


def image_to_data_uri(path):
    ext = os.path.splitext(path)[1].lower()
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
            ".gif": "image/gif", ".webp": "image/webp"}.get(ext, "image/jpeg")
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{data}"


def create_task(prompt, ref_uri=None):
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "aspectRatio": ASPECT_RATIO,
        "imageSize": IMAGE_SIZE,
        "urls": [ref_uri] if ref_uri else [],
        "webHook": "-1",
        "shutProgress": False,
    }
    if ref_uri:
        payload["strength"] = STRENGTH
    r = requests.post(f"{API_BASE}/v1/draw/nano-banana", headers=HEADERS, json=payload, timeout=60)
    r.raise_for_status()
    data = r.json()
    task_id = data.get("data", {}).get("id")
    if not task_id:
        print(f"  ❌ 无task_id: {json.dumps(data, ensure_ascii=False)[:200]}", flush=True)
    return task_id


def poll_result(task_id):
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
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    with open(save_path, "wb") as f:
        f.write(r.content)
    print(f"  💾 {os.path.basename(save_path)} ({len(r.content)//1024}KB)", flush=True)


def get_raw_images(limit=70):
    """读取原图文件夹，返回按编号排序的列表"""
    images = []
    for fname in os.listdir(RAW_DIR):
        if fname.startswith("."):
            continue
        m = re.match(r'^(\d+)_(.+)\.(jpg|jpeg|png|webp|gif)$', fname, re.IGNORECASE)
        if m:
            num = int(m.group(1))
            name = m.group(2)
            images.append({"num": num, "name": name, "file": fname,
                           "path": os.path.join(RAW_DIR, fname)})
    images.sort(key=lambda x: x["num"])
    return images[:limit]


def already_done():
    """已生成的编号集合"""
    done = set()
    if not os.path.exists(GEN_DIR):
        return done
    for f in os.listdir(GEN_DIR):
        m = re.match(r'^(\d+)_', f)
        if m:
            done.add(int(m.group(1)))
    return done


def generate_one(item):
    num  = item["num"]
    name = item["name"]
    raw_path = item["path"]

    print(f"\n{'='*50}", flush=True)
    print(f"[{num:02d}] {name}", flush=True)
    print(f"{'='*50}", flush=True)

    size_kb = os.path.getsize(raw_path) // 1024
    print(f"  📎 参考图: {item['file']} ({size_kb}KB)", flush=True)

    try:
        ref_uri = image_to_data_uri(raw_path)
    except Exception as e:
        print(f"  ❌ 读取原图失败: {e}", flush=True)
        ref_uri = None

    prompt = PROMPT_TEMPLATE.format(name=name)
    print(f"  🎨 参考图模式 | 模型:{MODEL} | 分辨率:{IMAGE_SIZE}", flush=True)

    task_id = create_task(prompt, ref_uri)
    if not task_id:
        return None
    print(f"  📋 Task: {task_id}", flush=True)

    image_url = poll_result(task_id)
    if not image_url:
        return None

    name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
    save_path = os.path.join(GEN_DIR, f"{num:02d}_{name_safe}_3D.png")
    try:
        download_image(image_url, save_path)
        return save_path
    except Exception as e:
        print(f"  ❌ 下载失败: {e}", flush=True)
        return None


ANTIGRAVITY_URL = "https://gemini-proxy.panlongke001.workers.dev"
ANTIGRAVITY_KEY = "sk-85LH6xZfQkpIjssbKZ3wQoLrNXBqL7Xm5IRlt1E0PVkQNlSC"
ANTIGRAVITY_SIZE = "4096x2304"   # 4K 16:9，唯一接受的分辨率
ANTIGRAVITY_MODEL = "gemini-3.1-flash-image"


def generate_one_antigravity(item):
    """Antigravity 代理生图：img2img 参考原图，强制 4K 16:9"""
    num      = item["num"]
    name     = item["name"]
    raw_path = item["path"]

    print(f"\n{'='*50}", flush=True)
    print(f"[{num:02d}] {name} [Antigravity 4K]", flush=True)
    print(f"{'='*50}", flush=True)

    size_kb = os.path.getsize(raw_path) // 1024
    print(f"  📎 参考图: {item['file']} ({size_kb}KB)", flush=True)

    try:
        ref_uri = image_to_data_uri(raw_path)
    except Exception as e:
        print(f"  ❌ 读取原图失败: {e}", flush=True)
        return None

    prompt = PROMPT_TEMPLATE.format(name=name)
    print(f"  🎨 img2img | Antigravity | 4K(4096×2304)", flush=True)

    try:
        r = requests.post(
            f"{ANTIGRAVITY_URL}/v1/images/generations",
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {ANTIGRAVITY_KEY}"},
            json={"model": ANTIGRAVITY_MODEL, "prompt": prompt, "n": 1,
                  "size": ANTIGRAVITY_SIZE,
                  "ref_image_b64": ref_uri},
            timeout=180,
        )
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"  ❌ 请求失败: {e}", flush=True)
        return None

    item_data = (data.get("data") or [{}])[0]
    b64 = item_data.get("b64_json", "")
    if not b64:
        print(f"  ❌ 无图片: {json.dumps(data, ensure_ascii=False)[:200]}", flush=True)
        return None

    name_safe = re.sub(r'[/\\:*?"<>|]', '_', name)
    save_path = os.path.join(GEN_DIR, f"{num:02d}_{name_safe}_3D.png")
    with open(save_path, "wb") as f:
        f.write(base64.b64decode(b64))
    print(f"  ✅ 成功! 💾 {os.path.basename(save_path)} ({len(b64)//1024}KB)", flush=True)
    return save_path


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 70
    os.makedirs(GEN_DIR, exist_ok=True)

    all_images = get_raw_images(limit)
    done = already_done()
    todo = [img for img in all_images if img["num"] not in done]

    print(f"=== Antigravity 批量生图（4K img2img）===", flush=True)
    print(f"  分辨率: {ANTIGRAVITY_SIZE} | 原图: {RAW_DIR}", flush=True)
    print(f"  已完成: {len(done)} | 待生成: {len(todo)}", flush=True)

    ok = 0
    for item in todo:
        r = generate_one_antigravity(item)
        if r:
            ok += 1
        time.sleep(2)

    total = len(already_done())
    print(f"\n=== 完成 本次:{ok}/{len(todo)} 总计:{total}/{limit} ===", flush=True)


if __name__ == "__main__":
    main()
