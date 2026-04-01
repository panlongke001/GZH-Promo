#!/usr/bin/env python3 -u
"""
70个水处理工艺流程图 微信图片快速HTTP上传脚本
用法：
  python3 fast_upload.py --range 1 35 --inject
  python3 fast_upload.py --range 36 70 --inject
"""
import os, re, sys, time, json, random
from pathlib import Path

BASE_DIR = Path(__file__).parent
GEN_DIR  = BASE_DIR / "生图"
RAW_DIR  = BASE_DIR / "原图"
URL_MAP_FILE = BASE_DIR / "url_map.json"

TICKET_ID = "gh_a96bfe046444"   # 公众号 gh_ ID
TOTAL_COUNT = 70
ARTICLE_TITLE_PREFIX = "70个水处理工艺流程图"
ARTICLE_SERIES = "水处理技术可视化"

ARTICLE_INTRO = (
    "水处理工艺流程图（PFD/P&ID）是给排水与环保工程的核心语言，涵盖生物处理、物理化学处理、"
    "污泥处置等数十种技术路线。本文将70个最重要的水处理工艺流程图转化为工业灰写实风格的3D渲染图——"
    "保留完整的设备布局与管道走向，同时用金属银灰质感、彩色管道编码和内部介质可视化，"
    "让每一张工艺图都如同工业摄影大片，兼具专业性与视觉冲击力。"
)

DESCRIPTIONS = {
    1:  "AO工艺（厌氧-好氧法）是应用最广泛的生物脱氮除磷工艺之一。污水先进入厌氧池（停留时间1-2h），聚磷菌在厌氧条件下释放磷并吸收有机碳源；随后进入好氧池（停留时间3-6h）进行硝化反应，聚磷菌大量超量摄磷，出水经二沉池固液分离后达标排放。",
    2:  "DE型氧化沟采用两条并联沟渠交替运行的设计，通过进出水切换和曝气开关交替实现好氧-缺氧环境的时序转换，使硝化和反硝化在同一构筑物内交替进行，无需外加碳源即可实现良好的脱氮效果，适用于中小型污水处理厂。",
    3:  "T型氧化沟（又称三沟式氧化沟）由三条沟渠串联组成，两侧沟交替作为曝气和沉淀，中间沟始终曝气。通过控制进出水切换时序，实现同步硝化反硝化，省去了二沉池，集曝气反应与沉淀于一体，处理效果稳定。",
    4:  "UASB（升流式厌氧污泥床）反应器内部设有三相分离器，高浓度有机废水从底部均匀进入，自下而上流经颗粒污泥床，有机物在厌氧条件下分解产生甲烷和CO₂，气体上升带动污泥循环，产生的沼气由三相分离器收集，处理效率高且能回收能源。",
    5:  "比组测定（BOD测定）是评估废水可生化性的基础实验。通过测量废水在特定温度（20°C）下5天内的生化需氧量（BOD₅），与化学需氧量（COD）对比计算BOD/COD比值，判断废水是否适合生物处理。比值>0.4可生化性好，<0.25需预处理。",
    6:  "部分溶气气浮工艺将部分处理出水加压溶气（溶气压力3-5atm）后与原水混合，减压释放微气泡（直径40-70μm），气泡附着絮体后上浮形成浮渣，刮渣机连续排除。相比全溶气气浮，溶气水量减少50-75%，能耗降低，适用于含油废水处理。",
    7:  "臭氧消毒工艺利用臭氧（O₃）强氧化性破坏细菌细胞膜和病毒核酸，消毒效果优于氯消毒，且无持久性有机卤化物副产品。臭氧发生器将干燥空气或纯氧通过放电产生O₃，接触池设计保证充足的CT值（浓度×接触时间），尾气经催化分解后排放。",
    8:  "化学除磷工艺通过投加铁盐（FeCl₃、FeSO₄）或铝盐（Al₂(SO₄)₃、PAC）使磷酸根沉淀析出，形成FePO₄或AlPO₄不溶性磷酸盐。可在初沉池前（前置除磷）、曝气池（同步除磷）或二沉池后（后置除磷）投药，除磷效率可达90%以上。",
    9:  "传统活性污泥法脱氮工艺在好氧曝气池中完成有机物降解和氨氮硝化，硝化液回流至缺氧区进行反硝化脱氮。工艺流程：进水→缺氧池（反硝化）→好氧池（硝化+去碳）→二沉池→出水，内回流比200-400%，外回流比50-100%，总氮去除率70-85%。",
    10: "单级萃取工艺通过选择性溶剂（萃取剂）将废水中有价值或有害组分从水相转移至有机相，再经反萃取回收溶质或分离。单级萃取适用于目标物浓度较高、分配系数大的场合，设备为混合澄清槽，萃取剂经再生后循环利用。",
    11: "二相生物流化床将反应区分为好氧相和厌氧相两个独立区域，载体颗粒（石英砂、活性炭等）在流化状态下附着生长生物膜，传质效率高于固定床。两相串联运行可实现同步硝化反硝化，对难降解有机物和氨氮有良好去除效果。",
    12: "UASB反应区与三相分离器是该反应器的核心设计。三相分离器位于反应器上部，由气室、沉淀区和回流缝构成：产生的沼气被气室捕获，污泥随水流上升至沉淀区后沉降回流，保证反应器内高污泥浓度（10-40g/L），使水力停留时间与污泥停留时间解耦。",
    13: "高温加压热处理（湿式氧化WO）在150-320°C、5-20MPa条件下，以空气或氧气为氧化剂将废水中有机物氧化分解，适用于高浓度、难生化降解的工业废水（COD>20g/L）。产物为CO₂、H₂O和小分子有机酸，可大幅提高废水可生化性，常作为高浓废水预处理。",
    14: "高温加压热处理第一阶段（预热升温）：废水经高压泵加压后进入热交换器，与处理后出水换热升温至反应温度入口值。该阶段关键控制参数为升温速率和系统压力，需防止挥发性组分汽化导致的两相流不稳定，通常采用背压阀控制液相稳定。",
    15: "高温加压热处理第二阶段（反应与冷却）：在反应器中完成主要氧化反应后，高温出水经热交换器与进水换热回收热量，再经冷却器降温至常压出水温度。整个热回收效率可达80%以上，大幅降低运行能耗，最终出水进入后续生物处理或深度处理单元。",
    16: "过滤原理图展示了深床过滤、砂滤或多介质过滤的基本工作机制：原水自上而下（或上流）通过滤料层（石英砂、无烟煤、锰砂等），悬浮固体通过拦截、沉淀、接触凝聚等机制被滤料捕获。过滤至穿透点后启动反冲洗（气、水联合）恢复过滤能力。",
    17: "回转干燥器（转筒干燥器）用于污泥热干化处理，含水率80%的脱水污泥进入旋转圆筒后，在热烟气（400-700°C）直接接触下蒸发水分，污泥在筒内螺旋抄板的翻动下充分与热气接触，出口污泥含水率降至10-20%，可用于焚烧或土地利用。",
    18: "混合堆肥工艺将脱水污泥（含水率65-80%）与调理剂（木屑、秸秆等）按比例混合，控制C/N比（25-35:1）、含水率（55-65%）和孔隙率，在好氧条件下经高温（55-65°C）发酵5-7天实现无害化，继而腐熟30天以上生产园林绿化用有机肥料。",
    19: "混流泵（斜流泵）是介于离心泵和轴流泵之间的泵型，叶轮为混流式（斜流叶片），流量大、扬程适中（5-30m），适用于大型污水厂进水提升和中水回用泵站。泵轴垂直或水平安装，比转速ns在500-1000之间，具有良好的汽蚀性能。",
    20: "机械搅拌设备（絮凝反应池）通过桨式、框式或螺旋桨式搅拌机提供适度湍流（G值10-75s⁻¹），促进混凝剂水解胶体与废水中胶体颗粒碰撞絮凝，形成密实矾花。反应池通常分3-4格，G值逐格递减以避免打碎已形成的大矾花，总停留时间15-30min。",
    21: "加压溶气气浮（DAF）将回流水在3-4atm下与空气充分溶解，经减压阀释放后产生大量均匀微气泡（20-100μm），气泡与絮体碰撞附着后形成密度小于水的气固聚合体上浮，刮渣机连续收集浮渣。广泛用于油水分离、藻类去除和活性污泥浓缩。",
    22: "渐减曝气法将曝气量沿污水流向逐渐减少（前端大、末端小），与污水中有机物浓度分布相匹配，避免前端过度曝气和末端曝气不足。与均匀曝气相比，渐减曝气可节省能耗20-30%，维持沿程均匀DO分布，提高有机物去除率和污泥活性。",
    23: "阶段曝气法（分点进水活性污泥法）将进水分4-5点沿曝气池纵向分批注入，降低前段需氧量峰值，使需氧量沿程分布均匀，克服传统推流式曝气前段需氧量大、后段小的缺点。容积负荷提高30-50%，对水质水量波动适应性强。",
    24: "接触氧化池基本构造：池内填充弹性立体填料或蜂窝斜管填料（表面积100-300m²/m³），底部安装穿孔曝气管，气泡上升使废水在填料间循环流动，生物膜在填料表面生长并定期脱落更新。停留时间2-6h，BOD容积负荷1-5kg/(m³·d)，耐冲击负荷能力强。",
    25: "晶核的生成是结晶过程的第一步，需要溶液达到过饱和状态（超过溶解度）。均相成核需较高过饱和度（>1.5-2倍），异相成核（在固体表面）需较低过饱和度。晶核生成速率与过饱和度的2-5次方成正比，工业上常通过投加晶种（二次成核）降低过饱和度要求。",
    26: "晶体的长大在晶核形成后，溶质分子从溶液向晶面传质并嵌入晶格，驱动力为过饱和度。晶体生长速率受扩散传质和表面反应双重控制，搅拌强度影响传质速率，温度影响表面反应速率。工业结晶器通过控制蒸发速率、冷却速率和搅拌强度来控制晶粒粒径分布。",
    27: "矩形气浮池（平流式气浮）将溶气释放区与分离区水平排列，溶气水在释放端释放微气泡，气固聚合体水平移动至浮渣收集端，刮渣机连续排除浮渣，清液从池底集水管排出。矩形气浮面积负荷率为5-10m³/(m²·h)，适用于大中型处理规模。",
    28: "快速渗透（高速过滤）利用土壤或砂层的渗透性，将预处理废水以较高水力负荷（0.3-0.6m/d）投配到土地上，通过土壤过滤、吸附和微生物降解去除污染物，渗透水经集水管收集。间歇运行（淹水-干燥交替），适用于有大量土地可利用的污水土地处理系统。",
    29: "立式多端焚烧炉（竖式多膛焚烧炉）由多个水平炉膛叠置构成，脱水污泥从顶部进料，在中心轴带动的搅拌臂翻动下从上到下逐层下移，炉温600-950°C，有机物完全燃烧，灰渣从底部排出。各膛温度逐渐升高，蒸发水分、干燥、热解和燃烧分区进行。",
    30: "连续式中立浓缩（重力浓缩）采用连续进料、连续排泥方式，污泥在浓缩池中靠重力沉降，污泥固体浓度从0.5-1%浓缩至3-6%，表面水力负荷0.5-1.5m³/(m²·h)。中心传动刮泥机将污泥推至中央排泥管，同时搅拌加速水分排出，减少后续脱水处理量。",
    31: "两级生物脱氮工艺将硝化和反硝化分置于两个独立系统，第一级好氧系统完成碳源去除和氨氮硝化，出水进入第二级缺氧系统，以外加甲醇为碳源驱动反硝化将硝酸盐还原为N₂。总氮去除率>90%，适用于出水总氮要求严格（<5mg/L）的场合。",
    32: "流化床焚烧炉（FBC）在砂床上方鼓入热空气（流化风速2-4m/s），将砂粒流态化后注入脱水污泥，污泥在850-950°C高温砂床中迅速干燥燃烧，有机物去除率>99%。流化床热容量大、燃烧温度均匀、不需辅助燃料（含水率<75%），尾气经余热锅炉和布袋除尘处理。",
    33: "逆流回转焚烧炉（回转窑）污泥从窑头进入，与从窑尾进入的热空气和助燃气在旋转圆筒内逆向接触，停留时间0.5-1h，燃烧温度800-1000°C。窑体以1-3°倾斜并低速旋转（0.5-3rpm），污泥在向前运动中逐步干燥、热解、燃烧，灰渣从窑尾排出，热解气进二燃室完全焚化。",
    34: "逆流加料蒸发流程中二次蒸汽流向与料液流向相反，稀料液从末效（低压低温）进入，逐步浓缩至首效（高压高温）出料。虽然传热温差不及顺流有利，但末效料液浓度高（黏度大），在温度最高的首效排出，有利于降低黏度、改善传热，适用于热敏性要求不高的蒸发系统。",
    35: "平流加料蒸发流程各效间料液和二次蒸汽平行流动（均向高效方向流动），蒸汽从第一效流向末效，料液从第一效进料同时分配各效。各效料液浓度相近，温度逐效降低，传热系数较均匀，操作灵活，适用于处理易结垢或结晶析出的料液。",
    36: "曝气生物滤池（BAF）在颗粒填料（陶粒、火山石等，粒径2-5mm）滤层底部曝气，滤料表面生长高活性生物膜（10-20g/m²），同时具有过滤去除SS的物理功能。下向流或上向流运行，水力停留时间0.5-2h，BOD、NH₄⁺-N和SS去除率均可达90%，反冲洗周期24-72h。",
    37: "气流动力流化床（气力输送式流化床）通过高速气体（4-10m/s）将固体颗粒（污泥、催化剂等）提升并循环，气固在提升管中高速接触反应，分离器将固体与气体分离后固体循环返回提升管底部，气体出口经除尘处理。循环流化床燃烧脱硫效率高，适合劣质燃料焚烧。",
    38: "全溶气气浮（回流加压气浮）将全部处理出水回流并加压溶气，溶气量大，产生气泡均匀细密，固液分离效果最佳，适用于含细微悬浮物和藻类的水体处理。溶气罐压力3-4atm，气浮分离池表面负荷3-6m³/(m²·h)，浮渣含水率94-96%，常用于饮用水处理和污水深度处理。",
    39: "三相生物流化床（TFBR）将气、液、固三相同时在流化状态下运行，载体颗粒在液体和气体的共同作用下处于流化状态，生物膜在颗粒上附着生长，传质效率高。气液两相协同流化提高氧传递效率，同时液体湍流有助于老化生物膜脱落更新，适用于高负荷有机废水处理。",
    40: "射流式空气扩散装置（射流曝气器）利用高速液体射流产生负压将空气卷吸入混合室，气液充分混合后射出形成大量微气泡。无需鼓风机，利用水泵动力实现曝气，安装灵活，适合窄深池曝气，氧转移效率10-20%，常用于小型污水处理设施和应急增氧。",
    41: "生物滤池（普通生物滤池）采用碎石、炉渣等粗颗粒滤料（50-100mm），废水从顶部布水器均匀喷洒，自上而下穿过滤料层，生物膜附着于滤料表面，有机物通过扩散被生物膜吸附降解。自然通风或强制通风供氧，BOD容积负荷0.1-0.3kg/(m³·d)，出水经二沉池澄清。",
    42: "生物吸附法（接触稳定法）将曝气池分为两个阶段：吸附池（短时接触，20-30min）中活性污泥大量吸附废水中有机物，然后进入稳定池（2-4h）中对吸附的有机物进行深度氧化稳定，稳定后污泥回流至吸附池。此法对水量冲击有强缓冲能力，设备容积可减小30-40%。",
    43: "生物转盘（RBC）由一系列垂直安装的圆盘组成，40%圆盘浸没于废水中，以低速（1-3rpm）缓慢旋转，生物膜在圆盘上生长，交替暴露于废水和空气中完成吸附有机物和充氧，脱落的生物膜在二沉池沉淀去除。占地省、无需曝气设备、运行费用低，适合小型系统。",
    44: "生物转盘二级处理系统在一级生物转盘后串联二级生物转盘，进一步降低BOD和氨氮。一级以碳源去除为主，二级以硝化为主（生物膜上硝化菌富集），两级串联后BOD去除率>95%，NH₄⁺-N去除率>80%，出水水质达二级处理标准，适合升级改造现有一级处理设施。",
    45: "湿式燃烧工艺（湿式氧化WAO）在160-320°C、5-20MPa条件下，废水中有机物被溶解氧氧化分解，不产生SO₂、NOₓ等大气污染物，适用于处理高浓度有毒有机废水（如农药废水、印染废水）。氧化率可达95%以上，COD>50g/L时能自维持反应所需热量，运行经济性好。",
    46: "水力循环搅拌（水力混合絮凝池）通过废水自身的水力能量（进水流速、跌水位差）实现混合和搅拌，代替机械搅拌设备，无需额外能耗和转动部件。多用于竖流式絮凝反应池，废水从底部进入，螺旋上升，絮体在水力剪切梯度作用下逐步长大，适合中小型水厂。",
    47: "水下空气扩散装置（鼓风曝气系统）由鼓风机、空气主管、干管和扩散器（微孔、穿孔管、旋流式等）组成，压缩空气从水下扩散器释放形成气泡，气泡上升过程中氧气向水中传递。微孔扩散器气泡直径1-3mm，氧转移效率（OTE）可达20-35%，是最常用的曝气方式。",
    48: "顺流加料蒸发流程中料液与二次蒸汽流向相同，均从第一效流向末效，料液在浓缩过程中温度逐步降低。优点是各效之间无需泵输送（依靠压差自流），蒸发温度从高到低有助于热敏性物料保护；缺点是末效料液最浓但温度最低，黏度大导致传热系数小，经济性受限。",
    49: "脱氮除磷（A²O工艺）在AO基础上增加厌氧段（第一区），形成厌氧-缺氧-好氧三段串联。厌氧段聚磷菌释磷吸碳，缺氧段回流液反硝化脱氮，好氧段硝化并超量摄磷。通过合理控制回流比和泥龄，同步实现总氮去除率75-85%和总磷去除率75-90%。",
    50: "完全混合法（全混式活性污泥法）进水立即与池内大量活性污泥均匀混合，稀释冲击负荷，池内各点底物浓度相同，与推流式相比可承受更大水质波动。F/M比低（0.05-0.15kg BOD/（kgMLSS·d）），MLSS高（3000-6000mg/L），但出水水质略低于推流式，适合工业废水处理。",
    51: "污泥堆肥利用好氧微生物将污泥有机物分解转化，经高温（55-70°C）灭活病原菌，产品腐熟堆肥富含有机质和营养元素，可作园林绿化和土壤改良剂。主要工艺形式有条垛式、槽式和仓式，堆肥时间15-30天（高温期）+30-60天（腐熟期），含水率控制在55-65%。",
    52: "污泥高温干馏裂解（热解）将脱水污泥在无氧或缺氧条件下加热至300-700°C，有机质发生热化学分解，生成可燃气（H₂、CO、CH₄）、热解油和固体炭，实现污泥减量化（减重50-60%）和资源化。热解产物能量密度高，固体炭可用作活性炭原料或土壤改良剂。",
    53: "污泥水分存在形式：自由水（孔隙水）占70%左右，可通过重力浓缩去除；间隙水（毛细水）占20%左右，需机械脱水；表面吸附水占8%左右，需热干化去除；内部结合水（细胞内水）占2%左右，需生物处理或高温破壁。理解水分形态是优化污泥处理工艺的基础。",
    54: "污泥最终处置利用方式：土地利用（农用、绿化，营养物循环利用，受重金属限制）、填埋（占地大，产生渗滤液，逐步限制）、焚烧（彻底减量，需严格尾气处理）、建材利用（制砖、水泥原料，利用灰分）。各地区根据污泥品质、土地资源和法规选择适合的处置方式。",
    55: "污水处理厂完整工艺流程：进水→格栅（去除大颗粒杂质）→沉砂池（去除砂粒）→初沉池（去除悬浮SS）→生物反应池（去除有机物和营养物）→二沉池（固液分离）→深度处理（过滤、消毒）→排放。产生的污泥经浓缩→消化→脱水后外运处置，整个流程能耗约0.3-0.5kWh/m³。",
    56: "板框压滤机（厢式压滤机）通过液压或螺旋将多块滤板压紧，污泥被泵入滤板间的滤室，在压力（0.4-1.0MPa）作用下水分透过滤布排出，循环压滤后泥饼含水率可低至55-60%。适合间歇操作和小批量高脱水要求的场合，泥饼含固率高于带式压滤机。",
    57: "延时曝气法（低负荷活性污泥法）在极低有机负荷（F/M<0.05）和长泥龄（20-30d）条件下运行，活性污泥中有机物经充分内源代谢，污泥产率极低（<0.2 kg VSS/kg BOD），几乎不需要剩余污泥处理，适用于小型居民区和度假区污水处理，出水水质好。",
    58: "厌氧接触法在传统厌氧消化池后设置沉淀池，将沉淀的厌氧污泥回流至消化池，实现污泥停留时间（SRT）与水力停留时间（HRT）的解耦，可处理SS较高的有机废水（COD 1000-10000mg/L）。运行稳定性优于普通厌氧池，有机负荷可达1-5kg COD/(m³·d)。",
    59: "厌氧塘（厌氧稳定塘）水深2-5m，污染负荷高（BOD表面负荷300-600kg/(hm²·d)），整个塘体处于厌氧状态，主要靠厌氧微生物分解有机物产生CH₄和CO₂，BOD去除率50-70%，但产生H₂S等臭气，需设置在居民区下风向，适用于高浓度有机废水预处理。",
    60: "氧化沟（卡鲁塞尔型）是一种改良的活性污泥法，曝气池呈环形跑道状，污水在机械曝气器（转刷、转碟等）驱动下循环流动（流速0.3-0.5m/s），形成好氧-缺氧交替区，实现同步硝化反硝化。泥龄长（10-30d），运行稳定，二沉池合并设于氧化沟内（一体化设计）。",
    61: "氧化渠布置通常采用双沟、三沟或多沟并联形式，根据处理规模选择布置方式。双沟（DE型）交替运行实现脱氮；三沟（T型）集反应沉淀一体；多沟并联可分期建设扩大规模。曝气器选型影响充氧效率和混合效果，需根据水深和流速合理配置。",
    62: "液氯消毒工艺将氯瓶中液氯经加氯机气化后溶解入水（或配制次氯酸钠溶液投加），在接触池中保持一定余氯量（0.3-0.5mg/L，接触时间≥30min），可有效灭活细菌和病毒。因存在三卤甲烷等消毒副产物风险，大型水厂正逐步由液氯消毒转向紫外线或臭氧消毒。",
    63: "圆形气浮池（辐流式气浮）进水从中央进入，溶气释放后气泡携絮体向周边辐射流动并上浮，刮渣机旋转将浮渣推至中央排渣槽，清液从池周边集水渠排出。圆形平面布置节省占地，过流均匀，适用于中大型水厂，处理水量可达数万m³/d。",
    64: "沼气发电热量回收系统将污泥厌氧消化产生的沼气（CH₄含量60-70%）经脱硫、脱湿净化后，通过沼气发电机组（内燃机或微燃机）发电，同时回收发电余热（300-400°C烟气和冷却水热量）用于消化池保温加热，综合能源利用效率可达75-80%，实现污水处理厂能量自给。",
    65: "沼气搅拌消化池利用沼气压缩后通过池内喷嘴注入消化污泥，气泡上升产生强烈搅拌效果，使污泥与微生物充分混合接触，防止污泥分层和浮渣结壳。搅拌气量约5-10m³/(m³池·h），相比机械搅拌无需水下转动部件，维护简便，适合大型高含固率消化池。",
    66: "转鼓真空过滤机工艺流程：脱水污泥经调质（投加石灰和FeCl₃或高分子絮凝剂）后进入过滤槽，旋转鼓体表面覆滤布，在真空（40-60kPa）作用下滤液被抽出，鼓面形成泥饼，经刮刀或剥离辊卸料，泥饼含水率75-82%。适用于处理量大、连续运行的污泥脱水场合。",
    67: "转鼓真空过滤机由旋转鼓体、真空系统（真空泵）、滤液收集罐、刮刀卸料机构和搅拌装置组成。鼓体分为若干扇区，分别对应过滤、洗涤、吹干和卸料四个功能区。转速1-3rpm可调，过滤面积10-60m²，处理能力10-40kg DS/(m²·h)，适合市政污泥和工业废水污泥脱水。",
    68: "带式干燥器（带式干化机）将脱水污泥铺展在透气传送带上，热空气（80-200°C）从带下方向上穿透污泥层，高效去除水分，出口污泥含水率可降至10-30%。多段可调温度、风速和带速，热效率高（蒸发1kg水耗热900-1000kcal），尾气经冷凝水洗处理后达标排放。",
    69: "电渗析（ED）装置由阴离子交换膜和阳离子交换膜交替排列组成多个隔室，在直流电场驱动下，阴阳离子分别向相反电极迁移通过选择性离子交换膜，实现脱盐浓缩。用于苦咸水淡化、工业废水中有价金属回收、海水一步淡化，操作压力低（0.5-2atm），维护简单。",
    70: "隔膜泵（气动隔膜泵）利用压缩空气推动弹性隔膜往复运动，通过进出口单向球阀控制流向，实现正排量输送。无机械密封件，可输送含颗粒、高黏度、腐蚀性和易燃易爆介质，自吸性能好，可干运行。广泛用于污水处理中污泥、絮凝剂、石灰乳等难输送介质的计量和输送。",
}


def get_cookies():
    try:
        import browser_cookie3
        jar = browser_cookie3.chrome(domain_name=".weixin.qq.com")
        return {c.name: c.value for c in jar}
    except Exception as e:
        print(f"  ⚠️ cookie获取失败: {e}", flush=True)
        return {}


def get_token(cookies):
    tf = BASE_DIR / "wechat_token.txt"
    if tf.exists():
        t = tf.read_text().strip()
        if t:
            return t
    return ""


def get_ticket(cookies):
    return cookies.get("data_ticket", cookies.get("slave_sid", ""))


def compress_image(img_path, max_size_kb=4000, quality=85):
    from PIL import Image
    import io
    img = Image.open(img_path)
    if img.mode in ('RGBA', 'P', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
        img = img.convert('RGBA')
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=quality, optimize=True)
    data = buf.getvalue()
    while len(data) > max_size_kb * 1024 and quality > 50:
        quality -= 10
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality, optimize=True)
        data = buf.getvalue()
    return data, Path(img_path).stem + ".jpg", "image/jpeg"


def upload_image_http(img_path, cookies, token, ticket):
    import requests
    path = Path(img_path)
    file_size = path.stat().st_size
    MAX_BYTES = 4 * 1024 * 1024

    # GIF或大文件都转JPEG
    ext = path.suffix.lower()
    if file_size > MAX_BYTES or ext == '.gif':
        file_data, upload_name, mime = compress_image(img_path)
        print(f"      转换: {file_size//1024}KB → {len(file_data)//1024}KB (JPEG)", flush=True)
    else:
        mime_map = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}
        mime = mime_map.get(ext.lstrip('.'), "image/jpeg")
        with open(img_path, "rb") as f:
            file_data = f.read()
        upload_name = path.name

    ts = int(time.time())
    seq = int(time.time() * 1000)
    url = (
        f"https://mp.weixin.qq.com/cgi-bin/filetransfer"
        f"?action=upload_material&f=json&scene=8"
        f"&writetype=doublewrite&groupid=1"
        f"&ticket_id={TICKET_ID}"
        f"&ticket={ticket}&svr_time={ts}&token={token}&lang=zh_CN&seq={seq}&t={random.random():.16f}"
    )
    headers = {
        "Referer": f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&token={token}&lang=zh_CN",
        "Origin": "https://mp.weixin.qq.com",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    }
    files = {
        "id": (None, f"p{seq}"), "name": (None, upload_name),
        "type": (None, mime), "lastModifiedDate": (None, "Wed Mar 19 2026 10:00:00 GMT+0800"),
        "size": (None, str(len(file_data))), "file": (upload_name, file_data, mime),
    }
    try:
        r = requests.post(url, files=files, cookies=cookies, headers=headers, timeout=60)
        r.raise_for_status()
        data = r.json()
        if data.get("base_resp", {}).get("ret") == 0:
            return data.get("cdn_url", "")
        print(f"    API错误: {data.get('base_resp', {})}", flush=True)
        return None
    except Exception as e:
        print(f"    请求异常: {e}", flush=True)
        return None


def get_images(start=1, end=24):
    images = []
    for f in sorted(RAW_DIR.iterdir()):
        m = re.match(r'^(\d+)_(.+?)\.(jpg|jpeg|png|webp|gif)$', f.name)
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
        images.append({"num": num, "name": name, "raw_path": str(f), "gen_path": gen_path})
    return sorted(images, key=lambda x: x["num"])


def generate_html(images, url_map, start_num, end_num):
    is_last = end_num >= TOTAL_COUNT
    parts = []

    parts.append(
        f'<section style="text-align:center;margin-bottom:30px;">'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);'
        f'padding:2px 20px;border-radius:20px;margin-bottom:16px;">'
        f'<span style="color:#fff;font-size:12px;letter-spacing:2px;">{ARTICLE_SERIES}</span>'
        f'</section>'
        f'<h1 style="font-size:22px;color:#1a1a2e;line-height:1.5;font-weight:bold;margin-bottom:10px;">'
        f'{ARTICLE_TITLE_PREFIX}<br/>3D工业灰写实可视化（{start_num}-{end_num}）</h1>'
        f'<p style="font-size:13px;color:#9ca3af;margin-bottom:6px;">从传统工艺图纸到沉浸式3D工业摄影级渲染</p>'
        f'<p style="font-size:12px;color:#d1d5db;">2026年 · 水处理工程 × AI3DTU</p>'
        f'</section>'
    )

    parts.append(
        f'<section style="background:linear-gradient(135deg,#f8fafc 0%,#eef2ff 100%);'
        f'border-radius:10px;padding:18px 20px;margin-bottom:30px;border:1px solid #e0e7ff;">'
        f'<p style="font-size:14px;color:#374151;line-height:1.9;text-align:justify;">'
        f'{ARTICLE_INTRO}</p>'
        f'</section>'
    )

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
        f'支持石化·水处理·矿业·能源·机械等行业 | 上传需求 → AI生成 → 4K输出</p>'
        f'<section style="text-align:center;">'
        f'<section style="display:inline-block;background:linear-gradient(135deg,#3b82f6,#6366f1);'
        f'border-radius:20px;padding:6px 24px;">'
        f'<span style="color:#fff;font-size:13px;font-weight:bold;">🌐 ai3dtu.com</span>'
        f'</section>'
        f'</section>'
        f'</section>'
    )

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

    parts.append(
        '<section style="text-align:center;margin:25px 0;">'
        '<span style="display:inline-block;width:40px;height:3px;'
        'background:linear-gradient(90deg,#667eea,#764ba2);border-radius:2px;"></span>'
        '</section>'
    )

    for img in images:
        num  = img["num"]
        name = img["name"]
        desc = DESCRIPTIONS.get(num, f"{name}是水处理工程的重要工艺单元之一。")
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
    <p style="font-size:11px;color:#9ca3af;margin:4px 0 14px 0;">▲ 原始工艺流程图</p>
  </section>
  <section style="text-align:center;margin-bottom:8px;">
    {gen_img}
    <p style="font-size:11px;color:#9ca3af;margin-top:4px;">▲ AI 3D工业灰写实</p>
  </section>
  <section style="border-bottom:1px dashed #e5e7eb;margin-top:20px;"></section>
</section>""")

    if is_last:
        ending_text = f"以上{TOTAL_COUNT}个水处理工艺流程图均由<br/><strong style='color:#818cf8;'>AI 3D可视化引擎</strong> 自动渲染生成"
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
        f'<p style="color:#475569;font-size:12px;">🏭 AI3DTU · {ARTICLE_SERIES}</p>'
        f'</section>'
        f'</section>'
    )

    # ── 尾部引流大卡 ──
    parts.append(
        f'<section style="background:linear-gradient(135deg,#1e3a5f 0%,#1a1a2e 100%);'
        f'border-radius:12px;padding:26px 20px;text-align:center;margin-top:20px;border:1px solid #2d4a7a;">'
        f'<p style="color:#60a5fa;font-size:12px;letter-spacing:2px;margin-bottom:10px;">AI3DTU · 工业技术可视化平台</p>'
        f'<p style="color:#fff;font-size:16px;font-weight:bold;margin-bottom:10px;">想为自己的工厂/项目定制可视化？</p>'
        f'<p style="color:#94a3b8;font-size:13px;line-height:1.8;margin-bottom:18px;">'
        f'AI3DTU 支持石化 · 水处理 · 矿业 · 能源 · 机械 · 汽车等行业<br/>'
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
    import time as t2
    import re as re2
    from playwright.sync_api import sync_playwright

    title = f"{ARTICLE_TITLE_PREFIX}3D可视化（{start_num}-{end_num}）"

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://localhost:9223")
        print(f"  已连接 Chrome，contexts: {len(browser.contexts)}", flush=True)

        mp_page = None; cur_token = None
        for ctx in browser.contexts:
            for pg in ctx.pages:
                if 'mp.weixin.qq.com' in pg.url:
                    m = re2.search(r'token=(\d+)', pg.url)
                    if m:
                        mp_page = pg; cur_token = m.group(1); break
            if mp_page: break

        if not mp_page:
            print("  无任何页面，新建标签导航到微信MP...", flush=True)
            ctx = browser.contexts[0] if browser.contexts else browser.new_context()
            mp_page = ctx.new_page()
            mp_page.goto("https://mp.weixin.qq.com/", timeout=30000, wait_until="domcontentloaded")
            t2.sleep(5)
            m = re2.search(r'token=(\d+)', mp_page.url)
            cur_token = m.group(1) if m else token
            print(f"  微信首页: {mp_page.url[:80]}", flush=True)

        if not cur_token:
            cur_token = token
        print(f"  使用 token: {cur_token}", flush=True)

        editor_url = (f"https://mp.weixin.qq.com/cgi-bin/appmsg"
                      f"?t=media/appmsg_edit&action=edit&type=10&token={cur_token}&lang=zh_CN")
        try:
            with mp_page.context.expect_page(timeout=8000) as np_info:
                mp_page.evaluate(f"window.open('{editor_url}', '_blank')")
            ep = np_info.value
            ep.wait_for_load_state("domcontentloaded", timeout=30000)
        except Exception as e:
            print(f"  新标签失败，当前页导航: {e}", flush=True)
            mp_page.goto(editor_url, timeout=60000, wait_until="domcontentloaded")
            ep = mp_page
        t2.sleep(5)
        print(f"  编辑器页面: {ep.url[:80]}", flush=True)

        try:
            ep.wait_for_selector('.ProseMirror', timeout=15000)
        except:
            print("  ⚠️ 等待编辑器超时", flush=True)
        t2.sleep(1)

        ep.evaluate(f"""() => {{
            const t = document.querySelector("#title") ||
                      document.querySelector("[placeholder='请在这里输入标题']");
            if (t) {{ t.focus(); t.value = {repr(title)}; t.dispatchEvent(new Event('input', {{bubbles:true}})); }}
        }}""")
        print(f"  ✅ 标题: {title}", flush=True)
        t2.sleep(0.5)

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

        saved = ep.evaluate("""() => {
            const btns = Array.from(document.querySelectorAll('button,.btn,span'));
            const btn = btns.find(el => el.textContent.trim() === '保存为草稿');
            if (btn) { btn.click(); return 'clicked'; }
            return 'not found';
        }""")
        print(f"  保存: {saved}", flush=True)
        t2.sleep(4)

        (BASE_DIR / "screenshots").mkdir(exist_ok=True)
        ep.screenshot(path=str(BASE_DIR / "screenshots" / f"article_{start_num}_{end_num}.png"))
        print(f"  📸 截图已保存", flush=True)
    return True


def main():
    start_num, end_num = 1, 24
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

    print(f"=== 70个水处理工艺流程图 微信上传 ===", flush=True)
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

        if not entry.get("raw"):
            url = upload_image_http(img["raw_path"], cookies, token, ticket)
            if url:
                entry["raw"] = url
                print(f"    ✅ 原图: {url[:70]}", flush=True)
            else:
                print(f"    ❌ 原图上传失败", flush=True)
        else:
            print(f"    ⏭ 原图已有URL", flush=True)

        if not entry.get("gen"):
            if img["gen_path"]:
                url = upload_image_http(img["gen_path"], cookies, token, ticket)
                if url:
                    entry["gen"] = url
                    print(f"    ✅ 3D图: {url[:70]}", flush=True)
                else:
                    print(f"    ❌ 3D图上传失败", flush=True)
            else:
                print(f"    ⚠️ 无3D图文件（待生成）", flush=True)
        else:
            print(f"    ⏭ 3D图已有URL", flush=True)

        if entry.get("raw"):
            ok_count += 1
        url_map[key] = entry

        if (idx + 1) % 5 == 0:
            URL_MAP_FILE.write_text(json.dumps(url_map, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  💾 进度已保存", flush=True)

        time.sleep(0.3)

    URL_MAP_FILE.write_text(json.dumps(url_map, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ 上传完成: {ok_count}/{len(todo)} 条有原图", flush=True)

    missing_gen = [img["num"] for img in images if not url_map.get(str(img["num"]), {}).get("gen")]
    if missing_gen:
        print(f"  ⚠️ 缺3D图: {missing_gen}", flush=True)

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
