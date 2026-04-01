#!/usr/bin/env python3 -u
"""
Step 1: 搜集化工核心工艺PFD/P&ID流程图（v3）
策略：百度+Bing双引擎，中英文搜索，图片质量评分排序
"""

import os, sys, time, json, hashlib, requests
from io import BytesIO
from urllib.parse import quote_plus
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import PROCESSES, RAW_DIR

TIMEOUT = 20
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"

# 每种工艺：中文搜索词 + 英文搜索词
QUERIES = {
    "01": ["合成氨装置 工艺流程图", "ammonia synthesis process flow diagram PFD"],
    "02": ["乙烯裂解装置 工艺流程图", "ethylene steam cracking process flow diagram PFD"],
    "04": ["催化裂化FCC 工艺流程图", "FCC fluid catalytic cracking process flow diagram"],
    "05": ["煤气化装置 工艺流程图", "coal gasification IGCC process flow diagram PFD"],
    "06": ["甲醇合成装置 工艺流程图", "methanol synthesis process flow diagram PFD"],
    "07": ["硫酸接触法 工艺流程图", "sulfuric acid contact process flow diagram PFD"],
    "08": ["氯碱离子膜 工艺流程图", "chlor alkali membrane cell process flow diagram"],
    "09": ["尿素合成装置 工艺流程图", "urea synthesis process flow diagram PFD"],
    "11": ["PVC聚氯乙烯 工艺流程图", "PVC polyvinyl chloride process flow diagram PFD"],
    "13": ["天然气处理装置 工艺流程图", "natural gas processing plant flow diagram PFD"],
    "14": ["环氧乙烷乙二醇 工艺流程图", "ethylene oxide glycol EO EG process flow diagram"],
    "15": ["芳烃联合装置 工艺流程图", "aromatics BTX extraction process flow diagram"],
    "16": ["制氢SMR装置 工艺流程图", "steam methane reforming hydrogen PFD process diagram"],
    "17": ["丙烯酸生产 工艺流程图", "acrylic acid production process flow diagram"],
    "18": ["醋酸甲醇羰基化 工艺流程图", "acetic acid methanol carbonylation process flow diagram"],
    "19": ["烟气脱硫脱硝 工艺流程图", "flue gas desulfurization FGD SCR process flow diagram"],
    "20": ["煤制烯烃MTO 工艺流程图", "methanol to olefins MTO CTO process flow diagram"],
}


def baidu_search(query, count=20):
    """百度图片搜索"""
    urls = []
    try:
        r = requests.get("https://image.baidu.com/search/acjson", params={
            "tn": "resultjson_com", "word": query, "pn": 0, "rn": count,
            "ie": "utf-8", "oe": "utf-8", "ct": 201326592, "cl": 2, "lm": -1, "nc": 1, "z": 3,
        }, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}, timeout=TIMEOUT)
        for item in r.json().get("data", []):
            for k in ["objURL", "middleURL", "hoverURL", "thumbURL"]:
                u = item.get(k, "")
                if u and u.startswith("http"):
                    urls.append({"url": u, "w": item.get("width", 0), "h": item.get("height", 0),
                                 "title": item.get("fromPageTitle", ""), "src": item.get("fromURL", "")})
                    break
    except Exception as e:
        print(f"    百度异常: {e}", flush=True)
    return urls


def bing_search(query, count=15):
    """Bing图片搜索"""
    urls = []
    try:
        r = requests.get("https://www.bing.com/images/search", params={
            "q": query, "first": 1, "count": count,
            "qft": "+filterui:imagesize-large",
        }, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8"}, timeout=TIMEOUT)
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", class_="iusc"):
            m = a.get("m", "")
            if m:
                try:
                    d = json.loads(m)
                    murl = d.get("murl", "")
                    if murl:
                        urls.append({"url": murl, "w": d.get("pimgw", 0), "h": d.get("pimgh", 0),
                                     "title": d.get("t", ""), "src": d.get("rurl", "")})
                except: pass
    except Exception as e:
        print(f"    Bing异常: {e}", flush=True)
    return urls


def download_validate(url):
    """下载图片并验证质量，返回 (content, ext) 或 (None, reason)"""
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Referer": "https://image.baidu.com"}, timeout=TIMEOUT)
        r.raise_for_status()
        c = r.content
        if len(c) < 10000:
            return None, "too_small"
        from PIL import Image
        img = Image.open(BytesIO(c))
        w, h = img.size
        if w < 600 or h < 300:
            return None, f"dim_{w}x{h}"
        ext = {".PNG": ".png", ".JPEG": ".jpg"}.get("." + (img.format or "PNG"), ".png")
        return c, ext
    except Exception as e:
        return None, str(e)[:40]


def score(info, content):
    """打分：越高越好"""
    s = 0
    w, h = info.get("w", 0), info.get("h", 0)
    kb = len(content) / 1024
    title = (info.get("title", "") + " " + info.get("src", "")).lower()
    # 大尺寸加分
    if w and w > 1000: s += 15
    if w and w > 1500: s += 10
    # 大文件加分
    if kb > 50: s += 10
    if kb > 100: s += 15
    if kb > 200: s += 10
    # 横向比例加分(PFD通常横向)
    if w and h and 1.1 < w/h < 3.0: s += 15
    # 专业来源加分
    pro = ["hcbbs", "chem", "process", "engineer", "pid", "pfd", "piping", "instrument",
           "docin", "book118", "hongtucad", "cnki", "refinery", "plant"]
    for p in pro:
        if p in title: s += 20; break
    # 标题关键词加分
    kw = ["流程图", "管道", "仪表", "装置", "PFD", "P&ID", "PID", "flow diagram",
          "process", "schematic", "piping"]
    for k in kw:
        if k.lower() in title: s += 10; break
    return s


def collect_one(pid, name_zh):
    """搜集单个工艺图片"""
    print(f"\n[{pid}] {name_zh}", flush=True)

    # 已存在则跳过
    for f in os.listdir(RAW_DIR):
        if f.startswith(f"{pid}_") and not f.startswith("."):
            print(f"  已存在 {f}，跳过", flush=True)
            return os.path.join(RAW_DIR, f)

    queries = QUERIES.get(pid, [f"{name_zh} 工艺流程图"])
    all_items = []

    for q in queries:
        print(f"  搜索: {q}", flush=True)
        items = baidu_search(q, 20) if any('\u4e00' <= c <= '\u9fff' for c in q) else bing_search(q, 15)
        print(f"    找到 {len(items)} 条", flush=True)
        all_items.extend(items)
        time.sleep(1)

    # 也用Bing搜一轮英文（如果上面只搜了中文）
    if len(queries) > 1:
        en_q = queries[1]
        print(f"  搜索(Bing): {en_q}", flush=True)
        items = bing_search(en_q, 15)
        print(f"    找到 {len(items)} 条", flush=True)
        all_items.extend(items)

    # 去重
    seen = set()
    unique = []
    for it in all_items:
        h = hashlib.md5(it["url"].encode()).hexdigest()
        if h not in seen:
            seen.add(h)
            unique.append(it)

    print(f"  去重后 {len(unique)} 个候选", flush=True)

    # 下载验证并打分
    candidates = []
    for i, it in enumerate(unique[:25]):  # 最多试25个
        c, ext = download_validate(it["url"])
        if c is None:
            continue
        s = score(it, c)
        candidates.append((s, c, ext, it))
        if s >= 70:  # 高分提前退出
            break

    if not candidates:
        print(f"  ❌ 无合格图片", flush=True)
        return None

    candidates.sort(key=lambda x: x[0], reverse=True)
    best_score, best_content, best_ext, best_info = candidates[0]
    name_safe = name_zh.replace("/", "_").replace("(", "").replace(")", "")
    save_path = os.path.join(RAW_DIR, f"{pid}_{name_safe}{best_ext}")
    with open(save_path, "wb") as f:
        f.write(best_content)
    print(f"  ✅ 保存 {os.path.basename(save_path)} (score={best_score}, {len(best_content)//1024}KB)", flush=True)
    return save_path


def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    existing = {f.split("_")[0] for f in os.listdir(RAW_DIR) if not f.startswith(".") and "_" in f}
    to_do = [p for p in PROCESSES if p["id"] in QUERIES and p["id"] not in existing]
    print(f"=== 搜集PFD图 ===  已有:{len(existing)} 待搜:{len(to_do)}", flush=True)

    ok = 0
    for p in to_do:
        r = collect_one(p["id"], p["name_zh"])
        if r: ok += 1
        time.sleep(2)

    total = len([f for f in os.listdir(RAW_DIR) if not f.startswith(".") and "_" in f])
    print(f"\n=== 完成 本次:{ok}/{len(to_do)} 总计:{total}/{len(PROCESSES)} ===", flush=True)

    missing = {p["id"] for p in PROCESSES} - {f.split("_")[0] for f in os.listdir(RAW_DIR) if "_" in f and not f.startswith(".")}
    if missing:
        print(f"仍缺: {sorted(missing)}", flush=True)

if __name__ == "__main__":
    main()
