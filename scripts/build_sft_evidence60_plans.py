#!/usr/bin/env python3
"""Assemble §14.126 teacher plans from the measured 60-source selection.

The plan is data, not model output: it names the scene, the intended tool
sequence, the evidence-readout target and the supervised labels.  Ground-truth
masks are not copied into any model-facing field; the target region is the
expert's own candidate bbox, checked again at trajectory generation time.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEL = ROOT / "sft_data/sft_evidence60_20261212/selected.json"
OUT = ROOT / "sft_data/sft_evidence60_20261212/plans.json"

# One short, visible-content description per source.  These are review text,
# not claims of authenticity.
OBS = {
"autosplice__42407__1__q95": "尘土飞扬的道路场景中有一辆军用车辆和士兵，画面上方出现喷气式战斗机与尾焰。",
"autosplice__55316__0__q95": "山村土路、木石结构房屋和远山，一名撑红伞的人沿路行走。",
"autosplice__68007__2__q95": "白色桌面上有一碗浅色汤羹、勺子和筷子，构图简洁。",
"autosplice__54465__0__q95": "街边石台上有一只手拿着花束，背景是道路、建筑和行人。",
"autosplice__39890__2__q95": "画面主体是加州国民警卫队的圆形徽章，周围有深色背景。",
"autosplice__56417__0__q95": "浅色建筑外墙上悬挂着一面英国国旗，旗帜占据画面较大区域。",
"autosplice__71733__1__q95": "夜间雪地里停着一辆深色卡车/铲雪车，车灯照亮前方。",
"autosplice__71601__1__q95": "浅色墙面前有一名穿红衣的人正在奔跑，右侧还有另一人。",
"autosplice__54254__2__q95": "昏暗走廊的一侧墙上排列着多块电视屏幕，屏幕中显示不同画面。",
"autosplice__44401__0__q95": "一面旧墙上刷着“COMMENCEMENT HOM...”等字样，周围有涂鸦和污渍。",
"autosplice__39969__1__q95": "街道上有一辆红白相间的客车，旁边有摩托车和行人。",
"autosplice__43815__1__q95": "一名戴帽子的歌手闭眼唱歌，手持麦克风，背景是暗色舞台。",
"autosplice__72167__2__q95": "一名长发女性的面部近景，头发和肩部占据画面大部分。",
"autosplice__65766__0__q95": "一名卷发女性闭眼、手放在胸前，浅色背景。",
"autosplice__47225__0__q95": "一名短发女性穿蓝色上衣的半身像，背景为浅色。",
"autosplice__58930__1__q95": "戴眼镜的年轻男性站在草地和树木前，穿灰色衬衫。",
"autosplice__56370__2__q95": "一名穿白色外套的女性站在室内，手持夹板/医疗用具。",
"autosplice__60598__0__q95": "木桌上摆着汉堡、炸鸡、薯条和蘸酱，旁边有餐具。",
"autosplice__66299__1__q95": "棒球运动员穿 Giants 球衣、戴球帽，面带笑容。",
"autosplice__71695__0__q95": "蓝色夹克肩部有美国国旗臂章，画面聚焦在臂章和衣料。",
"autosplice__59634__1__q95": "一只手拿着胡萝卜伸到平底锅上方，背景是深色厨房。",
"autosplice__42035__1__q95": "一名女性仰头饮用橙色瓶装饮料，背景虚化。",
"autosplice__49278__0__q95": "一名女性拿着麦克风唱歌，人物位于室内。",
"autosplice__51688__0__q95": "一名女性的背影，穿灰色亮片裙，背景是木墙和装饰物。",
"autosplice__59838__1__q95": "深色背景中有一个戴帽子、围巾和手套的雪人。",
"autosplice__55310__1__q95": "旧木制报刊箱/邮箱固定在墙边，箱门里露出报纸。",
"autosplice__54029__1__q95": "树林间的晾衣绳上挂着几件衣物，背景是草地和树干。",
"autosplice__40745__1__q95": "蓝色立柱上安装着黄色菱形标志和一块白色路牌，背景为蓝天。",
"autosplice__51588__authentic__q95": "格纹纸上放着一份加料热狗，周围有阴影和餐桌纹理。",
"autosplice__46645__authentic__q95": "一幅装在金色雕花画框里的风景画，画面有树木、水面和天空。",
"autosplice__56338__authentic__q95": "灰色粗糙墙面上伸出一段金属刀刃或尖锐构件，表面纹理清晰。",
"autosplice__55878__authentic__q95": "一名留脏辫、穿绿色上衣的男性正面近景，颈部有纹身。",
"autosplice__72162__authentic__q95": "美国国会大厦穹顶占据画面主体，天空中有飞机飞过。",
"autosplice__44154__authentic__q95": "一名穿西装打领带的年轻男性肖像，背景为蓝色渐变。",
"autosplice__62579__authentic__q95": "一名穿白色球衣的橄榄球运动员在红色背景前，手持橄榄球。",
"autosplice__55072__authentic__q95": "围栏旁的草地和土地上有一只动物（鹿/犬类）经过。",
"autosplice__53995__authentic__q95": "一名年长男性穿西装讲话，右手抬起，背景是室内会议环境。",
"autosplice__48074__authentic__q95": "一架老式螺旋桨飞机停在临水展区，背景有建筑和码头。",
"autosplice__55240__authentic__q95": "一名穿白蓝运动服的网球运动员侧脸，手靠近嘴边。",
"autosplice__64247__authentic__q95": "一名留胡须的中年男性正面近景，穿深色上衣。",
"autosplice__45713__authentic__q95": "一名男性的面部近景，侧光照亮皮肤和胡须纹理。",
"autosplice__41158__authentic__q95": "一名穿红色球衣的男性近景，闭眼、表情用力。",
"autosplice__40323__authentic__q95": "海滩上竖着黄色“SHARK SIGHTED TODAY”警示牌，背景有海面和天空。",
"genimage__ADM__429_adm_174__q95": "黑色背景上放着一颗写有字迹的棒球。",
"genimage__Glide__GLIDE_1000_200_03_323_glide_00020__q95": "绿色植物茎叶上停着一只橙黑相间的蝴蝶。",
"genimage__Midjourney__506_midjourney_198__q95": "黑色背景中有一个金属质感的螺旋/玫瑰形雕塑。",
"genimage__SD14__626_sdv4_00074__q95": "灰色粗糙地面上一簇橙黄色火焰或火花正在燃烧。",
"genimage__VQDM__VQDM_1000_200_04_412_vqdm_00039__q95": "透明塑料包装中装着一只白色瓶身、蓝色标签的瓶子。",
"genimage__ADM__788_adm_85__q95": "拥挤的商店货架上摆满小雕像、盒装商品和杂物。",
"genimage__Midjourney__179_midjourney_88__q95": "黑色犬只的头部近景，眼睛和口鼻清晰，背景虚化。",
"genimage__SD15__950_sdv5_00027__q95": "木桌上放着一只切开的橙子和一只完整橙子。",
"genimage__Midjourney__44_midjourney_169__q95": "沙地和草丛中有一只带条纹的蜥蜴。",
"genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95": "深红色布面上放着一只白色空碗，光线从上方照下。",
"genimage__Real__64d59fc7-cda5-4895-9d9a-49114237dac6__q95": "黑白照片中一名戴眼镜的女性微笑，背景是户外。",
"genimage__Real__3073d710-f7e0-4656-b0f3-5c9203bd4e7d__q95": "两名工作人员在蓝色墙面前操作摄影机/支架设备。",
"genimage__Real__1932e06b-94bc-40a6-850e-ad223f832179__q95": "白色桌面放着一块拆开的硬盘，盘片和电路板可见。",
"genimage__Real__193e08f5-1bb2-4c6a-85ba-f8402ad0dd2b__q95": "路边竖着黄色“SPEED BUMP”标志，背景有树木和行人。",
"genimage__Real__c85cc211-4239-4e38-8194-2ff854c8a46a__q95": "黑白照片中一名戴粉色帽子和墨镜的男性，穿深色外套。",
"genimage__Real__cb704004-f47f-45c8-a28b-57a118a3bd4f__q95": "蓝天背景下一座高塔，塔身白色、顶部有红白结构。",
"genimage__Real__cb46de47-a92a-426a-8a3f-97540eaf7236__q95": "浅色背景上放着两块粉红色半透明圆形物体。",
}

REGION = {
"autosplice__42407__1__q95": "中央的喷气式战斗机及尾焰",
"autosplice__55316__0__q95": "撑红伞的行人与右侧屋顶",
"autosplice__68007__2__q95": "汤碗的碗沿与汤面",
"autosplice__54465__0__q95": "手持花束及石台边缘",
"autosplice__39890__2__q95": "圆形国民警卫队徽章整体",
"autosplice__56417__0__q95": "悬挂的英国国旗整体",
"autosplice__71733__1__q95": "雪地卡车车头与车灯",
"autosplice__71601__1__q95": "红衣奔跑人物及其周围墙面",
"autosplice__54254__2__q95": "走廊墙上的电视屏幕组",
"autosplice__44401__0__q95": "墙面文字与涂鸦区域",
"autosplice__39969__1__q95": "红白客车车身",
"autosplice__43815__1__q95": "歌手面部与麦克风",
"autosplice__72167__2__q95": "女性面部、头发与肩部",
"autosplice__65766__0__q95": "女性头发、面部与手部",
"autosplice__47225__0__q95": "女性面部与蓝色上衣",
"autosplice__58930__1__q95": "年轻男性的面部与上衣",
"autosplice__56370__2__q95": "白衣女性的上半身与夹板",
"autosplice__60598__0__q95": "餐盘中的汉堡、炸鸡与薯条",
"autosplice__66299__1__q95": "球员面部与球帽",
"autosplice__71695__0__q95": "蓝色夹克上的美国国旗臂章",
"autosplice__59634__1__q95": "手与胡萝卜",
"autosplice__42035__1__q95": "橙色饮料瓶与饮用者口部",
"autosplice__49278__0__q95": "女性面部与麦克风",
"autosplice__51688__0__q95": "女性背部与亮片裙",
"autosplice__59838__1__q95": "雪人整体",
"autosplice__55310__1__q95": "木制报刊箱与箱门",
"autosplice__54029__1__q95": "晾衣绳上的衣物",
"autosplice__40745__1__q95": "黄色菱形标志与白色路牌",
"autosplice__51588__authentic__q95": "热狗与格纹纸",
"autosplice__46645__authentic__q95": "金色画框与油画表面",
"autosplice__56338__authentic__q95": "墙面上的金属刀刃/尖锐构件",
"autosplice__55878__authentic__q95": "男性面部、颈部和纹身",
"autosplice__72162__authentic__q95": "国会大厦穹顶与天空区域",
"autosplice__44154__authentic__q95": "男性面部与西装领口",
"autosplice__62579__authentic__q95": "球员面部与肩部球衣",
"autosplice__55072__authentic__q95": "围栏旁动物身体",
"autosplice__53995__authentic__q95": "男性面部与抬起的手",
"autosplice__48074__authentic__q95": "老式飞机机身与机翼",
"autosplice__55240__authentic__q95": "网球运动员面部与手",
"autosplice__64247__authentic__q95": "男性胡须与面部",
"autosplice__45713__authentic__q95": "男性面部、皮肤与胡须",
"autosplice__41158__authentic__q95": "男性面部与红色球衣",
"autosplice__40323__authentic__q95": "黄色警示牌边缘与文字",
"genimage__ADM__429_adm_174__q95": "棒球与表面字迹",
"genimage__Glide__GLIDE_1000_200_03_323_glide_00020__q95": "蝴蝶翅膀与身体",
"genimage__Midjourney__506_midjourney_198__q95": "金属螺旋雕塑整体",
"genimage__SD14__626_sdv4_00074__q95": "火焰与地面交界",
"genimage__VQDM__VQDM_1000_200_04_412_vqdm_00039__q95": "瓶身与塑料包装",
"genimage__ADM__788_adm_85__q95": "货架上的商品与包装",
"genimage__Midjourney__179_midjourney_88__q95": "犬只面部与眼睛",
"genimage__SD15__950_sdv5_00027__q95": "切开的橙子果肉",
"genimage__Midjourney__44_midjourney_169__q95": "蜥蜴身体与沙地",
"genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95": "白碗与碗口",
"genimage__Real__64d59fc7-cda5-4895-9d9a-49114237dac6__q95": "女性头发与面部",
"genimage__Real__3073d710-f7e0-4656-b0f3-5c9203bd4e7d__q95": "人物与摄影设备",
"genimage__Real__1932e06b-94bc-40a6-850e-ad223f832179__q95": "硬盘盘片与电路板",
"genimage__Real__193e08f5-1bb2-4c6a-85ba-f8402ad0dd2b__q95": "警示牌与路边背景",
"genimage__Real__c85cc211-4239-4e38-8194-2ff854c8a46a__q95": "男性面部、帽子与墨镜",
"genimage__Real__cb704004-f47f-45c8-a28b-57a118a3bd4f__q95": "高塔塔身与天空",
"genimage__Real__cb46de47-a92a-426a-8a3f-97540eaf7236__q95": "粉色半透明物体",
}

# Plan sequences.  Probe first is the default for whole-image questions;
# local-first sequences cover concrete visual candidates; both local orders
# occur so the model does not learn a fixed three-tool script.
SEQ = {
"autosplice__42407__1__q95": ["trufor"],
"autosplice__55316__0__q95": ["trufor"],
"autosplice__68007__2__q95": ["trufor"],
"autosplice__54465__0__q95": ["trufor"],
"autosplice__39890__2__q95": ["trufor"],
"autosplice__56417__0__q95": ["trufor", "pim"],
"autosplice__71733__1__q95": ["pim", "trufor"],
"autosplice__71601__1__q95": ["trufor", "pim"],
"autosplice__54254__2__q95": ["trufor"],
"autosplice__44401__0__q95": ["pim", "trufor"],
"autosplice__39969__1__q95": ["probe", "trufor", "pim"],
"autosplice__43815__1__q95": ["trufor", "pim"],
"autosplice__72167__2__q95": ["pim", "trufor"],
"autosplice__65766__0__q95": ["trufor", "probe"],
"autosplice__47225__0__q95": ["trufor", "pim", "probe"],
"autosplice__58930__1__q95": ["trufor", "pim"],
"autosplice__56370__2__q95": ["trufor", "pim"],
"autosplice__60598__0__q95": ["trufor", "pim"],
"autosplice__66299__1__q95": ["pim", "trufor"],
"autosplice__71695__0__q95": ["trufor", "pim"],
"autosplice__59634__1__q95": ["trufor", "pim"],
"autosplice__42035__1__q95": ["trufor"],
"autosplice__49278__0__q95": ["pim"],
"autosplice__51688__0__q95": ["pim"],
"autosplice__59838__1__q95": ["pim", "trufor"],
"autosplice__55310__1__q95": ["trufor"],
"autosplice__54029__1__q95": ["trufor", "pim"],
"autosplice__40745__1__q95": ["pim"],
"autosplice__51588__authentic__q95": ["trufor", "probe"],
"autosplice__46645__authentic__q95": ["trufor", "pim"],
"autosplice__56338__authentic__q95": ["trufor", "probe"],
"autosplice__55878__authentic__q95": ["trufor", "pim"],
"autosplice__72162__authentic__q95": ["probe", "pim"],
"autosplice__44154__authentic__q95": ["trufor", "probe"],
"autosplice__62579__authentic__q95": ["probe", "trufor", "pim"],
"autosplice__55072__authentic__q95": ["pim", "probe"],
"autosplice__53995__authentic__q95": ["pim", "probe"],
"autosplice__48074__authentic__q95": ["pim", "probe"],
"autosplice__55240__authentic__q95": ["pim", "probe"],
"autosplice__64247__authentic__q95": ["pim", "probe"],
"autosplice__45713__authentic__q95": ["probe", "trufor", "pim"],
"autosplice__41158__authentic__q95": ["probe", "trufor"],
"autosplice__40323__authentic__q95": ["trufor", "pim"],
"genimage__ADM__429_adm_174__q95": ["probe", "pim"],
"genimage__Glide__GLIDE_1000_200_03_323_glide_00020__q95": ["probe", "trufor"],
"genimage__Midjourney__506_midjourney_198__q95": ["probe", "trufor", "pim"],
"genimage__SD14__626_sdv4_00074__q95": ["probe", "trufor"],
"genimage__VQDM__VQDM_1000_200_04_412_vqdm_00039__q95": ["probe", "pim"],
"genimage__ADM__788_adm_85__q95": ["probe", "pim"],
"genimage__Midjourney__179_midjourney_88__q95": ["probe", "pim"],
"genimage__SD15__950_sdv5_00027__q95": ["probe", "trufor", "pim"],
"genimage__Midjourney__44_midjourney_169__q95": ["probe", "trufor"],
"genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95": ["probe", "trufor"],
"genimage__Real__64d59fc7-cda5-4895-9d9a-49114237dac6__q95": ["probe", "pim"],
"genimage__Real__3073d710-f7e0-4656-b0f3-5c9203bd4e7d__q95": ["probe", "trufor"],
"genimage__Real__1932e06b-94bc-40a6-850e-ad223f832179__q95": ["probe", "pim"],
"genimage__Real__193e08f5-1bb2-4c6a-85ba-f8402ad0dd2b__q95": ["probe", "trufor"],
"genimage__Real__c85cc211-4239-4e38-8194-2ff854c8a46a__q95": ["probe", "trufor", "pim"],
"genimage__Real__cb704004-f47f-45c8-a28b-57a118a3bd4f__q95": ["probe", "trufor"],
"genimage__Real__cb46de47-a92a-426a-8a3f-97540eaf7236__q95": ["probe", "trufor", "pim"],
}

PRIMARY = {
"autosplice__42407__1__q95": "C", "autosplice__55316__0__q95": "C",
"autosplice__68007__2__q95": "C", "autosplice__54465__0__q95": "C",
"autosplice__39890__2__q95": "C", "autosplice__56417__0__q95": "B",
"autosplice__54254__2__q95": "A", "autosplice__44401__0__q95": "B",
"autosplice__39969__1__q95": "B", "autosplice__43815__1__q95": "B",
"autosplice__72167__2__q95": "B", "autosplice__65766__0__q95": "B",
"autosplice__47225__0__q95": "B", "autosplice__58930__1__q95": "B",
"autosplice__56370__2__q95": "B", "autosplice__60598__0__q95": "B",
"autosplice__66299__1__q95": "B", "autosplice__71695__0__q95": "B",
"autosplice__59634__1__q95": "B", "autosplice__42035__1__q95": "B",
"autosplice__49278__0__q95": "A", "autosplice__51688__0__q95": "A",
"autosplice__59838__1__q95": "B", "autosplice__55310__1__q95": "B",
"autosplice__54029__1__q95": "A", "autosplice__40745__1__q95": "B",
"autosplice__71733__1__q95": "B", "autosplice__71601__1__q95": "B",
"autosplice__51588__authentic__q95": "A", "autosplice__46645__authentic__q95": "A",
"autosplice__56338__authentic__q95": "A", "autosplice__55878__authentic__q95": "A",
"autosplice__72162__authentic__q95": "A", "autosplice__44154__authentic__q95": "C",
"autosplice__62579__authentic__q95": "B", "autosplice__55072__authentic__q95": "A",
"autosplice__53995__authentic__q95": "A", "autosplice__48074__authentic__q95": "A",
"autosplice__55240__authentic__q95": "A", "autosplice__64247__authentic__q95": "A",
"autosplice__45713__authentic__q95": "A", "autosplice__41158__authentic__q95": "C",
"autosplice__40323__authentic__q95": "A",
"genimage__ADM__429_adm_174__q95": "C", "genimage__Glide__GLIDE_1000_200_03_323_glide_00020__q95": "C",
"genimage__Midjourney__506_midjourney_198__q95": "C", "genimage__SD14__626_sdv4_00074__q95": "C",
"genimage__VQDM__VQDM_1000_200_04_412_vqdm_00039__q95": "C", "genimage__ADM__788_adm_85__q95": "C",
"genimage__Midjourney__179_midjourney_88__q95": "C", "genimage__SD15__950_sdv5_00027__q95": "C",
"genimage__Midjourney__44_midjourney_169__q95": "C",
"genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95": "C",
"genimage__Real__64d59fc7-cda5-4895-9d9a-49114237dac6__q95": "A",
"genimage__Real__3073d710-f7e0-4656-b0f3-5c9203bd4e7d__q95": "C",
"genimage__Real__1932e06b-94bc-40a6-850e-ad223f832179__q95": "A",
"genimage__Real__193e08f5-1bb2-4c6a-85ba-f8402ad0dd2b__q95": "C",
"genimage__Real__c85cc211-4239-4e38-8194-2ff854c8a46a__q95": "A",
"genimage__Real__cb704004-f47f-45c8-a28b-57a118a3bd4f__q95": "C",
"genimage__Real__cb46de47-a92a-426a-8a3f-97540eaf7236__q95": "A",
}

# Additional capability tags beyond the primary class.
TAGS = {
"autosplice__42407__1__q95": ["A1", "B6", "C2"],
"autosplice__55316__0__q95": ["A1", "A2", "B6", "C2"],
"autosplice__68007__2__q95": ["A1", "A2", "B6", "C2"],
"autosplice__54465__0__q95": ["A1", "C2"],
"autosplice__39890__2__q95": ["A1", "A3", "C6"],
"autosplice__56417__0__q95": ["A1", "A3", "B4"],
"autosplice__71733__1__q95": ["A1", "A5", "B3", "C2"],
"autosplice__71601__1__q95": ["A1", "B4"],
"autosplice__54254__2__q95": ["A1", "B6", "C2"],
"autosplice__44401__0__q95": ["A3", "A5", "B3", "C2"],
"autosplice__39969__1__q95": ["A3", "B4"],
"autosplice__43815__1__q95": ["A4", "B4"],
"autosplice__72167__2__q95": ["A3", "A4", "A5", "B3"],
"autosplice__65766__0__q95": ["A4", "B1", "C4"],
"autosplice__47225__0__q95": ["A4", "B4", "C4"],
"autosplice__58930__1__q95": ["A4", "B1", "B5"],
"autosplice__56370__2__q95": ["A4", "B1", "B4"],
"autosplice__60598__0__q95": ["A4", "B1", "B5"],
"autosplice__66299__1__q95": ["A4", "A5", "B2"],
"autosplice__71695__0__q95": ["A4", "B2"],
"autosplice__59634__1__q95": ["A4", "B1", "B5"],
"autosplice__42035__1__q95": ["A4", "C2"],
"autosplice__49278__0__q95": ["A5", "C2"],
"autosplice__51688__0__q95": ["A5", "C2"],
"autosplice__59838__1__q95": ["A5", "B3"],
"autosplice__55310__1__q95": ["A1", "B6", "C2"],
"autosplice__54029__1__q95": ["A1", "B4", "C2"],
"autosplice__40745__1__q95": ["A5", "B3", "C2"],
"autosplice__51588__authentic__q95": ["A6", "B5", "C8"],
"autosplice__46645__authentic__q95": ["A6", "B4", "C8"],
"autosplice__56338__authentic__q95": ["A6", "C8"],
"autosplice__55878__authentic__q95": ["A6", "B4"],
"autosplice__72162__authentic__q95": ["A6", "C3"],
"autosplice__44154__authentic__q95": ["C7", "C8"],
"autosplice__62579__authentic__q95": ["B7", "C7", "C8"],
"autosplice__55072__authentic__q95": ["A6", "C3"],
"autosplice__53995__authentic__q95": ["C3"],
"autosplice__48074__authentic__q95": ["A6", "C3"],
"autosplice__55240__authentic__q95": ["C3"],
"autosplice__64247__authentic__q95": ["A6", "C3"],
"autosplice__45713__authentic__q95": ["A6", "B4"],
"autosplice__41158__authentic__q95": ["C7", "C8"],
"autosplice__40323__authentic__q95": ["A6", "B4", "C3"],
"genimage__ADM__429_adm_174__q95": ["C1", "C5"],
"genimage__Glide__GLIDE_1000_200_03_323_glide_00020__q95": ["C1"],
"genimage__Midjourney__506_midjourney_198__q95": ["C1", "C5"],
"genimage__SD14__626_sdv4_00074__q95": ["C1", "C5"],
"genimage__VQDM__VQDM_1000_200_04_412_vqdm_00039__q95": ["C1", "C5"],
"genimage__ADM__788_adm_85__q95": ["C1"],
"genimage__Midjourney__179_midjourney_88__q95": ["C5"],
"genimage__SD15__950_sdv5_00027__q95": ["C1", "C5"],
"genimage__Midjourney__44_midjourney_169__q95": ["C5", "C8"],
"genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95": ["C4", "C7"],
"genimage__Real__64d59fc7-cda5-4895-9d9a-49114237dac6__q95": ["A6", "C3"],
"genimage__Real__3073d710-f7e0-4656-b0f3-5c9203bd4e7d__q95": ["C3"],
"genimage__Real__1932e06b-94bc-40a6-850e-ad223f832179__q95": ["A6", "C3"],
"genimage__Real__193e08f5-1bb2-4c6a-85ba-f8402ad0dd2b__q95": ["C3"],
"genimage__Real__c85cc211-4239-4e38-8194-2ff854c8a46a__q95": ["A6", "C8"],
"genimage__Real__cb704004-f47f-45c8-a28b-57a118a3bd4f__q95": ["C3"],
"genimage__Real__cb46de47-a92a-426a-8a3f-97540eaf7236__q95": ["A6", "C3"],
}

# Target overrides.  Everything else is inferred from the dataset truth below.
TARGET_OVERRIDE = {
"autosplice__44154__authentic__q95": {"verdict": "Uncertain", "local": "Uncertain", "certainty": None},
"autosplice__41158__authentic__q95": {"verdict": "Uncertain", "local": "Uncertain", "certainty": None},
"autosplice__62579__authentic__q95": {"verdict": "Uncertain", "local": "Uncertain", "certainty": None},
"genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95": {
    "verdict": "Uncertain", "local": "Uncertain", "certainty": None},
}

VISUAL_NOTE = {
"autosplice__42407__1__q95": "喷气式战斗机与道路场景的尺度/阴影不协调。",
"autosplice__55316__0__q95": "红伞行人与村道的边界可见，但没有可独立确认的编辑过程。",
"autosplice__68007__2__q95": "肉眼未见明显接缝，汤碗与桌面光度连续。",
"autosplice__54465__0__q95": "手部与花束边缘需要局部测量，不能仅凭外观定性。",
"autosplice__39890__2__q95": "徽章整体轮廓清楚，周围背景较暗。",
"autosplice__56417__0__q95": "国旗边缘与建筑墙面相接，局部边界需要核对。",
"autosplice__71733__1__q95": "车头与雪地光照关系需要局部测量。",
"autosplice__71601__1__q95": "人物与墙面/地面的接触关系是主要疑点。",
"autosplice__54254__2__q95": "电视屏幕组的透视和边框需要核对。",
"autosplice__44401__0__q95": "墙面文字与砖墙纹理连续，肉眼难以单独确认编辑。",
"autosplice__39969__1__q95": "客车与街道/行人的边界是可见疑点。",
"autosplice__43815__1__q95": "人物与麦克风的边界和绘画质感可能触发响应。",
"autosplice__72167__2__q95": "头发/面部边界在近景中占据大面积。",
"autosplice__65766__0__q95": "面部、头发与手部交叠，肉眼未见明确编辑缝。",
"autosplice__47225__0__q95": "人物面部与蓝色上衣边界需要局部测量。",
"autosplice__58930__1__q95": "人物整体与草地背景相接，肉眼未见明显接缝。",
"autosplice__56370__2__q95": "人物与室内背景的边界需要核对。",
"autosplice__60598__0__q95": "食物与餐盘纹理自然，肉眼未见明确编辑。",
"autosplice__66299__1__q95": "球帽/面部是具体小候选，需局部测量。",
"autosplice__71695__0__q95": "臂章是具体小对象，边界和织物纹理需核对。",
"autosplice__59634__1__q95": "胡萝卜与手部/锅沿的关系是具体候选。",
"autosplice__42035__1__q95": "瓶口与人物口部相接，属于具体局部候选。",
"autosplice__49278__0__q95": "麦克风与面部接近，肉眼未见明确编辑缝。",
"autosplice__51688__0__q95": "背部亮片裙与木墙纹理差异较大。",
"autosplice__59838__1__q95": "雪人整体轮廓与深色背景分离。",
"autosplice__55310__1__q95": "报刊箱箱门与报纸边缘清晰。",
"autosplice__54029__1__q95": "衣物与树林/晾衣绳的关系需要局部测量。",
"autosplice__40745__1__q95": "黄牌与蓝柱的边界是具体候选。",
}

def _target(row):
    sid = row["sample_id"]
    if sid in TARGET_OVERRIDE:
        return TARGET_OVERRIDE[sid]
    if row["dataset"] == "GenImage":
        if row["group"] == "Real":
            return {"verdict": "Real", "local": "Not tampered", "certainty": "High"}
        return {"verdict": "Fake", "local": "Uncertain", "certainty": "High"}
    if row["ground_truth"] == "Real":
        return {"verdict": "Real", "local": "Not tampered", "certainty": "High"}
    return {"verdict": "Fake", "local": "Tampered", "certainty": "High"}


def _top_tool(row):
    top = row.get("top_candidate") or {}
    per = top.get("per_source") or {}
    if "trufor" in per and per["trufor"].get("reliability") is not None:
        return "trufor"
    if "pim" in per:
        return "pim"
    if "trufor" in per:
        return "trufor"
    return None


def _generic(row, target, tags):
    sid = row["sample_id"]
    seq = SEQ[sid]
    region = REGION[sid]
    first = seq[0]
    if first == "probe":
        first_susp = "整体是否由 AI 生成尚未测量；先回答整图来源，不能用局部未测定性总体。"
        first_reason = "先调用 PROBE：整图来源尚未测量，且整图判断与局部编辑是两个独立目标。"
    elif first == "trufor":
        first_susp = f"画面中{region}是具体局部候选，肉眼不足以单独确认编辑；先获取异常图和同区可靠性。"
        first_reason = f"先调用 TruFor：{region}需要局部测量，先看响应、覆盖范围和同区可靠性。"
    else:
        first_susp = f"画面中{region}是具体可见候选，先确认局部热图的响应位置。"
        first_reason = f"先调用 PIM：{region}是具体候选，先用只返回异常热图的专家定位响应。"

    next_susp = []
    next_reason = []
    for nxt in seq[1:]:
        if nxt == "pim":
            next_susp.append("现有局部响应/定位仍有具体疑点，PIM 的同区热图可检验是否重现。")
            next_reason.append("调用 PIM 复核同一候选区域，检查是否有独立的热区响应。")
        elif nxt == "trufor":
            next_susp.append("PIM 只有热图，没有同区可靠性；需要 TruFor 的异常图与可靠性复核。")
            next_reason.append("调用 TruFor 复核该候选区域，获取异常图和同区可靠性。")
        else:
            next_susp.append("局部证据已出现，但仍需要整图来源分数区分整图生成与局部编辑。")
            next_reason.append("调用 PROBE 测量整图来源，补足总体判断。")

    if target["local"] == "Tampered":
        tool = _top_tool(row)
        if tool == "trufor":
            region_reason = (
                "候选覆盖{content}（bbox {bbox}）；该区域是具体内容而非泛化背景，"
                "没有与该位置和形状相符的自然结构解释，支持该处存在局部内容篡改；"
                "不声称具体编辑手法")
        else:
            region_reason = (
                "PIM 的高响应候选覆盖{content}（bbox {bbox}）；该热区与具体内容边界相符，"
                "支持该处存在局部内容篡改；不声称具体编辑手法")
    else:
        region_reason = ""

    if target["local"] == "Not tampered":
        local_exclusion = (
            f"局部响应落在{region}，该处是连续的自然结构/物体材料，"
            "同区没有可见的内容添加、删除或替换；已测局部工具的可靠性、覆盖或热区"
            "没有补出独立的编辑证据。该热点只能算异常响应，不能据此判局部 Tampered。")
    else:
        local_exclusion = ""
    if target["local"] == "Uncertain":
        local_uncertainty = (
            f"局部专家在{region}有响应，但候选与整图生成纹理/自然结构难以分开，"
            "当前没有足够的具体内容变化或同区反证来确定局部编辑；保留 Uncertain，"
            "不把泛化热图当成确证。")
    else:
        local_uncertainty = ""

    if target["verdict"] == "Fake" and target["local"] == "Tampered":
        overall = ("局部 Tampered 已由真实局部测量和候选区域内容支持；"
                   "按项目规则总体 verdict 必须为 Fake。")
        report = f"局部测量支持{region}的篡改候选，总体按局部 Tampered 判 Fake。"
    elif target["verdict"] == "Fake":
        overall = ("PROBE 的高位整图来源分数支持 AI 生成；局部调查没有形成独立的编辑证据，"
                   "总体判 Fake，局部分项单独保留。")
        report = "整图来源证据支持 Fake；局部未形成独立的局部编辑证据。"
    elif target["verdict"] == "Real":
        overall = ("PROBE 未建立强整图生成证据；局部专家未支持内容编辑，"
                   "现有证据更符合真实拍摄，总体判 Real。")
        report = "整图来源未支持生成；局部响应缺少内容变化支持，总体判 Real。"
    else:
        overall = ("整图来源与局部专家证据存在冲突或不足，现有工具无法进一步解决该具体疑点；"
                   "总体保留 Uncertain，不把未解决冲突写成 Real 或 Fake。")
        report = "整图与局部证据冲突/不足，现有工具无法解决，总体保留 Uncertain。"

    remaining = ("未调用其他专家：现有单一局部测量的区域响应、覆盖和内容对应已足以回答"
                 "当前具体疑点；若出现新的同区疑点才补测，不为凑齐工具栏调用。" if len(seq) == 1
                 else "已执行局部复核；未再追加工具，因为现有证据已能说明该具体疑点。")
    return {
        "first_suspicion": first_susp,
        "first_reason": first_reason,
        "next_suspicions": next_susp,
        "next_reasons": next_reason,
        "region_reason": region_reason,
        "local_exclusion": local_exclusion,
        "local_uncertainty": local_uncertainty,
        "overall_reason": overall,
        "report": report,
        "remaining_uncertainty": remaining,
        "visual_note": VISUAL_NOTE.get(sid, ""),
    }


LOCAL_U = {
"autosplice__44154__authentic__q95": (
    "PROBE 的高位整图分数与 TruFor 的中等响应/中等可靠性、普通肖像内容形成冲突；"
    "现有工具无法判断是整图生成误报还是局部编辑，局部保留 Uncertain。"),
"autosplice__41158__authentic__q95": (
    "PROBE 高位，但 TruFor 的区域响应和覆盖都很小，肉眼内容为普通人物；"
    "整图高分与局部弱证据冲突，现有工具无法解决，局部保留 Uncertain。"),
"autosplice__62579__authentic__q95": (
    "PROBE 高位支持 Fake；TruFor 区域响应中等、可靠性不足高，PIM 同区有响应，"
    "但人物/球衣内容仍像真实比赛照片，整图生成、局部编辑和自然纹理三种解释冲突，"
    "现有工具无法解决，局部保留 Uncertain。"),
"genimage__Glide__GLIDE_1000_200_03_323_glide_00020__q95": (
    "PROBE 高位支持整图 Fake；TruFor 在蝴蝶区域没有高响应候选，局部编辑没有有效定位，"
    "只能保留 Uncertain，不能把整图生成当成局部编辑证据。"),
"genimage__Glide__GLIDE_1000_200_06_659_glide_00020__q95": (
    "PROBE 处于中间档，TruFor 在白碗区域没有高响应候选；整图和局部都没有形成可判定证据，"
    "现有工具无法进一步解决，总体和局部都保留 Uncertain。"),
"genimage__ADM__429_adm_174__q95": (
    "PIM 在棒球与表面字迹有热区，但整图本身已是生成图，热区与整图生成纹理重合；"
    "无法区分局部重绘与整图生成，局部保留 Uncertain。"),
"genimage__Midjourney__506_midjourney_198__q95": (
    "TruFor/PIM 在金属螺旋雕塑整体有强响应，但候选覆盖整个物体，且整图本身为生成图；"
    "无法区分局部重绘与整图生成，局部保留 Uncertain。"),
"genimage__SD14__626_sdv4_00074__q95": (
    "TruFor 在火焰与地面交界有响应，但同区可靠性中低；整图生成已成立，"
    "热区可由生成纹理/火焰本身解释，无法确认局部编辑，局部保留 Uncertain。"),
"genimage__VQDM__VQDM_1000_200_04_412_vqdm_00039__q95": (
    "PIM 在瓶身与塑料包装有热区，但 PIM 没有可靠性图，整图又已是生成图；"
    "无法区分局部重绘与整图生成，局部保留 Uncertain。"),
"genimage__ADM__788_adm_85__q95": (
    "PIM 在货架商品与包装上有热区，但整图本身为生成图，热区可由密集商品纹理解释；"
    "无法确认局部编辑，局部保留 Uncertain。"),
"genimage__Midjourney__179_midjourney_88__q95": (
    "PIM 在犬只面部有强热区，但 PIM 没有同区可靠性，且整图已是生成图；"
    "无法区分局部重绘与整图生成，局部保留 Uncertain。"),
"genimage__SD15__950_sdv5_00027__q95": (
    "TruFor 在切开的橙子果肉有强响应且可靠性中等，但热点可由橙子纹理和整图生成解释；"
    "无法确认局部编辑，局部保留 Uncertain。"),
"genimage__Midjourney__44_midjourney_169__q95": (
    "PIM 在蜥蜴身体与沙地有热区，PIM 没有可靠性图，整图本身又是生成图；"
    "无法区分局部重绘与整图生成，局部保留 Uncertain。"),
}


def main():
    data = json.loads(SEL.read_text(encoding="utf-8"))
    plans = []
    for row in data["samples"]:
        sid = row["sample_id"]
        target = _target(row)
        tags = TAGS[sid]
        g = _generic(row, target, tags)
        if target["local"] == "Uncertain" and sid in LOCAL_U:
            g["local_uncertainty"] = LOCAL_U[sid]
        region = None
        if target["local"] == "Tampered":
            tool = _top_tool(row)
            top = row.get("top_candidate") or {}
            bbox = top.get("bbox_normalized_1000")
            if not bbox:
                raise SystemExit(f"{sid}: target Tampered without top bbox")
            per = (top.get("per_source") or {}).get(
                "trufor" if tool == "trufor" else "pim", {})
            if not per:
                raise SystemExit(f"{sid}: target tool {tool} absent from top candidate")
            # The merged candidate bbox is the union of both experts; the
            # supervised region uses this expert's own candidate bbox, which
            # is what the evidence token actually reports for that tool.
            own_bbox = per.get("bbox_normalized_1000") or bbox
            region = {
                "tool": tool,
                "bbox": own_bbox,
                "content": REGION[sid],
            }
        plan = {
            "sample_id": sid,
            "dataset": row["dataset"],
            "group": row["group"],
            "ground_truth": row["ground_truth"],
            "whole_image_generation": "Real" if row["ground_truth"] == "Real" else row.get("whole_image_generation", "Fake"),
            "local_manipulation": row.get("local_manipulation"),
            "path": row["path"],
            "source_path": row.get("source_path"),
            "mask_path": row.get("mask_path"),
            "source_id": row["source_id"],
            "observation": OBS[sid],
            "region_content": REGION[sid],
            "sequence": SEQ[sid],
            "primary_capability": PRIMARY[sid],
            "capabilities": tags,
            "target": {
                "verdict": target["verdict"],
                "local_manipulation": target["local"],
                "certainty": target["certainty"],
            },
            "region": region,
            **g,
            "provenance": row.get("provenance") or {},
            "selection_reason": "supports " + ", ".join(tags),
        }
        # The target truth field must not silently disagree with the data row.
        if row["dataset"] == "AutoSplice":
            expected = "Tampered" if row["ground_truth"] == "Fake" else "Not tampered"
        else:
            expected = "Uncertain" if row["group"] != "Real" else "Not tampered"
        if target["local"] not in (expected, "Uncertain"):
            raise SystemExit(f"{sid}: target local {target['local']} vs {expected}")
        plans.append(plan)
    OUT.write_text(json.dumps({
        "schema": "sft_evidence60_plans/1",
        "created_at": "2026-12-12",
        "n": len(plans),
        "assistant_source": "teacher_scripted_real_tools",
        "samples": plans,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "n": len(plans),
        "primary": {k: sum(1 for p in plans if p["primary_capability"] == k)
                    for k in ("A", "B", "C")},
        "target_verdict": {k: sum(1 for p in plans if p["target"]["verdict"] == k)
                           for k in ("Fake", "Real", "Uncertain")},
        "target_local": {k: sum(1 for p in plans if p["target"]["local_manipulation"] == k)
                         for k in ("Tampered", "Not tampered", "Uncertain")},
        "first_tool": {k: sum(1 for p in plans if p["sequence"][0] == k)
                       for k in ("probe", "trufor", "pim")},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
