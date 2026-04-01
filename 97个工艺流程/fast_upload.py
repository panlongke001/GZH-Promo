#!/usr/bin/env python3 -u
"""
微信图片快速HTTP上传脚本
直接用 cgi-bin/filetransfer API，scene=8，ticket_id=gh_xxx
获取每张图的 cdn_url，建立精确映射
用法：
  python3 fast_upload.py           # 上传 #01-33
  python3 fast_upload.py --range 1 50
  python3 fast_upload.py --inject  # 上传完后直接注入HTML并保存草稿
"""
import os, re, sys, time, json, random
from pathlib import Path

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
RAW_DIR  = BASE_DIR / "原图"
URL_MAP_FILE = BASE_DIR / "url_map.json"

# ── 从网络请求中提取的正确参数 ──
TICKET_ID = "gh_a96bfe046444"   # 公众号 gh_ ID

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
    51: "连续重整移动床反应器采用径向流设计，原料气由外向内径向通过催化剂床层，床层压降低、气体分布均匀，底部卸剂管将待生催化剂连续引出进行再生。",
    52: "UOP连续重整再生系统（CCR）分烧焦、氯化和还原三区，催化剂在锁斗压力切换下循环流动，再生温度510°C，氯化补氯维持催化剂酸性，保证高辛烷值产品收率。",
    53: "石化行业以原油为源头，经蒸馏、裂化、重整等加工，产出乙烯、丙烯、苯等基础化工原料，再延伸至合成树脂、合成纤维、合成橡胶等三大合成材料的完整产业链。",
    54: "常减压蒸馏装置由电脱盐、初馏塔、常压塔和减压塔组成，原油经脱盐脱水后进入三段蒸馏序列，各侧线馏分按沸程切割，典型处理量为3-20Mt/a规模。",
    55: "常减压工艺流程通过原油换热网络（终温约370°C）、常压炉（365°C）和减压炉（395°C）供热，常压塔设5-7个侧线，减压塔设3-5个润滑油或蜡油馏分侧线。",
    56: "电脱盐装置通过注水、破乳剂和高压电场（20-35kV交流或直流）将原油中的无机盐（氯化物）从100mg/L降至3mg/L以下，防止常压塔塔顶系统HCl腐蚀。",
    57: "CDU（常压蒸馏单元）将原油在大气压下分馏为石脑油、煤油、柴油、常压渣油等馏分，塔顶冷凝系统设三注（注氨、注缓蚀剂、注水）防护低温露点腐蚀。",
    58: "VDU（减压蒸馏单元）在2-8kPa绝压下操作，通过蒸汽喷射或液环泵抽真空，将常压渣油在360-395°C裂解温度以下切割出润滑油馏分或催化裂化原料（VGO）。",
    59: "轻烃回收装置采用吸收-压缩-冷凝流程，将炼厂干气和液化气中的C₃、C₄组分回收，典型流程包括压缩机、吸收塔、解吸塔和脱乙烷塔，回收率可达95%以上。",
    60: "RDS（渣油加氢脱硫）装置在高压（15-18MPa）固定床反应器中将常压渣油或减压渣油的硫含量从3-5wt%降至0.5wt%以下，同时脱金属、脱氮、降低残炭，为催化裂化提供优质进料。",
    61: "变压吸附（PSA）制氢装置利用分子筛、活性炭等吸附剂对氢气的高选择性，在高压吸附、低压解吸循环中从重整氢、焦炉气等含氢气体中提纯氢气至99.9%以上纯度。",
    62: "加氢裂化分馏系统（一段）将加氢裂化反应流出物在高分、低分、热高分罐中实现气液分离，液相进入常压分馏塔按沸点切割为石脑油、航煤和柴油馏分。",
    63: "加氢裂化分馏系统（二段）对一段未转化油进行减压蒸馏，提取润滑油基础油馏分或继续循环裂化，尾油经汽提塔脱除轻组分后作为乙烯裂解原料或燃料油出装置。",
    64: "加氢裂化反应系统采用高压（8-20MPa）固定床反应器，第一段为精制段（Co-Mo或Ni-Mo催化剂）脱除氮、硫毒物，第二段为裂化段（Ni-W分子筛催化剂）将重质馏分裂化为中间馏分油。",
    65: "柴油加氢精制反应系统在中压（3-8MPa）、330-380°C条件下将柴油馏分中的硫（至≤10ppm）、氮、芳烃加氢饱和，提高十六烷值，满足国VI排放标准要求。",
    66: "柴油加氢精制分馏系统将加氢反应流出物经高低压分离器脱除H₂、H₂S后进入汽提塔，汽提塔塔顶排除轻组分，塔釜精制柴油经冷却出装置，闪点、硫含量均达国VI标准。",
    67: "柴油加氢精制装置集反应、换热、分离、分馏于一体，原料柴油经换热至280-320°C进入固定床反应器，循环氢压缩机维持反应氢分压，产品经空冷器冷却后出装置。",
    68: "航煤加氢精制反应系统采用Co-Mo或Ni-Mo催化剂，在3-5MPa、260-300°C温和条件下将直馏煤油中的硫醇、噻吩脱除至硫含量<3mg/kg，同时控制烟点和芳烃含量。",
    69: "航煤加氢分馏系统将加氢精制产物经高压分离器、低压分离器两级脱气后，在汽提塔内用蒸汽汽提脱除溶解轻烃，产品经白土精制或无白土工艺出装置，铜片腐蚀≤1级。",
    70: "制氢装置造汽部分将天然气或炼厂干气与水蒸气在转化炉辐射段（850-880°C）进行蒸汽重整反应生成H₂和CO，转化炉对流段回收高温烟气热量预热原料和产生中压蒸汽。",
    71: "蒸汽重整制氢装置完整流程包括原料脱硫（ZnO吸附）、预转化、高温转化、CO变换（高变+低变两段）、PSA提纯五步，氢气纯度≥99.9%，副产CO₂和燃料气。",
    72: "预加氢装置将重整原料（石脑油）中的烯烃、硫、氮、砷等杂质加氢脱除，防止下游重整催化剂中毒，反应条件温和（2-4MPa、260-300°C），产品硫含量<0.5mg/kg。",
    73: "催化裂化工艺原则流程由提升管反应器、沉降器汽提段、再生器、分馏塔和吸收稳定单元组成，原料油经提升管裂化后的产品经分馏塔切割，富气送吸收稳定系统回收液化气。",
    74: "催化裂化分馏塔将提升管出口油气（460-520°C）在塔内按沸程分馏，塔顶为富气和粗汽油，侧线依次为轻循环油（LCO）和重循环油（HCO），塔底油浆循环脱催化剂细粉。",
    75: "催化裂化反应再生系统是装置核心：提升管反应器实现油剂接触裂化，沉降器完成油气分离，再生器在680-720°C烧焦再生催化剂，三者构成闭合催化剂循环回路。",
    76: "催化裂化装置工艺总流程展示从原料预热到产品出装置的完整物流走向，包括原料油换热、提升管反应、催化剂再生、分馏、吸收稳定及产品精制各单元的相互衔接。",
    77: "催化轻汽油醚化工艺将催化裂化轻汽油中的活性烯烃（C₅=）与甲醇在离子交换树脂催化剂上醚化生成TAME（叔戊基甲基醚），降低汽油蒸气压和烯烃含量，提高辛烷值。",
    78: "催化裂化装置工艺流程图展示双提升管或单提升管反应再生系统的详细管道走向，包括原料油喷嘴、终止剂注入、油气大管线、再生烟气排放及各产品侧线的完整连接。",
    79: "催化裂化吸收稳定系统用吸收剂（粗汽油）吸收富气中C₃、C₄，解吸塔脱除C₂轻组分，稳定塔将汽油终馏点和蒸气压控制合格，液化气经脱硫醇后分离为丙烷、丙烯、混合C₄。",
    80: "连续重整反应部分包括四台串联移动床反应器和中间加热炉，催化剂自上而下重力流动，在500-520°C、0.35MPa条件下将石脑油脱氢环化为芳烃，RON提升30-40个单位。",
    81: "连续重整热工部分包括原料换热网络、进料加热炉（进料炉和反应炉）及各反应器间中间加热炉，维持各反应器入口温度均匀，同时最大化换热网络能量回收效率。",
    82: "连续重整后分馏部分将重整生成物（重整油）中的轻烃分离：脱戊烷塔塔顶回收C₅轻烃循环，塔釜重整生成油送芳烃抽提或作高辛烷值调合汽油，稳定氢进入循环氢系统。",
    83: "连续重整预加氢反应部分对石脑油原料进行加氢精制，CoMo催化剂在2.5-3.5MPa、260-300°C条件下将烯烃饱和、硫脱至0.5ppm以下，防止重整铂催化剂硫中毒。",
    84: "连续重整预加氢分馏部分将预加氢产物经稳定塔脱除C₄以下轻烃，塔釜预加氢石脑油按沸点切割为轻石脑油（C₅-80°C）和重石脑油（80-180°C），重石脑油送重整反应系统。",
    85: "连续重整再接触部分将分离器气相（循环氢）与液相重整生成物在低温（-20°C）、高压条件下再接触，进一步回收氢气中夹带的C₅+芳烃，提高液体产品收率并纯化循环氢。",
    86: "连续重整再生部分（CCR Regenerator）采用四区设计：烧焦区（500°C）、氯化区（补氯保酸性）、干燥区（除水）、还原区（H₂还原铂使其高度分散），催化剂碳含量从5wt%降至0.05wt%。",
    87: "连续重整预加氢系统完整流程从原料石脑油进装置开始，经换热、加热炉升温、固定床反应器加氢精制、高压分离器气液分离、低压分离器脱轻烃，产品送稳定塔分馏。",
    88: "甲苯歧化与烷基转移（Tatoray/TAC）单元将甲苯和C₉+重芳烃在分子筛催化剂上转化为苯和二甲苯，歧化塔分离出苯产品，二甲苯进入芳烃分离系统，C₁₀+重芳烃循环利用。",
    89: "乙烯裂解装置生产工艺完整流程展示从烃类原料进裂解炉到最终产品分离的全流程：裂解炉→急冷换热器→压缩机→干燥→深冷→脱甲烷→C₂分离→C₃分离→产品储运。",
    90: "歧化反应部分将甲苯在固定床反应器（400-480°C、2-4MPa）中在改性ZSM-5分子筛催化剂上进行歧化反应生成苯和二甲苯，转化率30-50%，对二甲苯选择性>85%。",
    91: "溶剂再生装置将从各加氢、重整单元来的富胺溶液（含H₂S）在再生塔（120°C）用蒸汽汽提解吸H₂S，贫胺液冷却后循环用于吸收，酸性气送硫磺回收装置克劳斯炉处理。",
    92: "重油催化裂化（RFCC）装置专为处理高残炭（>4wt%）、高金属（Ni+V>20ppm）渣油原料设计，采用两段再生或外取热器控制再生温度，催化剂金属钝化剂抑制氢气和焦炭产率。",
    93: "重整反应部分工艺流程包括原料与氢气混合后经换热升温，依次通过四台反应器，各反应器入口温度由中间加热炉精确控制，反应流出物换热冷却后进入高压分离器。",
    94: "重整再接触系统将高压分离器气相氢气（纯度75-90%）与低温液相重整油在再接触罐中充分接触，回收氢气中C₅+组分，提高液体产品收率，净氢经压缩送加氢装置使用。",
    95: "重整产物分离部分将重整生成物在脱戊烷塔中分离轻重组分：塔顶C₅液化石油气经脱硫后并入汽油调合，塔釜重整汽油（RON95+）直接作汽油调合组分或送芳烃联合装置。",
    96: "芳烃联合装置常规流程整合了重整、芳烃抽提、歧化/烷基转移、异构化、吸附分离（Parex）等单元，实现苯、对二甲苯、邻二甲苯等产品的最大化生产，是现代大型芳烃基地的核心配置。",
    97: "芳烃抽提流程利用环丁砜等极性溶剂对芳烃的高溶解选择性，在抽提蒸馏塔或液-液抽提塔中将C₆-C₈芳烃与非芳烃分离，溶剂经汽提塔再生循环，产品苯纯度≥99.99%。",
}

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


def get_cookies():
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        return {c.name: c.value for c in jar}
    except Exception as e:
        print(f"  ⚠️ cookie获取失败: {e}", flush=True)
        return {}


def get_token(cookies):
    # 从 wechat_token.txt 读取，或从cookies中找
    tf = BASE_DIR / "wechat_token.txt"
    if tf.exists():
        t = tf.read_text().strip()
        if t:
            return t
    return ""


def get_ticket(cookies):
    return cookies.get("data_ticket", cookies.get("slave_sid", ""))


def compress_image(img_path, max_size_kb=4000, quality=85):
    """将图片压缩为JPEG（内存中），返回 (bytes, filename, mime)"""
    from PIL import Image
    import io
    path = Path(img_path)
    img = Image.open(img_path)
    if img.mode in ('RGBA', 'P'):
        img = img.convert('RGB')
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True)
    data = buf.getvalue()
    # 如果还是太大，降低质量再试
    while len(data) > max_size_kb * 1024 and quality > 50:
        quality -= 10
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality, optimize=True)
        data = buf.getvalue()
    filename = path.stem + ".jpg"
    return data, filename, "image/jpeg"


def upload_image_http(img_path, cookies, token, ticket):
    """用 HTTP API 直接上传图片，返回 cdn_url
    大文件（>4MB）自动压缩为JPEG再上传
    """
    import requests

    path = Path(img_path)
    file_size = path.stat().st_size
    MAX_BYTES = 4 * 1024 * 1024  # 4MB 限制

    if file_size > MAX_BYTES:
        # 压缩为JPEG
        file_data, upload_name, mime = compress_image(img_path)
        orig_kb = file_size // 1024
        comp_kb = len(file_data) // 1024
        print(f"      压缩: {orig_kb}KB → {comp_kb}KB (JPEG)", flush=True)
    else:
        ext = path.suffix.lower().lstrip('.')
        mime = {"png": "image/png", "jpg": "image/jpeg",
                "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "image/jpeg")
        with open(img_path, "rb") as f:
            file_data = f.read()
        upload_name = path.name

    ts  = int(time.time())
    seq = int(time.time() * 1000)

    url = (
        f"https://mp.weixin.qq.com/cgi-bin/filetransfer"
        f"?action=upload_material&f=json&scene=8"
        f"&writetype=doublewrite&groupid=1"
        f"&ticket_id={TICKET_ID}"
        f"&ticket={ticket}"
        f"&svr_time={ts}"
        f"&token={token}"
        f"&lang=zh_CN"
        f"&seq={seq}"
        f"&t={random.random():.16f}"
    )

    headers = {
        "Referer": f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN",
        "Origin": "https://mp.weixin.qq.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
    }

    files = {
        "id":               (None, f"p{seq}"),
        "name":             (None, upload_name),
        "type":             (None, mime),
        "lastModifiedDate": (None, "Wed Mar 18 2026 14:31:43 GMT+0800"),
        "size":             (None, str(len(file_data))),
        "file":             (upload_name, file_data, mime),
    }

    try:
        r = requests.post(url, files=files, cookies=cookies,
                          headers=headers, timeout=60)
        r.raise_for_status()
        data = r.json()
        if data.get("base_resp", {}).get("ret") == 0:
            return data.get("cdn_url", "")
        else:
            err = data.get("base_resp", {})
            print(f"    API错误: ret={err.get('ret')} {err.get('err_msg')}", flush=True)
            return None
    except Exception as e:
        print(f"    请求异常: {e}", flush=True)
        return None


def get_images(start=1, end=33):
    images = []
    for f in sorted(RAW_DIR.iterdir()):
        m = re.match(r'^(\d+)_(.+?)\.(jpg|jpeg|png|webp)$', f.name)
        if not m:
            continue
        num = int(m.group(1))
        if not (start <= num <= end):
            continue
        name = m.group(2)
        gen_path = None
        for ext in ['png', 'jpg', 'jpeg', 'webp']:
            t = GEN_DIR / f"{num:02d}_{name}_3D.{ext}"
            if t.exists():
                gen_path = str(t)
                break
        images.append({"num": num, "name": name,
                        "raw_path": str(f), "gen_path": gen_path})
    return sorted(images, key=lambda x: x["num"])


def generate_html(images, url_map, start_num, end_num):
    """完全对齐 article.html 排版风格，通过 innerHTML 注入微信编辑器"""
    total = end_num - start_num + 1
    is_last = end_num >= 97

    parts = []

    # ── 文章头部 ──
    parts.append(
        f'<section style="text-align:center;margin-bottom:30px;">'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);'
        f'padding:2px 20px;border-radius:20px;margin-bottom:16px;">'
        f'<span style="color:#fff;font-size:12px;letter-spacing:2px;">流程行业技术可视化</span>'
        f'</section>'
        f'<h1 style="font-size:22px;color:#1a1a2e;line-height:1.5;font-weight:bold;margin-bottom:10px;">'
        f'97个石化炼油工艺流程图<br/>3D工业灰写实可视化（{start_num}-{end_num}）</h1>'
        f'<p style="font-size:13px;color:#9ca3af;margin-bottom:6px;">从传统PFD图纸到沉浸式3D工业摄影级渲染</p>'
        f'<p style="font-size:12px;color:#d1d5db;">2026年 · 碳氢化工 × AI3DTU</p>'
        f'</section>'
    )

    # ── 引言 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#f8fafc 0%,#eef2ff 100%);'
        f'border-radius:10px;padding:18px 20px;margin-bottom:30px;border:1px solid #e0e7ff;">'
        f'<p style="font-size:14px;color:#374151;line-height:1.9;text-align:justify;">'
        f'{ARTICLE_INTRO}</p>'
        f'</section>'
    )

    # ── 声明 ──
    parts.append(
        f'<section style="background:#fffbeb;border-radius:8px;padding:12px 16px;'
        f'margin-bottom:20px;border:1px solid #fde68a;">'
        f'<p style="font-size:12px;color:#92400e;line-height:1.8;text-align:justify;margin:0;">'
        f'<strong>声明：</strong>本文3D可视化图片由 '
        f'<a href="https://ai3dtu.com/" style="color:#4f46e5;text-decoration:none;">AI3DTU</a>'
        f' AI辅助生成，可能存在标注、布局等方面的偏差，因此将原始工艺流程图一并附上，'
        f'请读者仔细鉴别，仅供参考，不作为工程设计依据。'
        f'原始流程图均来源于网络，如有侵权请联系删除。转载请注明出处。</p>'
        f'</section>'
    )

    # ── AI3DTU 引流卡 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#1a1a2e 0%,#1e3a5f 100%);'
        f'border-radius:10px;padding:18px 20px;margin-bottom:24px;border:1px solid #2d4a7a;">'
        f'<p style="color:#93c5fd;font-size:14px;font-weight:bold;margin-bottom:10px;text-align:center;">🔬 本文3D可视化由 AI3DTU 生成</p>'
        f'<section style="display:flex;gap:8px;margin-bottom:14px;">'
        f'<section style="flex:1;background:rgba(255,255,255,0.07);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#60a5fa;font-size:16px;margin-bottom:4px;">🏭</p>'
        f'<p style="color:#e2e8f0;font-size:11px;font-weight:bold;">工艺流程图</p>'
        f'<p style="color:#94a3b8;font-size:10px;">全流程3D渲染</p>'
        f'</section>'
        f'<section style="flex:1;background:rgba(255,255,255,0.07);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#fb923c;font-size:16px;margin-bottom:4px;">🏗️</p>'
        f'<p style="color:#e2e8f0;font-size:11px;font-weight:bold;">工业沙盒</p>'
        f'<p style="color:#94a3b8;font-size:10px;">游戏级园区全景</p>'
        f'</section>'
        f'<section style="flex:1;background:rgba(255,255,255,0.07);border-radius:8px;padding:10px;text-align:center;">'
        f'<p style="color:#c084fc;font-size:16px;margin-bottom:4px;">🔩</p>'
        f'<p style="color:#e2e8f0;font-size:11px;font-weight:bold;">设备内构图</p>'
        f'<p style="color:#94a3b8;font-size:10px;">剖视图/爆炸图</p>'
        f'</section>'
        f'</section>'
        f'<p style="color:#94a3b8;font-size:12px;text-align:center;margin-bottom:10px;">'
        f'支持石化·化工·矿业·能源·机械等行业 | 上传需求 → AI生成 → 4K输出</p>'
        f'<section style="text-align:center;">'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#3b82f6,#6366f1);'
        f'border-radius:20px;padding:6px 24px;">'
        f'<span style="color:#fff;font-size:13px;font-weight:bold;">🌐 ai3dtu.com</span>'
        f'</section>'
        f'</section>'
        f'</section>'
    )

    # ── 目录 ──
    toc_items = "".join(
        f'<p style="font-size:13px;color:#4b5563;line-height:2;break-inside:avoid;">'
        f'{img["num"]:02d}. {img["name"]}</p>'
        for img in images
    )
    parts.append(
        f'<section style="background:#f9fafb;border-radius:8px;padding:16px 20px;margin-bottom:30px;">'
        f'<p style="font-size:15px;font-weight:bold;color:#1a1a2e;margin-bottom:10px;">📋 目录</p>'
        f'<section style="columns:2;column-gap:16px;">{toc_items}</section>'
        f'</section>'
    )

    # ── 分隔线 ──
    parts.append(
        '<section style="text-align:center;margin:25px 0;">'
        '<span style="display:inline-block;width:40px;height:3px;'
        'background:linear-gradient(90deg,#667eea,#764ba2);border-radius:2px;"></span>'
        '</section>'
    )

    # ── 正文条目 ──
    for img in images:
        num  = img["num"]
        name = img["name"]
        desc = DESCRIPTIONS.get(num, f"{name}是石化炼油装置的重要工艺环节之一。")
        urls = url_map.get(str(num), {})
        raw_url = urls.get("raw", "")
        gen_url = urls.get("gen", "")

        raw_img = (
            f'<img src="{raw_url}" style="max-width:100%;border-radius:6px;border:1px solid #e5e7eb;" />'
            if raw_url else '<p style="color:#ccc;text-align:center;">（原图未上传）</p>'
        )
        gen_img = (
            f'<img src="{gen_url}" style="max-width:100%;border-radius:6px;box-shadow:0 2px 12px rgba(0,0,0,0.08);" />'
            if gen_url else '<p style="color:#ccc;text-align:center;">（3D图未上传）</p>'
        )

        parts.append(f"""<section style="margin-bottom:40px;">
  <section style="display:flex;align-items:center;margin-bottom:12px;">
    <section style="background:linear-gradient(135deg,#1a1a2e 0%,#16213e 100%);color:#fff;font-size:14px;font-weight:bold;padding:4px 14px;border-radius:20px;margin-right:10px;white-space:nowrap;">{num:02d}</section>
    <section style="flex:1;">
      <h2 style="margin:0;padding:0;font-size:18px;color:#1a1a2e;line-height:1.4;font-weight:bold;">{name}</h2>
    </section>
  </section>
  <section style="background:#f8f9fa;border-radius:8px;padding:14px 16px;margin-bottom:14px;border-left:3px solid #3b82f6;">
    <p style="margin:0;font-size:14px;color:#374151;line-height:1.8;text-align:justify;">{desc}</p>
  </section>
  <section style="text-align:center;margin-bottom:6px;">
    {raw_img}
    <p style="font-size:11px;color:#9ca3af;margin:4px 0 14px 0;">▲ 原始P&amp;ID/PFD</p>
  </section>
  <section style="text-align:center;margin-bottom:8px;">
    {gen_img}
    <p style="font-size:11px;color:#9ca3af;margin-top:4px;">▲ AI 3D工业灰写实</p>
  </section>
  <section style="border-bottom:1px dashed #e5e7eb;margin-top:20px;"></section>
</section>""")

    # ── 结尾 ──
    if is_last:
        ending_text = f"以上97个石化炼油工艺流程图均由<br/><strong style='color:#818cf8;'>AI 3D可视化引擎</strong> 自动渲染生成"
    else:
        next_start = end_num + 1
        ending_text = (f"本篇收录第{start_num}-{end_num}个工艺流程图<br/>"
                       f"<strong style='color:#818cf8;'>第{next_start}期</strong> 即将发布，敬请期待")

    parts.append(
        f'<section style="background:linear-gradient(135deg,#1a1a2e 0%,#16213e 100%);'
        f'border-radius:10px;padding:24px 20px;text-align:center;margin-top:30px;">'
        f'<p style="color:#94a3b8;font-size:14px;line-height:1.8;margin-bottom:12px;">{ending_text}</p>'
        f'<p style="color:#64748b;font-size:12px;line-height:1.6;">风格：工业灰写实 | 分辨率：4K</p>'
        f'<section style="margin-top:16px;padding-top:16px;border-top:1px solid #334155;">'
        f'<p style="color:#475569;font-size:12px;">🏭 AI3DTU · 流程行业技术可视化</p>'
        f'</section>'
        f'</section>'
    )

    # ── 版权 ──
    # ── 尾部引流大卡 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#1e3a5f 0%,#1a1a2e 100%);'
        f'border-radius:12px;padding:26px 20px;text-align:center;margin-top:20px;border:1px solid #2d4a7a;">'
        f'<p style="color:#60a5fa;font-size:12px;letter-spacing:2px;margin-bottom:10px;">AI3DTU · 工业技术可视化平台</p>'
        f'<p style="color:#fff;font-size:16px;font-weight:bold;margin-bottom:10px;">想为自己的工厂/项目定制可视化？</p>'
        f'<p style="color:#94a3b8;font-size:13px;line-height:1.8;margin-bottom:18px;">'
        f'AI3DTU 支持石化 · 炼油 · 矿业 · 能源 · 机械 · 汽车等行业<br/>'
        f'三大模式：工艺流程图 / 工业沙盒 / 设备内构图<br/>'
        f'上传需求 → AI自动生成 → 4K高清输出</p>'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#3b82f6,#6366f1);'
        f'border-radius:24px;padding:10px 32px;margin-bottom:14px;">'
        f'<span style="color:#fff;font-size:15px;font-weight:bold;">🌐 ai3dtu.com</span>'
        f'</section>'
        f'<p style="color:#334155;font-size:11px;margin-top:8px;">© AI3DTU · 让工业技术可视化触手可及</p>'
        f'</section>'
    )

    parts.append(
        '<section style="text-align:center;margin-top:16px;padding:8px;">'
        '<p style="font-size:11px;color:#d1d5db;">© AI3DTU · 流程行业技术可视化</p>'
        '</section>'
    )

    return "\n".join(parts)


def inject_and_save(html_content, token, start_num, end_num):
    """通过 CDP 连接现有 Chrome(port 9222)，注入HTML并保存草稿"""
    import time as t2
    from playwright.sync_api import sync_playwright

    title = f"97个石化炼油工艺流程图3D可视化（{start_num}-{end_num}）"

    with sync_playwright() as p:
        # 连接已有 Chrome 实例（由 Chrome DevTools MCP 启动，port 9222）
        browser = p.chromium.connect_over_cdp("http://localhost:9222")
        print(f"  已连接 Chrome，contexts: {len(browser.contexts)}", flush=True)

        # 找微信编辑器页面
        ep = None
        for ctx in browser.contexts:
            for pg in ctx.pages:
                if 'mp.weixin.qq.com' in pg.url and 'appmsg_edit' in pg.url:
                    ep = pg
                    break
            if ep:
                break

        if not ep:
            # 找任意微信 MP 页面，新开编辑器
            mp_page = None
            for ctx in browser.contexts:
                for pg in ctx.pages:
                    if 'mp.weixin.qq.com' in pg.url:
                        mp_page = pg
                        break
                if mp_page:
                    break

            if not mp_page:
                # 没有任何页面，新建并导航到微信MP
                print("  无任何页面，新建标签导航到微信MP...", flush=True)
                ctx = browser.contexts[0] if browser.contexts else browser.new_context()
                mp_page = ctx.new_page()
                mp_page.goto("https://mp.weixin.qq.com/", timeout=30000, wait_until="domcontentloaded")
                t2.sleep(5)
                print(f"  微信首页: {mp_page.url[:80]}", flush=True)

            editor_url = (f"https://mp.weixin.qq.com/cgi-bin/appmsg"
                          f"?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN")
            try:
                with mp_page.context.expect_page(timeout=8000) as np_info:
                    mp_page.evaluate(f"window.open('{editor_url}', '_blank')")
                ep = np_info.value
                ep.wait_for_load_state("domcontentloaded", timeout=30000)
            except:
                mp_page.goto(editor_url, timeout=60000, wait_until="domcontentloaded")
                ep = mp_page
            t2.sleep(5)

        # 找一个已登录的微信MP页面来获取有效token
        import re as re2
        mp_page = None
        cur_token = None
        for ctx in browser.contexts:
            for pg in ctx.pages:
                if 'mp.weixin.qq.com' in pg.url:
                    m = re2.search(r'token=(\d+)', pg.url)
                    if m:
                        mp_page = pg
                        cur_token = m.group(1)
                        break
            if mp_page:
                break

        if not mp_page:
            # 找任意微信页面
            for ctx in browser.contexts:
                for pg in ctx.pages:
                    if 'mp.weixin.qq.com' in pg.url:
                        mp_page = pg
                        break
                if mp_page:
                    break

        if not mp_page:
            # 没有任何微信页面，新建一个
            print("  未找到微信页面，新建标签并导航到微信MP...", flush=True)
            ctx = browser.contexts[0] if browser.contexts else browser.new_context()
            mp_page = ctx.new_page()
            mp_page.goto("https://mp.weixin.qq.com/", timeout=30000, wait_until="domcontentloaded")
            t2.sleep(5)
            m = re2.search(r'token=(\d+)', mp_page.url)
            if m:
                cur_token = m.group(1)
            else:
                # 尝试从页面JS获取token
                try:
                    cur_token = mp_page.evaluate("() => window.wx && window.wx.token || ''")
                except:
                    cur_token = token
            print(f"  微信首页加载完成, URL: {mp_page.url[:80]}", flush=True)

        # 如果没有 token，从首页提取
        if not cur_token:
            mp_page.bring_to_front()
            t2.sleep(2)
            m = re2.search(r'token=(\d+)', mp_page.url)
            cur_token = m.group(1) if m else token
        print(f"  使用 token: {cur_token}", flush=True)

        # 打开新编辑器标签
        editor_url = (f"https://mp.weixin.qq.com/cgi-bin/appmsg"
                      f"?t=media/appmsg_edit&action=edit&type=10&token={cur_token}&lang=zh_CN")
        try:
            with mp_page.context.expect_page(timeout=8000) as np_info:
                mp_page.evaluate(f"window.open('{editor_url}', '_blank')")
            ep = np_info.value
            ep.wait_for_load_state("domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"  新标签失败，在当前页导航: {e}", flush=True)
            mp_page.goto(editor_url, timeout=60000, wait_until="domcontentloaded")
            ep = mp_page
        t2.sleep(5)
        print(f"  编辑器页面: {ep.url[:80]}", flush=True)

        # 等待 ProseMirror 编辑器出现
        try:
            ep.wait_for_selector('.ProseMirror', timeout=15000)
        except:
            print("  ⚠️ 等待编辑器超时", flush=True)
        t2.sleep(1)

        # 设置标题（JS方式）
        ep.evaluate(f"""() => {{
            const t = document.querySelector("#title") ||
                      document.querySelector("[placeholder='请在这里输入标题']");
            if (t) {{ t.focus(); t.value = {repr(title)}; t.dispatchEvent(new Event('input', {{bubbles:true}})); }}
        }}""")
        print(f"  ✅ 标题: {title}", flush=True)
        t2.sleep(0.5)

        # innerHTML 注入
        result = ep.evaluate("""(html) => {
            const editor = document.querySelector('.ProseMirror');
            if (!editor) return 'no editor';
            editor.focus();
            document.execCommand('selectAll', false, null);
            document.execCommand('delete', false, null);
            editor.innerHTML = html;
            editor.dispatchEvent(new InputEvent('input', {bubbles: true, cancelable: true}));
            return 'ok:' + editor.innerHTML.length;
        }""", html_content)
        print(f"  注入结果: {result}", flush=True)
        t2.sleep(3)

        # 保存草稿（JS click）
        saved = ep.evaluate("""() => {
            const btns = Array.from(document.querySelectorAll('button,.btn,span'));
            const btn = btns.find(el => el.textContent.trim() === '保存为草稿');
            if (btn) { btn.click(); return 'clicked'; }
            return 'not found';
        }""")
        print(f"  保存: {saved}", flush=True)
        t2.sleep(4)

        # 截图确认
        ep.screenshot(path=str(BASE_DIR / "screenshots" / f"article_{start_num}_{end_num}.png"))
        print(f"  📸 截图已保存", flush=True)

        # 注意：CDP连接时不调用 browser.close()，避免关掉整个Chrome实例
    return True


def main():
    start_num, end_num = 1, 33
    do_inject = False
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--range" and i + 2 < len(args):
            start_num, end_num = int(args[i+1]), int(args[i+2])
            i += 2
        elif args[i] == "--inject":
            do_inject = True
        i += 1

    print(f"=== 微信图片快速HTTP上传 ===", flush=True)
    print(f"  范围: #{start_num}-{end_num}", flush=True)

    cookies = get_cookies()
    token   = get_token(cookies)
    ticket  = get_ticket(cookies)

    if not token:
        token = input("请输入token (从公众号编辑器URL): ").strip()
        (BASE_DIR / "wechat_token.txt").write_text(token)
    if not ticket:
        ticket = cookies.get("data_ticket", "")

    print(f"  token: {token}", flush=True)
    print(f"  ticket: {ticket[:20]}...", flush=True)
    print(f"  ticket_id: {TICKET_ID}", flush=True)

    # 读取已有URL映射（断点续传）
    url_map = {}
    if URL_MAP_FILE.exists():
        url_map = json.loads(URL_MAP_FILE.read_text(encoding="utf-8"))
        done = sum(1 for v in url_map.values() if v.get("raw") and v.get("gen"))
        print(f"  已有完整映射: {done} 条", flush=True)

    images = get_images(start_num, end_num)
    todo = [img for img in images
            if not (url_map.get(str(img["num"]), {}).get("raw")
                    and url_map.get(str(img["num"]), {}).get("gen"))]
    print(f"  需上传: {len(todo)} 条目 ({len(todo)*2} 张图)\n", flush=True)

    ok_count = 0
    for idx, img in enumerate(todo):
        num  = img["num"]
        name = img["name"]
        key  = str(num)
        entry = url_map.get(key, {})
        print(f"  [{idx+1}/{len(todo)}] #{num:02d} {name}", flush=True)

        # 上传原图
        if not entry.get("raw"):
            url = upload_image_http(img["raw_path"], cookies, token, ticket)
            if url:
                entry["raw"] = url
                print(f"    ✅ 原图: {url[:70]}", flush=True)
            else:
                print(f"    ❌ 原图上传失败", flush=True)
        else:
            print(f"    ⏭ 原图已有URL", flush=True)

        # 上传3D图
        if not entry.get("gen"):
            if img["gen_path"]:
                url = upload_image_http(img["gen_path"], cookies, token, ticket)
                if url:
                    entry["gen"] = url
                    print(f"    ✅ 3D图: {url[:70]}", flush=True)
                else:
                    print(f"    ❌ 3D图上传失败", flush=True)
            else:
                print(f"    ⚠️ 无3D图文件", flush=True)
        else:
            print(f"    ⏭ 3D图已有URL", flush=True)

        if entry.get("raw") and entry.get("gen"):
            ok_count += 1
        url_map[key] = entry

        # 每5条保存一次
        if (idx + 1) % 5 == 0:
            URL_MAP_FILE.write_text(json.dumps(url_map, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  💾 进度已保存 ({idx+1}条)", flush=True)

        time.sleep(0.3)  # 避免请求太快

    URL_MAP_FILE.write_text(json.dumps(url_map, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ 上传完成: {ok_count}/{len(todo)} 条完整", flush=True)
    print(f"  URL映射: {URL_MAP_FILE}", flush=True)

    # 检查缺失
    missing = [img["num"] for img in images
               if not url_map.get(str(img["num"]), {}).get("raw")
               or not url_map.get(str(img["num"]), {}).get("gen")]
    if missing:
        print(f"  ⚠️ 缺失: {missing}", flush=True)

    # 生成HTML
    print(f"\n🎨 生成HTML...", flush=True)
    html = generate_html(images, url_map, start_num, end_num)
    html_file = BASE_DIR / f"article_{start_num}_{end_num}_final.html"
    html_file.write_text(html, encoding="utf-8")
    print(f"  ✅ HTML: {len(html)} 字符 → {html_file.name}", flush=True)

    if do_inject:
        print(f"\n📝 注入HTML并保存草稿...", flush=True)
        inject_and_save(html, token, start_num, end_num)

    print("\n🎉 完成！", flush=True)


if __name__ == "__main__":
    main()
