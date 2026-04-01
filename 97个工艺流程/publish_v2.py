#!/usr/bin/env python3 -u
"""
微信公众号排版发布 v2
核心改进：每张图上传后立即捕获其CDN URL，精确建立 num→{raw_url, gen_url} 映射
避免因上传失败导致后续图片错位
"""
import re, sys, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
RAW_DIR  = BASE_DIR / "原图"
SHOT_DIR = BASE_DIR / "screenshots"
SHOT_DIR.mkdir(exist_ok=True)

URL_MAP_FILE = BASE_DIR / "url_map.json"   # 断点续传：已上传的URL映射

ARTICLE_TITLE = "97个石化炼油工艺流程图3D可视化（1-50）"
ARTICLE_INTRO = (
    "化工工艺流程图（PFD/P&ID）是工程师的核心语言，但传统的二维黑白线图对非专业人员"
    "而言晦涩难懂。本文将97个最重要的石化炼油工艺流程图转化为工业灰写实风格的3D渲染"
    "图——保留完整的设备布局与管道走向，同时用金属银灰质感、彩色管道编码和内部介质"
    "可视化，让每一张工艺图都如同工业摄影大片。"
)
DISCLAIMER = (
    "声明：本文3D可视化图片由 ai3dtu.com AI辅助生成，可能存在标注、布局等方面的偏差，"
    "仅供参考，不作为工程设计依据。原始流程图均来源于网络，如有侵权请联系删除。"
    "转载请注明出处。"
)

DESCRIPTIONS = {
    1:  "乙烯裂解装置的核心环节。原料烃在裂解炉管内经高温（750-870°C）热裂解生成乙烯、丙烯等烯烃，高温裂解气随即进入急冷换热器（TLE）快速降温，防止二次反应，同时回收高压蒸汽。",
    2:  "裂解气经急冷后含有大量C₂以上组分及酸性气体，需经多段离心压缩机加压至3.7MPa左右，同时在各段间冷却脱水，为后续深冷分离创造条件。",
    3:  "在深冷分离序列中，脱甲烷塔将甲烷和氢气从C₂+混合物中分离出去，塔顶得到富氢尾气供燃料或PSA提纯，塔釜液进入下一步分离。",
    4:  "C₂馏分中含有少量乙炔需先经选择加氢脱除至1ppm以下，再经乙烯精馏塔分离得到聚合级乙烯产品（纯度≥99.95%），塔釜乙烷循环裂解。",
    5:  "C₃馏分经脱丙烷塔与C₄+分离后，C₃中含有丙炔/丙二烯需加氢脱除，再经丙烯精馏塔（一般超过100块板）分离得到聚合级丙烯（纯度≥99.6%），丙烷循环利用。",
    6:  "乙烯装置的丙烯制冷系统为深冷分离提供-40°C左右的冷量，采用蒸气压缩制冷循环，丙烯压缩机分三段压缩，各级提供不同温位的冷凝冷量。",
    7:  "乙烯制冷系统提供-100°C级深冷冷量，乙烯压缩机与丙烯制冷系统形成复叠制冷，是深冷分离流程中能耗最高的部分，制冷效率直接影响整体经济性。",
    8:  "原油中含有氯化物、硫酸盐等盐分及悬浮水，需经电脱盐罐（单级或双级）注水破乳，在高压电场（15-35kV）作用下聚结脱除，防止后续设备腐蚀结垢。",
    9:  "燃料型蒸馏装置主要生产汽油、航煤、柴油及重油，常压塔与减压塔串联操作，减压塔顶部采用蒸汽喷射抽真空，使重油在较低温度下蒸馏避免热裂解。",
    10: "燃料-润滑油型蒸馏在燃料型基础上增加润滑油馏分侧线，减压塔需更严格的切割精度，各侧线润滑油馏分送往润滑油精制单元进一步加工。",
    11: "化工型蒸馏装置以提供蒸汽裂解原料为主要目的，常压塔侧线轻石脑油、重石脑油、煤油馏分按裂解原料规格切割，减压塔提供裂解重质原料。",
    12: "分段式连续炼油将蒸馏、裂化、重整等主要工艺单元串联布置，中间物流直接传递无需中间罐存储，减少能耗和占地，适合规模化一体化炼厂。",
    13: "离子交换膜电解槽将饱和食盐水电解，阳极侧产生氯气、阴极侧产生烧碱和氢气，离子膜仅允许Na⁺通过而阻止Cl⁻和OH⁻互窜，烧碱浓度可达32-35%。",
    14: "混合型减压塔同时具有湿式（蒸汽汽提）和干式操作区域，上部干式段用于切割润滑油馏分，下部湿式段提高汽提效率，适合燃料-润滑油联合型减压蒸馏。",
    15: "催化氧化脱硫醇（Merox）工艺以碱液为提取剂，在钴酞菁催化剂作用下将硫醇氧化为二硫化物，用于汽油、煤油脱臭精制，使产品铜片腐蚀达标。",
    16: "分子筛（3A/4A/5A型）具有均一微孔结构，通过选择性吸附脱除轻烃中的水分、H₂S、CO₂等杂质，吸附饱和后经热再生循环使用，实现连续深度干燥精制。",
    17: "铜-13X分子筛复合吸附剂先由铜离子与硫醇生成铜硫醇盐络合吸附，再以13X分子筛吸附较重硫醇，可将汽油硫醇含量降至2mg/kg以下，无碱液废水排放。",
    18: "双炉热裂化采用两台管式加热炉（原料炉和循环炉）串联，通过调节两炉温度和循环比灵活控制裂化深度，适合生产不同比例的汽油和燃料油。",
    19: "单炉热裂化使用一台加热炉在20-70atm、480-500°C条件下对重质馏分油进行热裂化，流程简单，主要产品为裂化汽油和轻柴油，同时产出焦炭和燃料气。",
    20: "减粘裂化在较缓和条件下（460-510°C、低压）对减压渣油进行轻度热裂化，使渣油黏度大幅降低以满足燃料油运输规格，转化率10-20%，结焦风险低。",
    21: "UHP（Ultra High Purity）连续重整催化剂再生系统采用移动床技术，待生催化剂由反应器底部连续引出经烧焦、氯化、还原后循环回第一反应器，维持催化剂高活性。",
    22: "甘醇类溶剂（二乙二醇/三乙二醇）对芳烃具有优异选择性，抽提塔中富溶剂经汽提塔蒸出芳烃后循环使用，适用于芳烃含量较低的重整生成油抽提。",
    23: "二甲基亚砜（DMSO）对芳烃溶解度大、选择性高，抽提后溶剂用水反萃取回收，兼具无毒、沸点高（189°C）的优点，适用于高芳烃含量原料。",
    24: "环丁砜抽提工艺是目前工业上最广泛应用的芳烃抽提技术（如Sulfolane工艺），在抽提蒸馏塔中实现芳烃与非芳烃的高效分离，纯苯纯度可达99.99%。",
    25: "三塔流程包括苯塔、甲苯塔和二甲苯塔顺序分馏，适合处理芳烃含量适中的原料，流程简洁，各产品规格通过回流比调节，投资和操作费用较低。",
    26: "五塔流程在三塔基础上增加预分馏塔和C₉⁺重芳烃塔，可更精细处理宽沸程芳烃原料，提高各组分回收率，适用于大型联合芳烃联合装置。",
    27: "加氢精制在中压氢气（3-10MPa）和催化剂（Co-Mo或Ni-Mo/Al₂O₃）作用下脱除油品中的硫、氮、氧化合物及金属，饱和烯烃，改善产品颜色和稳定性。",
    28: "热壁反应器壁温与物料温度接近，反应器外壁直接承受操作温度，适用于临氢操作环境（加氢裂化/加氢精制），需严格控制Nelson曲线防止氢腐蚀。",
    29: "循环氢经高压吸收塔（胺洗或DEA脱硫）将加氢反应生成的H₂S降至100ppm以下，再返回反应器循环利用，防止H₂S累积影响催化剂活性和产品硫含量。",
    30: "渣油加氢处理在高压（15-20MPa）、高温（380-420°C）和多段催化剂床层条件下，脱除渣油中金属（Ni/V）、硫、氮，降低残炭值，为催化裂化提供优质原料。",
    31: "一段一次通过流程中原料在单一反应器组中裂化，未转化油不循环直接作为产品（尾油）出装置，适合生产中间馏分油或尾油作为乙烯裂解料的场合。",
    32: "燃料-润滑油型加氢裂化分馏系统将加氢裂化生成物按沸点切割为石脑油、航煤、柴油及润滑油基础油馏分，各侧线经汽提塔严格控制闪点和倾点规格。",
    33: "串联全循环流程中两组反应器串联，第二组专门处理未转化油，所有重组分循环至高转化率（>95%），产品以轻石脑油和中间馏分油为主，氢耗较高。",
    34: "高压二段加氢裂化第一段以脱氮脱硫精制为主，第二段使用分子筛催化剂进行深度裂化，两段分别优化催化剂体系，转化率高，产品选择性好。",
    35: "延迟焦化将减压渣油加热至495-510°C后迅速进入焦炭塔，热裂化反应在塔内「延迟」发生，生焦量15-30%，液体产品包括焦化石脑油、柴油和蜡油。",
    36: "延迟焦化装置通常设两台焦炭塔交替操作：一台充焦（约16-24h）时另一台进行水力除焦，通过切换四通阀实现连续进料，除焦后焦炭由水力切割器破碎排出。",
    37: "高低并列式反应再生系统中提升管反应器与再生器并排布置，高效旋风分离器实现油气与催化剂快速分离，催化剂在再生器内烧焦后由斜管返回提升管底部。",
    38: "同轴式装置将提升管、沉降器和再生器在同一垂直轴上叠置，占地面积小，催化剂循环路径短，压降低，适合改扩建项目或用地紧张的场合。",
    39: "催化裂化分馏塔底部循环油浆冷却后部分返塔打入塔底洗涤段脱除催化剂粉末，顶部油气经换热冷凝回流，侧线抽出富气、粗汽油、轻循环油、重循环油等产品。",
    40: "双塔吸收稳定系统用吸收塔和再吸收塔分别回收富气中的C₃、C₄组分，解吸塔脱除溶解轻组分，稳定塔将汽油中C₄以下切除至满足蒸气压要求，最终得到稳定汽油。",
    41: "带取热器的两段再生系统在第二再生器设置外取热器，通过催化剂循环量调节取热量，维持再生温度在680-720°C防止催化剂水热失活，适用于重油渣油催化裂化。",
    42: "无取热设施的渣油催化裂化再生系统依靠原料预热温度和剂油比调节再生温度，适用于原料残炭值较低（<6wt%）的场合，系统更简单，但操作灵活性稍低。",
    43: "内溢流管前置烧焦罐再生器中，前置烧焦罐（Fast Burn）完成大部分焦炭燃烧，稀相区补充完全再生，通过内置溢流管控制催化剂在两区的分配，再生效率高。",
    44: "外循环管将前置烧焦罐与主再生器通过外部立管连接，催化剂循环量通过滑阀精确控制，可独立调节两区烧焦强度，操作弹性更大，便于检修。",
    45: "快速床再生器利用高气速（>1m/s）在再生器内建立快速流化床，催化剂经过烧焦区后由旋风分离器收集再循环，两段烟气串联节约鼓风机动力消耗。",
    46: "后置烧焦罐系统将主再生器完成初步再生的催化剂引入后置烧焦罐进行深度再生，使碳含量降至0.05wt%以下，主要操作参数包括温度、气速和催化剂停留时间。",
    47: "催化裂化能量回收系统将再生烟气（650-730°C）经烟气轮机膨胀做功驱动主风机（回收能量60-70%），余热锅炉回收剩余热量产生蒸汽，整体能量利用率>85%。",
    48: "原料油预处理单元将减压蜡油、渣油等重质原料经换热升温至200-280°C后注入提升管底部，喷嘴雾化后与高温再生催化剂接触汽化，瞬间完成裂化反应。",
    49: "汽提段位于沉降器底部，用1.5-3kg/t原料的水蒸气将待生催化剂上吸附的油气置换出来，减少催化剂带入再生器的油气量，降低焦炭产率和氢含量。",
    50: "连续重整反应系统包括4台串联移动床反应器，催化剂从上而下连续移动，原料在500-520°C、0.35-0.5MPa条件下脱氢环化为芳烃，氢气作为副产品回收利用。",
}


def get_images(start=1, end=50):
    images = []
    for f in sorted(RAW_DIR.iterdir()):
        m = re.match(r'^(\d+)_(.+?)\.(jpg|jpeg|png|webp)$', f.name)
        if not m:
            continue
        num = int(m.group(1))
        if not (start <= num <= end):
            continue
        name = m.group(2)
        # 找3D图（尝试多种文件名格式）
        gen_path = None
        for ext in ['png', 'jpg', 'jpeg', 'webp']:
            t = GEN_DIR / f"{num:02d}_{name}_3D.{ext}"
            if t.exists():
                gen_path = str(t)
                break
        images.append({"num": num, "name": name,
                        "raw_path": str(f), "gen_path": gen_path})
    return sorted(images, key=lambda x: x["num"])


def get_cookies():
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        return [{"name": c.name, "value": c.value, "domain": c.domain,
                 "path": c.path or "/", "secure": bool(c.secure),
                 "httpOnly": False, "sameSite": "Lax"} for c in jar]
    except:
        return []


def wait_login(page):
    print("🔐 请扫码登录（10分钟）...", flush=True)
    deadline = time.time() + 600
    while time.time() < deadline:
        time.sleep(2)
        if "token=" in page.url:
            print("✅ 登录成功", flush=True)
            return True
    return False


def open_editor(page, context):
    token_m = re.search(r'token=(\d+)', page.url)
    if not token_m:
        return None
    token = token_m.group(1)
    url = (f"https://mp.weixin.qq.com/cgi-bin/appmsg"
           f"?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN")
    try:
        with context.expect_page(timeout=8000) as np_info:
            page.evaluate(f"window.open('{url}', '_blank')")
        ep = np_info.value
        ep.wait_for_load_state("domcontentloaded", timeout=30000)
        time.sleep(4)
        return ep
    except:
        page.goto(url, timeout=60000, wait_until="domcontentloaded")
        time.sleep(4)
        return page


def set_title(ep, title):
    for sel in ["[placeholder='请在这里输入标题']", "#title", "div[placeholder*='标题']"]:
        try:
            loc = ep.locator(sel).first
            loc.wait_for(state="visible", timeout=5000)
            loc.click()
            ep.keyboard.press("Control+a")
            ep.keyboard.type(title)
            print(f"  ✅ 标题设置完成", flush=True)
            return True
        except:
            pass
    return False


def get_last_img_url(ep):
    """获取编辑器中最后一张图片的URL"""
    return ep.evaluate("""
        () => {
            const imgs = document.querySelectorAll('.ProseMirror img, [contenteditable] img');
            if (!imgs.length) return null;
            const last = imgs[imgs.length - 1];
            return last.src || last.getAttribute('data-src') || null;
        }
    """)


def get_img_count(ep):
    return ep.evaluate("""
        () => document.querySelectorAll('.ProseMirror img, [contenteditable] img').length
    """)


def upload_one_image(ep, img_path):
    """上传一张图片，返回其CDN URL（上传前后对比img数量）"""
    count_before = get_img_count(ep)

    # 点击图片按钮
    ep.evaluate("""
        () => {
            const btn = Array.from(document.querySelectorAll('a,button,li,span')).find(el => {
                const r = el.getBoundingClientRect();
                return r.top < 60 && r.height > 0 && el.textContent.trim().startsWith('图片');
            });
            if (btn) btn.click();
        }
    """)
    time.sleep(1.2)

    # 上传文件
    try:
        with ep.expect_file_chooser(timeout=6000) as fc_info:
            for text in ["本地上传", "选择文件", "上传图片"]:
                try:
                    ep.get_by_text(text, exact=True).first.click(timeout=2000)
                    break
                except:
                    pass
            else:
                try:
                    ep.locator("input[type='file']").last.click(force=True)
                except:
                    pass
        fc_info.value.set_files(img_path)
    except Exception as e:
        print(f"      file chooser失败: {e}", flush=True)
        try:
            ep.keyboard.press("Escape")
        except:
            pass
        return None

    # 等待上传
    size_kb = Path(img_path).stat().st_size // 1024
    wait_time = max(8, min(25, size_kb // 500))
    time.sleep(wait_time)

    # 点确认
    for confirm in ["确定插入", "确定", "完成", "插入图片"]:
        try:
            ep.get_by_text(confirm, exact=True).first.click(timeout=2000)
            time.sleep(1)
            break
        except:
            pass

    # 检查是否新增了图片
    count_after = get_img_count(ep)
    if count_after > count_before:
        url = get_last_img_url(ep)
        return url
    else:
        # 没有新图片插入，上传失败
        try:
            ep.keyboard.press("Escape")
        except:
            pass
        return None


def generate_html(images, url_map):
    """根据 url_map = {num: {'raw': url, 'gen': url}} 生成HTML"""
    parts = []
    parts.append(
        "<section style=\"font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;"
        "max-width:677px;margin:0 auto;color:#333;\">\n"
    )
    parts.append(
        f"<p style=\"background:#f0f4f8;border-left:4px solid #1a5276;padding:16px 20px;"
        f"border-radius:4px;font-size:15px;line-height:1.8;margin:20px 0;color:#2c3e50;\">"
        f"{ARTICLE_INTRO}</p>\n"
        f"<p style=\"font-size:13px;color:#888;line-height:1.6;margin:10px 0 30px;\">"
        f"{DISCLAIMER}</p>\n"
    )

    for img in images:
        num  = img["num"]
        name = img["name"]
        desc = DESCRIPTIONS.get(num, f"{name}是石化炼油装置的重要工艺环节之一。")
        urls = url_map.get(str(num), {})
        raw_url = urls.get("raw", "")
        gen_url = urls.get("gen", "")

        raw_img = f'<img src="{raw_url}" style="width:100%;display:block;border-radius:6px;margin:0 0 8px;" />' if raw_url else "<p style='color:#ccc;text-align:center;'>（原图未上传）</p>"
        gen_img = f'<img src="{gen_url}" style="width:100%;display:block;border-radius:6px;margin:0;" />' if gen_url else "<p style='color:#ccc;text-align:center;'>（3D图未上传）</p>"

        parts.append(f"""
<section style="margin:40px 0 20px;">
  <div style="display:flex;align-items:center;margin-bottom:14px;">
    <span style="display:inline-flex;align-items:center;justify-content:center;
      width:36px;height:36px;border-radius:50%;background:#1a3a5c;
      color:#fff;font-size:14px;font-weight:bold;flex-shrink:0;margin-right:12px;">{num:02d}</span>
    <span style="font-size:18px;font-weight:bold;color:#1a3a5c;line-height:1.4;">{name}</span>
  </div>
  <p style="font-size:14px;line-height:1.9;color:#444;margin:0 0 16px 48px;
     background:#f9fafb;border-radius:6px;padding:12px 16px;">{desc}</p>
  <p style="font-size:12px;color:#999;text-align:center;margin:8px 0 4px;">▲ 原始工艺流程图（PFD）</p>
  {raw_img}
  <p style="font-size:12px;color:#999;text-align:center;margin:16px 0 4px;">▲ 3D工业可视化渲染图</p>
  {gen_img}
</section>
<hr style="border:none;border-top:1px solid #eee;margin:30px 0;" />
""")

    parts.append(
        "<p style=\"text-align:center;font-size:14px;color:#666;margin:30px 0 10px;\">"
        "—— 续篇 #51~97 即将发布 ——</p>\n</section>\n"
    )
    return "".join(parts)


def inject_html(ep, html_content):
    """execCommand insertHTML 注入"""
    for sel in [".ProseMirror", "[contenteditable='true']"]:
        try:
            editor = ep.locator(sel).first
            editor.wait_for(state="visible", timeout=5000)
            editor.click()
            ep.keyboard.press("Control+a")
            time.sleep(0.3)
            break
        except:
            pass

    escaped = html_content.replace("\\", "\\\\").replace("`", "\\`")
    result = ep.evaluate(f"""
        () => {{
            const html = `{escaped}`;
            const el = document.querySelector('.ProseMirror') ||
                        document.querySelector('[contenteditable="true"]');
            if (!el) return 'no editor';
            el.focus();
            document.execCommand('selectAll', false, null);
            const ok = document.execCommand('insertHTML', false, html);
            return ok ? 'ok' : 'failed';
        }}
    """)
    return result


# ════════════════════════════════════════════════════
def main():
    start_num, end_num = 1, 50
    mode = "draft"
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "publish":
            mode = "publish"
        elif args[i] == "--range" and i + 2 < len(args):
            start_num, end_num = int(args[i+1]), int(args[i+2])
            i += 2
        i += 1

    images = get_images(start_num, end_num)
    print(f"=== 微信排版发布 v2 ===", flush=True)
    print(f"  #{start_num}-{end_num}，共{len(images)}条目，{len(images)*2}张图", flush=True)

    # 断点续传：读取已有URL映射
    url_map = {}
    if URL_MAP_FILE.exists():
        url_map = json.loads(URL_MAP_FILE.read_text(encoding="utf-8"))
        done = sum(1 for v in url_map.values() if v.get("raw") and v.get("gen"))
        print(f"  已有映射: {done} 条完整条目", flush=True)

    # 找出需要上传的条目
    todo = [img for img in images
            if not (url_map.get(str(img["num"]), {}).get("raw")
                    and url_map.get(str(img["num"]), {}).get("gen"))]
    print(f"  需上传: {len(todo)} 条目", flush=True)

    cookies = get_cookies()
    print(f"  🍪 cookies: {len(cookies)} 个", flush=True)

    if todo:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=80)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            if cookies:
                context.add_cookies(cookies)

            page = context.new_page()
            page.set_default_timeout(60000)
            page.goto("https://mp.weixin.qq.com/", wait_until="domcontentloaded")
            time.sleep(3)

            if "token=" not in page.url:
                if not wait_login(page):
                    browser.close()
                    return

            # 打开临时编辑器专门用于上传图片
            ep = open_editor(page, context)
            if not ep:
                print("❌ 编辑器打开失败", flush=True)
                browser.close()
                return

            print(f"\n📤 开始上传图片（每张上传后立即捕获URL）...", flush=True)

            for idx, img in enumerate(todo):
                num  = img["num"]
                name = img["name"]
                key  = str(num)
                print(f"\n  [{idx+1}/{len(todo)}] #{num:02d} {name}", flush=True)

                entry = url_map.get(key, {})

                # 上传原图
                if not entry.get("raw"):
                    print(f"    📎 上传原图...", flush=True)
                    url = upload_one_image(ep, img["raw_path"])
                    if url:
                        entry["raw"] = url
                        print(f"    ✅ 原图 URL: {url[:60]}...", flush=True)
                    else:
                        print(f"    ❌ 原图上传失败", flush=True)
                else:
                    print(f"    ⏭ 原图已有URL，跳过", flush=True)

                # 上传3D图
                if not entry.get("gen"):
                    if img["gen_path"]:
                        print(f"    🎨 上传3D图...", flush=True)
                        url = upload_one_image(ep, img["gen_path"])
                        if url:
                            entry["gen"] = url
                            print(f"    ✅ 3D图 URL: {url[:60]}...", flush=True)
                        else:
                            print(f"    ❌ 3D图上传失败", flush=True)
                    else:
                        print(f"    ⚠️ 无3D图文件", flush=True)
                else:
                    print(f"    ⏭ 3D图已有URL，跳过", flush=True)

                url_map[key] = entry

                # 每5条目保存一次进度
                if (idx + 1) % 5 == 0:
                    URL_MAP_FILE.write_text(
                        json.dumps(url_map, ensure_ascii=False, indent=2), encoding="utf-8")
                    print(f"  💾 URL映射已保存 ({idx+1}条)", flush=True)

            # 最终保存URL映射
            URL_MAP_FILE.write_text(
                json.dumps(url_map, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"\n✅ URL映射保存完成: {URL_MAP_FILE}", flush=True)
            browser.close()

    # ── 生成HTML ──────────────────────────────────
    print(f"\n🎨 生成排版HTML...", flush=True)
    html = generate_html(images, url_map)
    html_file = BASE_DIR / f"article_{start_num}_{end_num}_v2.html"
    html_file.write_text(html, encoding="utf-8")
    print(f"  HTML: {len(html)} 字符 → {html_file.name}", flush=True)

    # 检查缺失URL
    missing = [(img["num"], img["name"])
               for img in images
               if not url_map.get(str(img["num"]), {}).get("raw")
               or not url_map.get(str(img["num"]), {}).get("gen")]
    if missing:
        print(f"  ⚠️ 缺失URL的条目: {[n for n,_ in missing]}", flush=True)

    # ── 注入HTML ──────────────────────────────────
    print(f"\n📝 注入HTML到新编辑器...", flush=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=80)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        if cookies:
            context.add_cookies(cookies)

        page = context.new_page()
        page.set_default_timeout(60000)
        page.goto("https://mp.weixin.qq.com/", wait_until="domcontentloaded")
        time.sleep(3)

        if "token=" not in page.url:
            if not wait_login(page):
                browser.close()
                return

        ep = open_editor(page, context)
        if not ep:
            print("❌ 编辑器打开失败", flush=True)
            browser.close()
            return

        set_title(ep, f"97个石化炼油工艺流程图3D可视化（{start_num}-{end_num}）")
        time.sleep(0.5)

        result = inject_html(ep, html)
        print(f"  注入结果: {result}", flush=True)

        time.sleep(3)
        try:
            ep.screenshot(path=str(SHOT_DIR / "final_result.png"))
        except:
            pass

        if mode == "publish":
            try:
                ep.get_by_text("发表", exact=True).first.click(timeout=8000)
                time.sleep(2)
                for c in ["确认发表", "确定"]:
                    try:
                        ep.get_by_text(c, exact=True).first.click(timeout=3000)
                        break
                    except:
                        pass
                print("✅ 文章已发布！", flush=True)
            except Exception as e:
                print(f"⚠️ 发布失败: {e}", flush=True)
        else:
            try:
                ep.get_by_text("保存为草稿", exact=True).first.click(timeout=8000)
                time.sleep(3)
                print("✅ 已保存为草稿！", flush=True)
            except Exception as e:
                print(f"⚠️ 保存失败: {e}", flush=True)

        print("\n浏览器保持15秒...", flush=True)
        time.sleep(15)
        browser.close()

    print("\n🎉 完成！", flush=True)


if __name__ == "__main__":
    main()
