#!/usr/bin/env python3
"""§14.204 shared offline rules/loaders for G/I/J explanation quality,
evidence support and localization consistency on frozen benchmark2000.

Read-only: reuses existing records/traces/masks/truth; never runs models or
experts and never edits historical outputs. All automatic fields are rule
proxies, not human explanation-correctness labels.
"""
from __future__ import annotations
import collections, csv, hashlib, json, math, random, re, sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import j_fakeshield_14203_common as J  # truth loader, mask_eval, sha/text helpers

DATA = ROOT / "dataset" / "benchmark2000_v1"
FORMAL = ROOT / "sft_data" / "benchmark2000_formal_14200"
G_DEEP = FORMAL / "deep" / "G_auto_deep"
I_DIR = ROOT / "sft_data" / "benchmark2000_i_fakevlm_14202"
J_DIR = ROOT / "sft_data" / "benchmark2000_j_fakeshield_14203"
OUT = ROOT / "sft_data" / "benchmark2000_explanation_consistency_14204_20261230"
ANALYSIS = OUT / "analysis"
AUDIT = OUT / "audit"
REVIEW_DELTA = OUT / "review_delta"
GROUP_LABEL = {"G": "G_auto_deep", "I": "I_fakevlm", "J": "J_fakeshield"}
SYSTEM_FAILURE = "SYSTEM_FAILURE"
GRID = 64
SEED = 14204
EPS = 1e-12


def ts():
    from datetime import datetime
    return datetime.now().astimezone().isoformat(timespec="seconds")


def ensure_dirs():
    for d in (OUT, ANALYSIS, AUDIT, REVIEW_DELTA, REVIEW_DELTA / "data",
              REVIEW_DELTA / "assets", REVIEW_DELTA / "assets" / "g_final_regions"):
        d.mkdir(parents=True, exist_ok=True)


def jload(p, default=None):
    p = Path(p)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def jwrite(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def jsonl_read(p):
    rows = []
    p = Path(p)
    if not p.exists():
        return rows
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
    return rows


def wcsv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = []
        seen = set()
        for r in rows:
            for k in r.keys():
                if k not in seen:
                    seen.add(k); fields.append(k)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            out = {}
            for k in fields:
                v = r.get(k)
                if isinstance(v, (list, dict)):
                    v = json.dumps(v, ensure_ascii=False)
                elif v is None:
                    v = ""
                out[k] = v
            w.writerow(out)


def rate(a, b):
    return round(float(a) / float(b), 4) if b else None


def r4(x):
    if x is None:
        return None
    try:
        return round(float(x), 4)
    except Exception:
        return None


def mean(vals):
    xs = [float(v) for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return round(sum(xs) / len(xs), 4) if xs else None


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(s):
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Loaders (read-only snapshots of existing outputs)
# ---------------------------------------------------------------------------
def load_truth():
    return J.load_truth_dict()


def load_inputs():
    rows = jload(DATA / "inputs.json", [])
    return rows if isinstance(rows, list) else []


def load_g_records(with_trace=False):
    out = {}
    for f in sorted(G_DEEP.glob("batch*/records.json")):
        rows = jload(f, []) or []
        for r in rows:
            if isinstance(r, dict) and r.get("sample_id"):
                out[str(r["sample_id"])] = r
    if with_trace:
        for sid, r in out.items():
            tp = r.get("trace_path")
            tr = {}
            if tp:
                p = Path(tp) if Path(tp).is_absolute() else ROOT / tp
                tr = jload(p, {}) or {}
            r = dict(r)
            r["_trace"] = tr
            out[sid] = r
    return out


def load_i_raw():
    rows = jsonl_read(I_DIR / "analysis" / "i_raw_outputs.jsonl")
    out = {}
    for r in rows:
        if isinstance(r, dict) and r.get("sample_id"):
            out[str(r["sample_id"])] = r
    return out


def load_j_records():
    det = {}
    for f in sorted(J_DIR.glob("detection/batches/batch*/records.jsonl")):
        for r in jsonl_read(f):
            if r.get("sample_id"):
                det[str(r["sample_id"])] = r
    loc = {}
    for f in sorted(J_DIR.glob("localization/batches/batch*/records.jsonl")):
        for r in jsonl_read(f):
            if r.get("sample_id"):
                loc[str(r["sample_id"])] = r
    return det, loc


# ---------------------------------------------------------------------------
# Text normalization / basic diagnostics
# ---------------------------------------------------------------------------
_ODD_CHARS = re.compile(r"[\u0400-\u04ff\ufffd\x00-\x08\x0b\x0c\x0e-\x1f]")
_WS = re.compile(r"\s+")


def norm_basic(text):
    return _WS.sub(" ", (text or "").replace("\u00a0", " ")).strip()


def normalize_dup(text, digits=True):
    t = norm_basic((text or "").lower())
    # normalize width/full-width punctuation and common quote marks
    t = t.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    t = t.replace("「", '"').replace("」", '"').replace("『", '"').replace("』", '"')
    if digits:
        t = re.sub(r"\d+(?:\.\d+)?", "#", t)
    t = re.sub(r"[^a-z0-9#\u4e00-\u9fff]+", " ", t)
    return _WS.sub(" ", t).strip()


def normalize_clause(text):
    t = normalize_dup(text, digits=True)
    # remove very short structural tokens
    return t.strip()


def text_diagnostics(text):
    raw = text or ""
    t = norm_basic(raw)
    odd = _ODD_CHARS.findall(raw)
    # duplicate sentence / word run diagnostics
    sents = [s.strip().lower() for s in re.split(r"[。！？!?;\n]+|(?<=\.)\s+", raw) if len(s.strip()) >= 4]
    sent_dup = len(sents) - len(set(sents)) if sents else 0
    words = re.findall(r"[a-zA-Z]+|[\u4e00-\u9fff]", raw.lower())
    max_run = 1; cur = 1
    for i in range(1, len(words)):
        if words[i] == words[i-1]:
            cur += 1; max_run = max(max_run, cur)
        else:
            cur = 1
    trigrams = [tuple(words[i:i+3]) for i in range(max(0, len(words)-2))]
    tri_dup = len(trigrams) - len(set(trigrams)) if trigrams else 0
    abnormal = bool(odd) or bool(re.search(r"\.{6,}|-{8,}|_{8,}", raw))
    repetition = bool(max_run >= 4 or sent_dup >= 1 or (len(trigrams) >= 20 and tri_dup / max(1, len(trigrams)) > 0.35))
    return {
        "chars": len(raw), "words_like": len(words), "odd_char_n": len(odd),
        "abnormal_char_flag": abnormal, "repetition_flag": repetition,
        "max_token_run": max_run, "duplicate_sentence_n": sent_dup,
    }


# ---------------------------------------------------------------------------
# Bilingual lexicons
# ---------------------------------------------------------------------------
def _rx(pat):
    return re.compile(pat, re.I)


# Object/scene lexicon: canonical term, coarse category, truth content domain
OBJECT_TERMS = [
    # person / face / body
    ("person", "person", "person_face", r"\b(?:persons?|people|human|woman|women|man|men|girl|boy|child|children|individual|figure|subject|crowd|player|athlete)\b|人物|行人|女性|男性|女子|男子|女孩|男孩|儿童|人群|选手|运动员|主体人物|主体"),
    ("face", "person", "person_face", r"\b(?:face|faces|facial)\b|面部|人脸|脸庞|脸"),
    ("body_part", "person", "person_face", r"\b(?:skin|hair|eyebrows?|eyes?|mouth|teeth|ear|ears|nose|hands?|fingers?|arms?|legs?|head|neck|shoulders?|body|limbs?|anatomy)\b|皮肤|头发|眉毛|眼睛|眼神|嘴|牙齿|耳朵|鼻子|手|手指|手臂|腿|头部|脖子|肩膀|身体|肢体|解剖"),
    ("clothing", "person", "person_face", r"\b(?:clothes|clothing|shirt|dress|jacket|coat|hat|glasses|uniform|sleeve|fabric)\b|衣服|服装|衬衫|裙子|外套|帽子|眼镜|制服|袖子|布料"),
    # document / text
    ("document", "document", "document_text", r"\b(?:document|documents?|paper|form|forms?|certificate|receipt|invoice|letter|contract|page|book|newspaper|poster|sign|label|ticket|passport|id card)\b|文档|文件|纸张|表单|证书|收据|发票|信|合同|页面|书|报纸|海报|标牌|标签|票据|护照|证件"),
    ("text", "document", "document_text", r"\b(?:text|texts|letter|letters|character|characters|font|fonts|typography|layout|paragraph|signature|logo|watermark|header|field|fields|number|numbers|word|words)\b|文字|文本|字符|字体|排版|版面|段落|签名|标志|水印|标题|字段|数字|单词"),
    # animal / plant / nature
    ("animal", "nature", "nature_animals_plants", r"\b(?:animal|animals|dog|cat|cats|bird|birds|horse|horses|panda|bear|lion|tiger|elephant|fish|insect|butterfly|scorpion|toy|toys|statue|sculpture)\b|动物|狗|猫|鸟|马|熊猫|熊|狮子|老虎|大象|鱼|昆虫|蝴蝶|蝎子|玩具|雕像|雕塑"),
    ("plant", "nature", "nature_animals_plants", r"\b(?:tree|trees|plant|plants|flower|flowers|leaf|leaves|grass|forest|bush|bushes|wood|wooden)\b|树|植物|花|叶子|草|森林|灌木|木头|木质"),
    ("nature_scene", "nature", "nature_animals_plants", r"\b(?:sky|cloud|clouds|mountain|mountains|water|lake|river|sea|ocean|beach|snow|sand|landscape|sunset|sunrise|sunlight)\b|天空|云|山|水面|水|湖|河|海|沙滩|雪|沙|风景|日落|日出|阳光"),
    # architecture / transport
    ("building", "architecture", "architecture_city_transport", r"\b(?:building|buildings|house|wall|walls|window|windows|door|doors|roof|ceiling|floor|stairs|bridge|tower|street|road|path|sidewalk|crosswalk|city|architecture)\b|建筑|房子|墙|墙壁|窗|门|屋顶|天花板|地板|楼梯|桥|塔|街道|道路|小路|人行道|城市"),
    ("vehicle", "architecture", "architecture_city_transport", r"\b(?:car|cars|vehicle|vehicles|train|bus|truck|bike|bicycle|motorcycle|boat|ship|plane|airplane|rail|wheel|mirror)\b|汽车|车辆|火车|公交|卡车|自行车|摩托车|船|飞机|铁轨|车轮|后视镜"),
    # products / food / indoor
    ("indoor_object", "product", "products_food_indoor", r"\b(?:chair|chairs|table|tables|shelf|shelves|bottle|cup|glass|can|cans|box|boxes|bag|bags|book|phone|lamp|clock|vase|basket|plate|bowl|furniture)\b|椅子|桌子|架子|货架|瓶子|杯|玻璃杯|罐|盒子|包|灯|时钟|花瓶|篮子|盘子|碗|家具"),
    ("food", "product", "products_food_indoor", r"\b(?:food|fruit|fruits|apple|banana|bread|cake|meat|strawberry|hot dog|lunchbox|meal|drink|wine|coffee)\b|食物|水果|苹果|香蕉|面包|蛋糕|肉|草莓|热狗|午餐盒|餐|饮料|咖啡"),
    # activity / complex
    ("activity", "activity", "activity_sports_news_complex", r"\b(?:sports?|game|match|competition|race|event|concert|protest|ceremony|news|broadcast|stage|audience|ball)\b|运动|比赛|赛事|活动|演唱会|仪式|新闻|舞台|观众|球"),
    # scenes / structures
    ("background", "scene", "", r"\b(?:background|foreground|scene|environment|setting)\b|背景|前景|场景|环境"),
    ("texture", "attribute", "", r"\b(?:texture|textures|pattern|patterns|noise|grain|pixel|pixels|surface|material|materials)\b|纹理|图案|噪点|颗粒|像素|表面|材质"),
    ("color_attribute", "attribute", "", r"\b(?:color|colors|colour|saturation|brightness|contrast|tone|tint|red|blue|green|yellow|black|white|gray|grey|golden|dark|bright)\b|颜色|色彩|饱和度|亮度|对比度|色调|红色|蓝色|绿色|黄色|黑色|白色|灰色|金色|深色|明亮"),
]
OBJECT_COMPILED = [(t, cat, dom, _rx(pat)) for t, cat, dom, pat in OBJECT_TERMS]

# Evidence/basis type lexicon (multi-label); order fixed for tables
EVIDENCE_TYPES = [
    ("lighting_shadow_reflection", r"\b(?:light|lights|lighting|shadow|shadows|shadowing|reflection|reflections|reflect|highlights?|overexposed|underexposed|brightness|contrast|tone|tint|sunlight|backlight|glare|illumination)\b|光照|光线|光影|阴影|反光|反射|高光|曝光|亮度|对比度|色调|逆光|眩光|照明"),
    ("edge_contour_blending", r"\b(?:edges?|boundar(?:y|ies)|contours?|outlines?|blend(?:ing|ed)?|seams?|transitions?|halos?|jagged|cutout|paste|splice|stitch(?:ing)?)\b|边缘|轮廓|边界|融合|过渡|接缝|光晕|锯齿|拼接|粘贴|剪贴"),
    ("texture_noise_compression_clarity", r"\b(?:textures?|noise|noisy|compression|compressed|jpeg|artifacts?|blur(?:ry|red|ring)?|sharp(?:ness)?|clarity|pixelat(?:ed|ion)|smooth(?:ness|ed)?|grain(?:y)?|resolution|oversharpen(?:ed|ing)?)\b|纹理|噪点|噪声|压缩|伪影|模糊|清晰|像素化|平滑|过度平滑|颗粒|分辨率|锐化"),
    ("geometry_perspective_proportion_spatial", r"\b(?:geometry|geometric|perspective|proportions?|scale|symmetr(?:y|ical)?|align(?:ed|ment)?|orientation|position(?:ed|ing)?|angle|vanishing|spatial|placement|shape)\b|几何|透视|比例|对称|对齐|方向|位置|角度|消失点|空间关系|摆放|形状"),
    ("human_face_anatomy", r"\b(?:faces?|facial|skin|hair|hairstyle|hairline|eyebrows?|eyes?|mouth|teeth|lip|lips|ears?|nose|hands?|fingers?|arms?|legs?|anatomy|anatomical|limbs?|body proportions?|pose|expression|muscles?)\b|面部|人脸|皮肤|头发|发际线|眉毛|眼睛|眼神|嘴|嘴唇|牙齿|耳朵|鼻子|手|手指|手臂|腿|人体|解剖|肢体|姿态|表情|肌肉"),
    ("text_document_layout_semantics", r"\b(?:text|texts|letter|letters|characters?|fonts?|typography|layout|paragraph|form|forms?|field|fields?|signature|logo|watermark|header|margin|spacing|spelling|grammar|semantic(?:s)?|document)\b|文字|文本|字符|字体|排版|版面|段落|表单|字段|签名|标志|水印|标题|页边距|间距|拼写|语法|语义|文档"),
    ("scene_logic_object_relation", r"\b(?:scene logic|physics|physical laws?|gravity|floating|unsupported|grounded|perspective relation|object relation|object interaction|occlusion|context|logical|placement|relative position|in front of|behind|next to|between|consistent with the scene)\b|场景逻辑|物理|重力|悬浮|支撑|物体关系|遮挡|上下文|逻辑|前后关系|空间关系|比例关系|位置关系|场景一致"),
    ("expert_measurement_forensic_evidence", r"\b(?:probe|trufor|pim|expert|experts?|score|scores|response|responses|reliability|candidate|candidates?|mask|masks?|heatmap|heat map|measurement|measured|detector|detection result|evidence)\b|专家|检测结果|检测工具|分数|得分|响应|可靠性|候选|掩码|热图|测量|检测器|证据|PROBE|TruFor|PIM"),
]
EVIDENCE_COMPILED = [(name, _rx(pat)) for name, pat in EVIDENCE_TYPES]
LIGHT_RX = _rx(EVIDENCE_TYPES[0][1])

# Anomaly/negative/conditional cues
ANOMALY_RX = _rx(
    r"\b(?:tamper(?:ed|ing)?|manipulat(?:ed|ion|ing)?|edited|editing|edit|modified|modification|forged|forgery|altered|alteration|"
    r"splic(?:ed|ing)|copy[- ]?move|inpaint(?:ed|ing)?|composit(?:ed|ing)|generated|synthetic|artificial|deepfake|"
    r"inconsistent|inconsistency|inconsistencies|unnatural|unrealistic|artifact|artifacts|anomal(?:y|ies|ous)|"
    r"mismatch(?:ed|es)?|does not match|do not match|not consistent|differs?|discrepan(?:cy|cies)|distort(?:ed|ion)|"
    r"fabricated|wrong|incorrect|floating|over[- ]?smooth(?:ed)?|oversaturat(?:ed|ion)|"
    r"not real|not a real|pixelat(?:ed|ion)|blend(?:ing)? issue|rigid|misaligned)\b|"
    r"blurr?(?:y|ed)\s+(?:edges?|hair(?:line)?|texture|face|boundar(?:y|ies)|region|area|detail|text)\b|"
    r"篡改|伪造|造假|编辑痕迹|修改痕迹|编辑过|被编辑|被修改|经过编辑|经过修改|经局部修改|重绘|合成|拼接|粘贴|复制移动|局部填充|"
    r"人工编辑|人为修改|(?:存在|有|发现|支持|确认|显示|表明|检测到|判定|认定|证实|属于)[^。；，,]{0,10}(?:局部编辑|局部篡改|局部修改|局部重绘|编辑行为)|"
    r"异常(?!分数|响应|检测|热图|图|值|信号|指标|程度|定位)|不一致|不自然|不协调|不合理|不符|失真|畸变|伪影|破绽|错位|变形|色差|过于平滑|过度平滑|过饱和|漂移|不匹配|可疑"
)
ANOMALY_STRONG_RX = _rx(
    r"\b(?:tamper(?:ed|ing)?|manipulat(?:ed|ion|ing)?|edited|editing|modified|forged|altered|splic(?:ed|ing)|copy[- ]?move|inpaint(?:ed|ing)?|composited|generated|synthetic|artificial|deepfake|inconsistent|unnatural|unrealistic|artifact|anomalous|mismatch|not consistent|discrepancy|distortion|fake)\b|"
    r"篡改|伪造|编辑痕迹|编辑过|被修改|修改痕迹|重绘|合成|拼接|粘贴|局部编辑|人工编辑|人为修改|异常|不一致|不自然|不协调|不合理|不符|失真|畸变|伪影|破绽|错位|变形"
)
NEGATION_RX = _rx(
    r"\b(?:no|without|not|never|nothing|none|neither|nor|absence\s+of|lack(?:s|ing)?(?:\s+of)?|free\s+(?:from|of)|does\s+not|do\s+not|did\s+not|cannot|can't|isn't|aren't|wasn't|weren't|doesn't|didn't)\b[^.;\n]{0,90}?"
    r"\b(?:tamper(?:ed|ing)?|manipulat(?:ed|ion|ing)?|edited|editing|edit|modify|modification|altered|alteration|forgery|artifacts?|anomal(?:y|ies|ous)|unnatural|unrealistic|inconsistent|inconsisten(?:cy|cies)|discrepanc(?:y|ies)|mismatch|distort(?:ed|ion)|blurr?(?:y|ed)?|synthetic|artificial|fake|real|compositing|composite|clipping)\b|"
    r"\b(?:is|are|was|were|has|have)\s+not\s+(?:been\s+)?(?:tampered|manipulated|edited|modified|forged|altered|synthetic|fake|real|artificial)\b|"
    r"\b(?:appears?|seems?)\s+not\s+to\s+have\s+been\s+(?:tampered|manipulated|edited|modified)\b|"
    r"\bnothing\s+(?:has\s+been|was|is)\s+(?:tampered|manipulated|modified|edited)\b|"
    r"未发现|未见|未调用|未被调用|未测量|未被测量|未检测到|未观察到|未达到|未显示|未提供|未使用|未执行|未出现|未返回|未形成|"
    r"没有发现|没有明显|没有编辑|没有篡改|没有修改|没有异常|没有证据|没有痕迹|"
    r"无异常|无明显异常|无任何异常|无编辑|无篡改|无修改|无痕迹|无证据|无实际|无结构异常|无视觉异常|无内容异常|无可见异常|"
    r"无明显(?:视觉|可见)?(?:异常|编辑|篡改|修改|痕迹|差异|问题|不协调)|无明显[^。；，,]{0,14}(?:痕迹|迹象)|"
    r"无(?:内容|任何|具体|可见|明显|明确)?(?:视觉)?(?:编辑|篡改|修改|异常|痕迹|证据)|"
    r"无(?:编辑|篡改|修改|异常|痕迹|证据)|不存在[^。；，,]{0,10}(?:异常|编辑|篡改|修改|痕迹|证据)|"
    r"不构成[^。；，,]{0,8}(?:编辑|篡改|修改)|不足以[^。；，,]{0,14}(?:编辑|篡改|修改|支持|确认)|"
    r"不支持[^。；，,]{0,8}(?:编辑|篡改|修改)|无法确认[^。；，,]{0,12}(?:编辑|篡改|修改|是否)|"
    r"不能(?:作为|视为|构成|支持|确认|说明|证明|识别|提供)|无法(?:被)?(?:单独)?(?:解释|认定|视为|作为|构成|提供|支持)[^。；，,]{0,10}|"
    r"无法[^。；，,]{0,8}确认[^。；，,]{0,8}(?:编辑|篡改|修改|异常)|难以[^。；，,]{0,8}(?:确认|判断)|不等于|"
    r"未被[^。；，,]{0,12}(?:支持|证实|确认|检测到|测量)|"
    r"无任何[^。；，,]{0,10}(?:异常|编辑|篡改|修改|痕迹|证据)|"
    r"难以判断|无法判断|不确定|不明确|并非|而非|不是|而不是|不属于|不含|缺乏|缺少|未能|"
    r"未发现[^。；，,]{0,20}(?:编辑|篡改|修改|异常|痕迹|证据)|"
    r"未见[^。；，,]{0,12}(?:异常|编辑|篡改|修改|痕迹)|"
    r"排除|排除了|尚未发现|尚未确认"
)
HYPOTHETICAL_RX = _rx(
    r"\b(?:if|would|could|might|may|possibly|possible|perhaps|probably|likely|unlikely|seems?|appears?|"
    r"uncertain|unclear|hypothetical|cannot confirm|can't confirm|unable to confirm|not sure|suspect(?:ed)?)\b|"
    r"可能|或许|也许|似乎|疑似|推测|若|如果|假设|是否|无法确认|无法判断|难以判断|不确定|尚不确定"
)
EXCLUDED_RX = _rx(
    r"\b(?:rather than|instead of|not because|excluded|exclude|rule out|ruled out|not due to|natural explanation|explained by|consistent with natural|due to natural|compression artifact rather|natural background|natural texture|natural structure)\b|"
    r"而非|而不是|不是|并非|排除|排除了|不构成|不足以|合理解释|自然结构解释|自然背景|自然纹理|自然光照|属于自然|可解释为自然|合理解释为自然|无具体结构|自然原因|不是由|并非由"
)
DESCRIPTIVE_RX = _rx(
    r"\b(?:shows?|depicts?|contains?|features?|displays?|visible|image of|photo of|picture of|portrays?|foreground|background|scene|setting)\b|"
    r"展示|显示|呈现|画面|图中|可见|主体是|背景是|前景是|照片展示|这是一张"
)

# Direction terms (ordered compounds before unary). Each maps to grid region cells.
DIRECTION_TERMS = [
    ("upper_left", r"\b(?:upper|top)[\s-]+left\b|\bleft[\s-]+(?:upper|top)\b|左上角|左上|左上方|左上侧"),
    ("upper_right", r"\b(?:upper|top)[\s-]+right\b|\bright[\s-]+(?:upper|top)\b|右上角|右上|右上方|右上侧"),
    ("lower_left", r"\b(?:lower|bottom)[\s-]+left\b|\bleft[\s-]+(?:lower|bottom)\b|左下角|左下|左下方|左下侧"),
    ("lower_right", r"\b(?:lower|bottom)[\s-]+right\b|\bright[\s-]+(?:lower|bottom)\b|右下角|右下|右下方|右下侧"),
    ("top_center", r"\b(?:top|upper)[\s-]+(?:center|middle)\b|\b(?:center|middle)[\s-]+(?:top|upper)\b|中上|上部中央|上方中央|顶部中央|上中央|画面中上"),
    ("bottom_center", r"\b(?:bottom|lower)[\s-]+(?:center|middle)\b|\b(?:center|middle)[\s-]+(?:bottom|lower)\b|中下|下部中央|下方中央|底部中央|下中央|画面中下"),
    ("left_center", r"\b(?:middle|center)[\s-]+left\b|\bleft[\s-]+(?:center|middle)\b|左中|中部偏左|左侧中部|左中部|中间偏左|中央偏左"),
    ("right_center", r"\b(?:middle|center)[\s-]+right\b|\bright[\s-]+(?:center|middle)\b|右中|中部偏右|右侧中部|右中部|中间偏右|中央偏右|中部右侧|中右侧"),
    ("center", r"\bcenter(?:ed|al)?\b|\bcentral\b|\bmiddle\s+(?:of\s+)?(?:the\s+)?(?:image|picture|photo|frame)\b|中央|中心|中部(?!偏[左右])|中间|正中"),
    ("left", r"\bleft\b|左侧|左边|左方|左部|左半边|左半部"),
    ("right", r"\bright\b|右侧|右边|右方|右部|右半边|右半部"),
    ("top", r"\b(?:top|upper)\b|上方|上部|顶部|上边|上侧|上部分|上半部|上半|顶边"),
    ("bottom", r"\b(?:bottom|lower)\b|下方|下部|底部|下边|下侧|下部分|下半部|下半|底边"),
    ("foreground", r"\bforeground\b|前景"),
    ("background", r"\bbackground\b|背景"),
]
DIRECTION_COMPILED = [(name, _rx(pat)) for name, pat in DIRECTION_TERMS]
MAPPED_DIRECTIONS = {n for n, _ in DIRECTION_TERMS if n not in ("foreground", "background")}
OPPOSITE_PAIRS = {("left", "right"), ("top", "bottom"), ("upper_left", "lower_right"),
                  ("upper_right", "lower_left"), ("left_center", "right_center"),
                  ("top_center", "bottom_center")}
# unary/pair region masks on GRID x GRID
_YY, _XX = np.mgrid[0:GRID, 0:GRID]
_X = (_XX + 0.5) / GRID
_Y = (_YY + 0.5) / GRID


def direction_grid_for_term(term):
    if term == "left": return _X < 0.5
    if term == "right": return _X >= 0.5
    if term == "top": return _Y < 0.5
    if term == "bottom": return _Y >= 0.5
    if term == "center": return (_X >= 0.25) & (_X < 0.75) & (_Y >= 0.25) & (_Y < 0.75)
    if term == "upper_left": return (_X < 0.5) & (_Y < 0.5)
    if term == "upper_right": return (_X >= 0.5) & (_Y < 0.5)
    if term == "lower_left": return (_X < 0.5) & (_Y >= 0.5)
    if term == "lower_right": return (_X >= 0.5) & (_Y >= 0.5)
    if term == "top_center": return (_X >= 0.25) & (_X < 0.75) & (_Y < 0.5)
    if term == "bottom_center": return (_X >= 0.25) & (_X < 0.75) & (_Y >= 0.5)
    if term == "left_center": return (_X < 0.5) & (_Y >= 0.25) & (_Y < 0.75)
    if term == "right_center": return (_X >= 0.5) & (_Y >= 0.25) & (_Y < 0.75)
    return None


def extract_directions(text):
    """Return canonical direction terms + spans; compounds masked before unary."""
    t = text or ""
    found = []
    occupied = []

    def overlaps(a, b):
        return any(not (b <= x or a >= y) for x, y in occupied)

    for name, rx in DIRECTION_COMPILED:
        for m in rx.finditer(t):
            if name in MAPPED_DIRECTIONS and overlaps(m.start(), m.end()):
                continue
            found.append({"term": name, "text": m.group(0), "start": m.start(), "end": m.end()})
            occupied.append((m.start(), m.end()))
    # keep all unique terms; depth terms separate
    found.sort(key=lambda x: (x["start"], x["end"]))
    terms = []
    for x in found:
        if x["term"] not in terms:
            terms.append(x["term"])
    return terms, found


def direction_region(terms):
    """Build boolean allowed-region grid from direction terms.
    Returns dict {mapped_terms, depth_only, multi_region, spanning, conflict, grid}."""
    terms = list(dict.fromkeys(terms or []))
    mapped = [t for t in terms if t in MAPPED_DIRECTIONS]
    depth = [t for t in terms if t not in MAPPED_DIRECTIONS]
    out = {"terms": terms, "mapped_terms": mapped, "depth_terms": depth,
           "depth_only": bool(depth and not mapped), "multi_region": False,
           "spanning": False, "conflict": False, "grid": None}
    if not mapped:
        return out
    grids = [direction_grid_for_term(t) for t in mapped]
    grids = [g for g in grids if g is not None]
    if not grids:
        return out
    # opposite axis terms -> union (multi-region claim)
    opposite = False
    for a, b in OPPOSITE_PAIRS:
        if a in mapped and b in mapped:
            opposite = True; break
    # explicit "center + side" or multiple corners -> union/spanning
    spanning = bool(len(mapped) > 1 and ("center" in mapped or len(mapped) > 2 or
                    any(t.endswith("_center") for t in mapped)))
    if opposite or spanning:
        g = np.zeros_like(grids[0])
        for x in grids:
            g = g | x
        out["grid"] = g
        out["multi_region"] = opposite
        out["spanning"] = spanning and not opposite
    else:
        g = grids[0].copy()
        for x in grids[1:]:
            g &= x
        if not g.any():
            # incompatible constraints: union fallback with caution
            g = np.zeros_like(grids[0])
            for x in grids:
                g = g | x
            out["conflict"] = True
            out["multi_region"] = True
        out["grid"] = g
    return out


# ---------------------------------------------------------------------------
# Template stripping and raw/de-templated text accessors
# ---------------------------------------------------------------------------
_I_LABEL_RX = _rx(r"^\s*(?:this\s+is\s+(?:a|an)\s+)?(?:fake|real)\s+image\s*[\.\!:]?\s*")
_I_BOILER_SENT_RX = _rx(
    r"the image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created(?:,\s*despite the absence of obvious artifacts or direct signs of composition)?\.?"
)
_I_REAL_BOILER_RX = _rx(
    r"the image (?:exhibits|shows) (?:underlying )?(?:characteristic )?inconsistencies?[^.]*artificially created[^.]*\.?"
)
_J_HEADER_RXS = [
    _rx(r"\b\d*\.?\s*whether\s+the\s+(?:picture|image)\s+has\s+been\s+tampered\s+with\s*/?\s*description\s+of\s+the\s+tampered\s+(?:area|region)\s*:?\s*"),
    _rx(r"\b\d*\.?\s*judgment\s+basis\s*:?\s*"),
    _rx(r"\bdescription\s+of\s+the\s+tampered\s+(?:area|region)\s*:\s*"),
]
_J_STOCK_RXS = [
    _rx(r"\bthe\s+(?:picture|image|photo)\s+(?:has|have|is|was)\s+(?:not\s+)?(?:been\s+)?tampered(?:\s+with)?\s*[\.\;]?"),
    _rx(r"\bthe\s+(?:picture|image|photo)\s+(?:has|have|is|was)\s+not\s+been\s+(?:manipulated|modified|edited|forged|altered)\s*[\.\;]?"),
    _rx(r"\b(?:it|this)\s+(?:appears?|seems?)\s+to\s+be\s+(?:a|an)?\s*(?:real|genuine|authentic|unaltered|unmodified|unedited)?\s*(?:photograph|photo|picture|image|capture|direct capture)?\s*(?:taken\s+directly\s+)?(?:from|by|with)?\s*(?:the\s+|a\s+)?camera\s*\.?"),
    _rx(r"\bthere\s+are\s+no\s+(?:obvious|visible|evident)?\s*signs?\s+of\s+(?:tampering|manipulation|editing|alteration)\s*[\.\;]?"),
]
_ID_RX = _rx(r"\bE-[0-9a-fA-F]{6,}\b|\bc\d+\b|\[\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\]")
_NUM_RX = _rx(r"(?<![A-Za-z0-9])[-+]?\d+(?:\.\d+)?%?")


def strip_template(text, group):
    t = norm_basic(text)
    if not t:
        return ""
    if group == "I":
        t = re.sub(r"[Ъё]", "", t)
        # remove repeated leading label sentences anywhere before content
        t = re.sub(r"(?i)(?:^|(?<=[\.\!\?。])\s*)this\s+is\s+(?:a|an)\s+(?:fake|real)\s+image\s*[\.\!:]?", " ", t)
        t = _I_BOILER_SENT_RX.sub(" ", t)
        t = _I_REAL_BOILER_RX.sub(" ", t)
        t = re.sub(r"(?i)despite the absence of obvious artifacts or direct signs of composition", " ", t)
        t = re.sub(r"\s+", " ", t).strip(" .;:()")
    elif group == "J":
        for rx in _J_HEADER_RXS:
            t = rx.sub(" ", t)
        for rx in _J_STOCK_RXS:
            t = rx.sub(" ", t)
        # bullets / line breaks to sentence separators
        t = re.sub(r"\s*[-–•]\s+", " ", t)
        t = re.sub(r"\s+", " ", t).strip(" .;:")
    elif group == "G":
        # G synthesis is free text; standardize only tool/field artifacts and
        # report-style labels for template comparison (kept substantive prose).
        t = re.sub(r"专家检测(?:结果)?显示[，,:：]?\s*", "", t)
        t = re.sub(r"综合来看[，,:：]?\s*", "", t)
        t = re.sub(r"\s+", " ", t).strip()
    else:
        t = re.sub(r"\s+", " ", t).strip()
    return t


def detemplated_normal_form(text, group):
    t = strip_template(text, group)
    t = _ID_RX.sub(" ID ", t)
    t = _NUM_RX.sub(" # ", t)
    t = normalize_dup(t, digits=True)
    # drop placeholder-only residue markers
    t = re.sub(r"\b(?:id|#)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def primary_text(rec, group):
    if not rec:
        return ""
    if group == "G":
        return rec.get("synthesis") or ""
    if group == "I":
        return rec.get("response_official") or rec.get("generated_text") or rec.get("full_decode") or ""
    if group == "J":
        return rec.get("raw_output") or ""
    return ""


# ---------------------------------------------------------------------------
# Verdict / judgment parsing
# ---------------------------------------------------------------------------
def parse_explicit_judgment(text, group, rec=None):
    """Parse explicit final verdict in the explanation text itself.
    Returns dict stated_overall_label, explicit_overall_judgment, rule."""
    t = norm_basic(text)
    out = {"stated_overall_label": None, "explicit_overall_judgment": False, "rule": None}
    if not t:
        return out
    if group == "I":
        m = re.search(r"(?i)\bthis\s+is\s+(?:a|an)\s+(fake|real)\s+image\b", t)
        if m:
            out["stated_overall_label"] = "Fake" if m.group(1).lower() == "fake" else "Real"
            out["explicit_overall_judgment"] = True
            out["rule"] = "fakevlm_label_sentence"
        elif rec and rec.get("official_label"):
            out["stated_overall_label"] = rec.get("official_label")
            out["explicit_overall_judgment"] = True
            out["rule"] = "fakevlm_official_label_record"
        return out
    if group == "J":
        if rec:
            p = rec.get("parsed") or {}
            lab = p.get("unified_overall")
            if lab in ("Real", "Fake"):
                out["stated_overall_label"] = lab
                out["explicit_overall_judgment"] = True
                out["rule"] = p.get("parse_rule") or "j_parser_ok"
            else:
                out["stated_overall_label"] = lab or "Unparseable"
        return out
    # G: parse synthesis explicitly; context-aware against local-only phrases
    if group == "G":
        # keep full sentences (do not contrast-split: "虽然..., 但..." context matters)
        raw_sents = [x.strip() for x in re.split(r"[。！？!?;\n]+", t) if x.strip()]
        if not raw_sents:
            raw_sents = [t]
        fake_strong = [
            r"(?:总体|整体|整图|最终|综合|综上|图像整体|整张图|该图|这张图|此图|该图像)[^。；\n，,]{0,40}?(?:判断|结论|判定|裁决|定性|归为|判为|认定|视为)[^。；\n，,]{0,18}?(?:仍|仍然|依然|也|最终)?(?:为|是|:|：)?\s*[“\"「]?(?:假|Fake|伪造)",
            r"(?:总体|整体|最终|综合|综上)(?:判断|结论|判定|裁决)?(?:为|是|:|：)?\s*[“\"「]?(?:假|Fake)",
            r"判断(?:图像|图片|整图)?(?:总体|整体)?为假|判定为假|结论为假|总体为假|整体为假|最终判定[^。；\n，,]{0,8}?假|总体判假|判为假",
            r"(?:支持|构成|得出|作为)[^。；\n，,]{0,18}?[“\"「]?假[”\"」]?(?:的)?(?:总体|整体)?(?:判断|结论|依据)",
            r"整图(?:非|并非|不是)真实拍摄|非真实拍摄|不是真实拍摄",
            r"(?:支持|足够|足以|可以)[^。；\n，,]{0,15}(?:被)?(?:判定|判断|认定)[^。；\n，,]{0,6}[“\"「]?假",
            r"(?:整图|整张图|图像|整体)[^。；\n，,]{0,8}?(?:被)?判定为[^。；\n，,]{0,6}?(?:AI生成|由AI生成|合成|假)",
            r"(?:整图|整张图|整体|图像)(?:AI生成|由AI生成|合成)(?:倾向|嫌疑|特征)?(?:明确|明显|极高|强烈)",
        ]
        real_strong = [
            r"(?:总体|整体|整图|最终|综合|综上|图像整体|整张图|该图|这张图|此图|该图像|图像)[^。；\n，,]{0,40}?(?:判断|结论|判定|裁决|定性|归为|判为|认定|视为)[^。；\n，,]{0,18}?(?:仍|仍然|依然|也|最终)?(?:为|是|:|：)?\s*[“\"「]?(?:真实|真|Real)",
            r"(?:总体|整体|最终|综合|综上)(?:判断|结论|判定|裁决)?(?:仍|仍然|依然|也|最终)?(?:为|是|:|：)?\s*[“\"「]?(?:真实|真|Real)",
            r"判定为真实|判断为真实|结论为真实|总体为真实|整体为真实|总体判断为真实|整体判断为真实|图像整体真实|整体倾向(?:于)?真实|倾向(?:于)?真实拍摄|更可能(?:为|是)(?:真实拍摄|原始拍摄|真实照片)|应是真实拍摄|应视为真实拍摄|视为真实拍摄|认定为真实拍摄|判断为真实拍摄|视为真实图像",
            r"(?:证据|检测结果)?(?:支持|表明|说明|确认)(?:其|该图|图像|图片)?(?:为|是)\s*[“\"「]?(?:真实拍摄|真实照片|真实图像|真实)",
            r"(?:图像|图片|整图)(?:整体)?(?:真实性|自然度)(?:高|较高)|真实性把握程度(?:高|较高)|符合真实拍摄(?:的)?特征|符合自然拍摄(?:的)?特征|(?:更)?接近真实拍摄(?:的)?(?:原始状态|原始画面)?",
            r"当前判断为[“\"「]?(?:真实|真)|判断该图像为真实|判定该图像为真实",
            r"支持[“\"「]?真实[”\"」]?(?:的)?总体判断|当前[“\"「]?真实[”\"」]?(?:的)?总体判断|总体判断[^。；，,]{0,8}真实",
        ]
        unc_strong = [
            r"(?:总体|整体|最终|综合|综上)(?:判断|结论|判定|状态)?(?:为|是|:|：)?\s*[“\"「]?(?:尚不确定|不确定|无法确认|无法判断)",
            r"(?:总体|整体)(?:真实性|真伪)[^。；\n]{0,12}?(?:尚不确定|不确定|无法确认|存疑|仍无法确认)",
            r"(?:当前|目前|近期|仍)?[^。；\n]{0,8}(?:无法确认|无法确定|无法判断)(?:其|图像|整图)?(?:总体)?(?:真实性|真伪|是否真实)",
            r"总体(?:判断)?仍?为?尚不确定|总体判断仍为[“\"「]?尚不确定",
            r"(?:总体|整体)判断仍为?[“\"「]?(?:尚不确定|不确定)",
            r"(?:当前)?(?:图像|图片)?的?总体真实性尚不确定|总体真实性(?:仍|仍为)?(?:尚不确定|不确定)",
            r"整体真实性仍存[^。；]{0,8}(?:不确定|存疑)",
        ]
        def _reject_sentence(sent, lab):
            if lab == "Real":
                if re.search(r"(?:而非|并非|不是)\s*(?:原始拍摄|真实拍摄|真实照片|真实图像)", sent):
                    return True
                if re.search(r"真实性存疑|真实性尚不确定|无法确认其总体真实性|无法确定其总体真实性|"
                             r"缺乏[^。；]{0,20}(?:真实拍摄|真实图像|真实照片)|"
                             r"不(?:支持|能证明|足以证明)[^。；]{0,12}真实|是否(?:为)?真实", sent):
                    return True
            return False
        cands = []
        for si, sent in enumerate(raw_sents):
            for pats, lab, strength in ((fake_strong, "Fake", 2), (real_strong, "Real", 2), (unc_strong, "Uncertain", 2)):
                for pi, pat in enumerate(pats):
                    for m in re.finditer(pat, sent):
                        if _reject_sentence(sent, lab):
                            continue
                        matched = m.group(0)
                        pre_full = sent[:m.start()]
                        pre = sent[max(0, m.start() - 16):m.start()]
                        pre_clause = re.split(r"[，,；;]", pre_full)[-1]
                        if lab in ("Fake", "Real") and re.search(r"(?:未|没有|无|不|并非|而非|不支持|不足以|无法|不能|缺乏)[^。；，,]{0,6}$", pre_clause):
                            continue
                        if lab == "Real" and re.search(r"是否$|是否为$", pre_clause):
                            continue
                        if lab in ("Fake", "Real"):
                            # reject negated label inside the matched span (e.g. 无法被认定为真实, 未被判定为假)
                            idx = -1
                            if lab == "Real":
                                for tok in ("真实", "真", "Real"):
                                    idx = max(idx, matched.rfind(tok))
                            else:
                                for tok in ("假", "Fake", "伪造"):
                                    idx = max(idx, matched.rfind(tok))
                            mpre = matched[:idx] if idx > 0 else matched
                            if re.search(r"(?:无法|不能|未|不|缺乏|不足|非|没有)[^。；，,]{0,8}$", mpre):
                                continue
                        if re.search(r"局部", pre_clause) and not re.match(r"(?:总体|整体|整图|整张图|图像整体|最终|综合|综上)", matched):
                            if not re.search(r"总体|整体|整图|整张图|图像整体|最终|综合|综上", pre_clause):
                                continue
                        mstr = str(strength)
                        if lab == "Real" and not re.search(r"总体|整体|最终|综合|结论|判定|判断为|认定为|视为|判为", matched):
                            strength_eff = 1
                        elif lab == "Uncertain" and re.search(r"存疑$", matched) and not re.search(r"不确定|无法确认|无法判断|无法确定", matched):
                            strength_eff = 1
                        else:
                            strength_eff = strength
                        cands.append({"si": si, "pos": m.start(), "label": lab, "strength": strength_eff,
                                      "matched": matched[:90], "text": sent, "pat_idx": pi})
        if cands:
            # priority: strong candidates; within them latest sentence/position.
            # An explicit overall-real/fake statement beats broad weak phrases.
            pick = sorted(cands, key=lambda c: (c["strength"], c["si"], c["pos"]))[-1]
            out.update({"stated_overall_label": pick["label"],
                        "explicit_overall_judgment": True,
                        "rule": "g_synthesis_explicit_overall",
                        "matched_text": pick["matched"]})
            return out
        # weak fallback: explicit short "图像为假/真实" etc (guard negation)
        m = re.search(r"(?:图像|图片|整图|它)(?:更可能|很可能|应|可)?(?:为|是|视为|认定为)\s*[“\"「]?(假|真实|真|Fake|Real)", t)
        if m:
            pre = t[max(0, m.start() - 12):m.start()]
            if not re.search(r"(?:未|不|非|并非|而非|无法|不能|是否|缺乏|不足)", pre):
                g1 = m.group(1)
                out.update({"stated_overall_label": "Fake" if g1 in ("假", "Fake") else "Real",
                            "explicit_overall_judgment": True, "rule": "g_fallback_short"})
                return out
    return out


def parse_local_judgment(text, group):
    """Approximate explicit local-tamper statement in explanation text."""
    t = norm_basic(text)
    if not t:
        return None
    if group == "J":
        # DTE has paired local statement: "tampered with" positive, "not tampered" negative
        if re.search(r"(?i)\b(?:picture|image|photo)\s+(?:has|is)\s+not\s+(?:been\s+)?tampered|appears?\s+not\s+to\s+have\s+been\s+tampered|no\s+(?:obvious|visible|evident)?\s*signs?\s+of\s+tampering|genuine\s+photograph", t):
            return "Not tampered"
        if re.search(r"(?i)\b(?:picture|image|photo)\s+(?:has|is)\s+(?:been\s+)?tampered|tampered\s+(?:area|region)|\b(?:picture|image|photo)\s+has\s+been\s+tampered", t):
            return "Tampered"
        return None
    if group == "I":
        return None
    # G
    if re.search(r"(?:存在|有|发现|支持|确认)(?:明确)?局部(?:编辑|篡改|修改)|存在局部编辑|支持存在局部编辑|存在局部篡改", t):
        if not re.search(r"(?:未|没有|无|不|无法|尚不|不足以)[^。；]{0,12}(?:明确)?局部(?:编辑|篡改|修改)", t):
            return "Tampered"
    if re.search(r"局部(?:编辑)?状态[^。；]{0,8}(?:Not tampered|未篡改|未发现)|局部(?:未|没有|无)(?:发现|存在)(?:足以支持|支持)?(?:局部)?(?:编辑|篡改)|局部编辑证据不足|未发现(?:足以支持)?局部(?:编辑|篡改)", t):
        return "Not tampered"
    if re.search(r"局部[^。；]{0,10}(?:尚不确定|不确定|无法确认|无法判断)", t):
        return "Uncertain"
    return None


# ---------------------------------------------------------------------------
# Sentence/segment splitting and mention extraction
# ---------------------------------------------------------------------------
_SENT_SPLIT = re.compile(r"(?<=[。！？!?；;])\s*|\n+|\s*[-–•]\s+|(?<=\.)\s+(?=[A-Z“\"'\(\[一-龥])")
_CONTRAST_SPLIT = re.compile(r"(?i)(?=\b(?:however|but|although|except(?:\s+that)?)\b|(?<!不)然而|但是|不过|(?<!不)但(?![是]))")


def split_sentences(text):
    t = norm_basic(text)
    if not t:
        return []
    raw = _SENT_SPLIT.split(t)
    out = []
    for s in raw:
        s = s.strip()
        if s:
            out.append(s)
    return out


def split_segments(text):
    return split_sentences(text)


def extract_objects(text):
    found = []
    occupied = []
    for term, cat, dom, rx in OBJECT_COMPILED:
        for m in rx.finditer(text or ""):
            # avoid substring matches inside an already matched longer term
            if any(not (m.end() <= a or m.start() >= b) for a, b in occupied):
                # still allow distinct terms in different phrase; only suppress exact overlap
                if any(m.start() == a and m.end() <= b for a, b in occupied):
                    continue
            found.append({"term": term, "category": cat, "domain": dom,
                          "text": m.group(0), "start": m.start(), "end": m.end()})
            occupied.append((m.start(), m.end()))
    found.sort(key=lambda x: (x["start"], x["end"]))
    # dedupe canonical terms preserving earliest
    seen = set(); out = []
    for f in found:
        key = (f["term"], f["text"].lower())
        if key in seen:
            continue
        seen.add(key); out.append(f)
    return out


def extract_evidence_types(text):
    found = []
    for name, rx in EVIDENCE_COMPILED:
        ms = [m.group(0) for m in rx.finditer(text or "")]
        if ms:
            found.append({"type": name, "n": len(ms), "terms": list(dict.fromkeys(ms))[:8]})
    return found


def extract_anomaly_terms(text):
    return list(dict.fromkeys(m.group(0) for m in ANOMALY_RX.finditer(text or "")))


def extract_numeric_claims(text):
    vals = []
    for m in _NUM_RX.finditer(text or ""):
        s = m.group(0)
        if s.endswith("%"):
            try:
                v = float(s[:-1]) / 100.0
                vals.append({"raw": s, "value": round(v, 6), "percent": True, "start": m.start()})
            except Exception:
                pass
        else:
            try:
                vals.append({"raw": s, "value": float(s), "percent": False, "start": m.start()})
            except Exception:
                pass
    return vals


def analyze_segment(seg, field="primary", sentence_index=0):
    """Extract one segment's modality, objects, directions, evidence types."""
    s = seg.strip()
    if not s:
        return None
    low = s.lower()
    obj = extract_objects(s)
    ev = extract_evidence_types(s)
    dirs, dir_matches = extract_directions(s)
    region = direction_region(dirs)
    anom = extract_anomaly_terms(s)
    has_anom = bool(anom)
    neg = bool(NEGATION_RX.search(s))
    # polarity-specific cues: "no signs of tampering" -> negated; "not smooth" -> negated abnormal quality
    # but phrases like "no natural structure can explain" are negation of explanation; treat negated
    hyp = bool(HYPOTHETICAL_RX.search(s))
    excl = bool(EXCLUDED_RX.search(s))
    desc = bool(DESCRIPTIVE_RX.search(s))
    has_expert = bool(re.search(r"(?i)\b(?:probe|trufor|pim)\b|专家|检测结果|检测工具", s))
    has_reason = bool(re.search(r"(?i)\bbecause\b|\bdue to\b|\bsince\b|\bas\s|\btherefore\b|\bthus\b|\bhence\b|\bindicat|\bsuggest|\bresult|\bevidence\b|因为|由于|因此|所以|依据|表明|显示|提示|说明|理由|基于|证据", s))
    # Modality decision
    # explicit affirmative defect/tamper if anomaly terms and not negated/hypothetical
    strong_affirm_ctx = bool(re.search(r"存在|检测到|发现|支持|确认|表明|显示|足以支持|证实|属于|"
                                     r"has been tampered|is tampered|are tampered|were edited|is fake|looks fake", s, re.I))
    # contrast-aware polarity: the final clause decides when it contains a clear negation/exclusion
    parts = re.split(r"(?i)(?:\bhowever\b|\bbut\b|然而|但是|不过|(?<!不)但(?![是]))", s)
    if len(parts) > 1:
        last = parts[-1]
        last_pos = re.search(r"(?:存在|检测到|发现|构成|判定|认定|证实)[^。；，,]{0,14}(?:局部编辑|编辑痕迹|篡改|修改|异常)|"
                             r"支持[^。；，,]{0,10}(?:局部编辑|编辑|篡改|修改)|"
                             r"(?:有|为|属于)(?:明显|明确|确凿)?(?:编辑|篡改|修改)(?:痕迹|证据)|"
                             r"局部编辑(?:的)?(?:证据|迹象|存在)", last, re.I)
        if (NEGATION_RX.search(last) or EXCLUDED_RX.search(last)) and not last_pos:
            neg = True
            excl = True
        elif neg and strong_affirm_ctx and not NEGATION_RX.search(last) and last_pos:
            neg = False
    affirmative = bool(has_anom and not neg and not hyp and (not excl or strong_affirm_ctx))
    if neg:
        modality = "negated_no_abnormal"
    elif affirmative:
        modality = "affirmative_abnormal"
    elif excl:
        modality = "excluded_or_non_edit"
    elif has_anom and hyp:
        modality = "uncertain_or_hypothetical"
    elif hyp:
        modality = "uncertain_statement"
    else:
        modality = "descriptive_only"
    mapped = region["mapped_terms"]
    local_context = bool(mapped or re.search(r"(?i)\blocal(?:ly)?\b|局部|区域|部分|area|region|part|corner|side", s))
    global_cue = bool(re.search(r"(?i)\b(?:whole|entire|overall)\s+(?:image|picture|photo)|整张|整体画面|全图|总体|整图", s))
    if mapped:
        scope = "local"
    elif local_context and not global_cue:
        scope = "local"
    elif global_cue:
        scope = "global"
    else:
        scope = "unspecified"
    _generic_synth = {"generated", "synthetic", "artificial", "合成", "deepfake"}
    defect_terms = [t for t in anom if str(t).lower() not in _generic_synth]
    has_local_defect_claim = bool(defect_terms)
    reliable_spatial = bool(modality == "affirmative_abnormal" and mapped and has_local_defect_claim and
                            not region["depth_only"] and not region["conflict"])
    obj_concrete = [o for o in obj if o["category"] != "attribute"]
    obj_terms = list(dict.fromkeys(o["term"] for o in obj_concrete))
    obj_domains = list(dict.fromkeys(o["domain"] for o in obj_concrete if o["domain"]))
    attribute_terms = list(dict.fromkeys(o["term"] for o in obj if o["category"] == "attribute"))
    ev_types = list(dict.fromkeys(e["type"] for e in ev))
    generic_only = bool(ev_types and not obj_terms and not mapped)
    return {
        "sentence": s, "sentence_index": sentence_index, "field": field,
        "modality": modality,
        "affirmative_abnormal": affirmative,
        "negated": neg, "hypothetical": hyp, "excluded": excl, "descriptive": desc,
        "has_anomaly_terms": has_anom, "anomaly_terms": anom[:10],
        "object_terms": obj_terms, "attribute_terms": attribute_terms, "objects": obj[:12],
        "object_categories": list(dict.fromkeys(o["category"] for o in obj_concrete)),
        "object_domains": obj_domains,
        "direction_terms": dirs, "direction_matches": dir_matches[:12],
        "mapped_directions": mapped, "depth_terms": region["depth_terms"],
        "direction_region": {k: region[k] for k in ("mapped_terms", "depth_terms", "depth_only",
                                                     "multi_region", "spanning", "conflict")},
        "evidence_types": ev_types, "evidence_matches": ev[:10],
        "generic_forensic_only": generic_only,
        "has_expert_mention": has_expert, "has_reason_cue": has_reason,
        "scope": scope, "local_context": local_context, "global_cue": global_cue,
        "reliable_spatial": reliable_spatial,
        "affirmative_local_abnormal": bool(modality == "affirmative_abnormal" and scope == "local" and has_local_defect_claim),
        "affirmative_global_abnormal": bool(modality == "affirmative_abnormal" and scope == "global"),
        "object_only_affirmative": bool(modality == "affirmative_abnormal" and scope == "local" and has_local_defect_claim and not mapped and bool(obj_terms)),
        "defect_terms": defect_terms,
        "negative_statement": bool(modality in ("negated_no_abnormal", "excluded_or_non_edit")),
    }


def analyze_text(text, field="primary"):
    """Extract all segments/mentions and aggregate explanation-quality features."""
    t = norm_basic(text)
    sents = split_sentences(t)
    segs = []
    for i, s in enumerate(sents):
        m = analyze_segment(s, field=field, sentence_index=i)
        if m:
            segs.append(m)
    # aggregate across segments
    obj_terms = list(dict.fromkeys(x for s in segs for x in s["object_terms"]))
    attribute_terms = list(dict.fromkeys(x for s in segs for x in s["attribute_terms"]))
    obj_domains = list(dict.fromkeys(x for s in segs for x in s["object_domains"]))
    ev_types = list(dict.fromkeys(x for s in segs for x in s["evidence_types"]))
    dirs = list(dict.fromkeys(x for s in segs for x in s["direction_terms"]))
    mapped_dirs = list(dict.fromkeys(x for s in segs for x in s["mapped_directions"]))
    anom_terms = list(dict.fromkeys(x for s in segs for x in s["anomaly_terms"]))
    aff = [s for s in segs if s["affirmative_abnormal"]]
    aff_local = [s for s in segs if s["affirmative_local_abnormal"]]
    aff_rel = [s for s in segs if s["reliable_spatial"]]
    aff_global = [s for s in segs if s["affirmative_global_abnormal"]]
    neg_stmts = [s for s in segs if s["negative_statement"]]
    uncertain = [s for s in segs if s["modality"] in ("uncertain_or_hypothetical", "uncertain_statement")]
    desc = [s for s in segs if s["modality"] == "descriptive_only"]
    ev_aff = list(dict.fromkeys(x for s in aff for x in s["evidence_types"]))
    generic_only_segs = [s for s in segs if s["generic_forensic_only"]]
    obj_loc_segs = [s for s in segs if s["object_terms"] and s["mapped_directions"]]
    obj_ev_segs = [s for s in segs if s["object_terms"] and s["evidence_types"]]
    light_terms = [s for s in segs if "lighting_shadow_reflection" in s["evidence_types"]]
    light_generic_segs = [s for s in light_terms if not s["object_terms"] and not s["mapped_directions"]]
    reason_cue = any(s["has_reason_cue"] for s in segs)
    expert_mention = any(s["has_expert_mention"] for s in segs)
    out = {
        "text_chars": len(t), "segments_n": len(segs),
        "object_terms": obj_terms, "attribute_terms": attribute_terms, "object_domains": obj_domains,
        "evidence_types": ev_types, "anomaly_affirmative_evidence_types": ev_aff,
        "direction_terms": dirs, "mapped_directions": mapped_dirs,
        "anomaly_terms": anom_terms,
        "affirmative_abnormal_segments_n": len(aff),
        "affirmative_local_abnormal_segments_n": len(aff_local),
        "reliable_spatial_mentions_n": len(aff_rel),
        "affirmative_global_abnormal_segments_n": len(aff_global),
        "negative_segments_n": len(neg_stmts),
        "uncertain_segments_n": len(uncertain),
        "descriptive_segments_n": len(desc),
        "generic_forensic_only_segments_n": len(generic_only_segs),
        "lighting_shadow_segments_n": len(light_terms),
        "lighting_shadow_generic_segments_n": len(light_generic_segs),
        "has_object_terms": bool(obj_terms),
        "has_specific_content": bool(obj_terms),
        "has_visual_evidence_type": any(t != "expert_measurement_forensic_evidence" for t in ev_types),
        "has_evidence_type": bool(ev_types),
        "has_basis_cue": bool(reason_cue or expert_mention or ev_types),
        "has_affirmative_abnormal": bool(aff),
        "has_reliable_spatial_affirmative": bool(aff_rel),
        "has_negative_statement": bool(neg_stmts),
        "has_uncertain_statement": bool(uncertain),
        "has_descriptive_only": bool(desc),
        "expert_mention": expert_mention,
        "generic_forensic_only": bool(ev_types and not obj_terms and not mapped_dirs),
        "object_and_location": bool(obj_loc_segs),
        "object_and_evidence": bool(obj_ev_segs),
        "object_and_location_segments_n": len(obj_loc_segs),
        "object_and_evidence_segments_n": len(obj_ev_segs),
        "segments": segs,
    }
    return out


def complete_explanation_profile(text, group, rec=None, extra_flags=None):
    """Compute completeness/specificity/template-related per-image fields."""
    analysis = analyze_text(text, field="primary")
    jud = parse_explicit_judgment(text, group, rec=rec)
    local_jud = parse_local_judgment(text, group)
    explicit_any = bool(jud.get("explicit_overall_judgment") or local_jud is not None or
                        re.search(r"尚不确定|无法确认|无法判断|不确定", norm_basic(text)))
    diag = text_diagnostics(text)
    det = detemplated_normal_form(text, group)
    stated = jud.get("stated_overall_label")
    explicit = bool(jud.get("explicit_overall_judgment"))
    # label-only / vague: dependent on stripped text + concrete features
    det_empty = len(det.replace(" ", "")) < 2
    core_chars = len(strip_template(text, group))
    obj = analysis["has_object_terms"]
    ev = analysis["has_evidence_type"]
    mapped = bool(analysis["mapped_directions"])
    aff = analysis["has_affirmative_abnormal"]
    neg = analysis["has_negative_statement"]
    reason = analysis["has_basis_cue"]
    # For negative/real explanations, allow a reasonable "no anomaly" explanation.
    negative_label = stated == "Real"
    if negative_label:
        negative_adequate = bool((neg or analysis["has_negative_statement"]) and
                                 (reason or obj or ev or core_chars >= 30)) or \
                            bool(not aff and explicit and core_chars >= 30)
        suspicious_item = negative_adequate
        anomaly_item = negative_adequate
    else:
        suspicious_item = bool(aff and (obj or mapped))
        negative_adequate = False
        anomaly_item = bool(aff and (analysis["anomaly_affirmative_evidence_types"] or analysis["anomaly_terms"]))
    basis_item = bool(reason or ev or analysis["expert_mention"])
    content_item = bool(obj)
    label_only = bool((det_empty or (not obj and not ev and not mapped and not aff and not neg and core_chars < 30)))
    # I boilerplate-only e.g. "This is fake. (The image exhibits...)" strips to empty/short
    label_only_strict = label_only
    boilerplate_only = False
    if group == "I":
        after_label = norm_basic(text)
        after_label = re.sub(r"(?i)(?:^|(?<=[\.\!\?。])\s*)this\s+is\s+(?:a|an)\s+(?:fake|real)\s+image\s*[\.\!:]?", " ", after_label)
        after_label = re.sub(r"[Ъё]", "", after_label).strip(" .;:()")
        label_only_strict = bool(len(after_label) < 8)
        if det_empty:
            label_only = True
            boilerplate_only = not label_only_strict
    vague_generic = bool(not label_only and not obj and not mapped and (ev or analysis["generic_forensic_only_segments_n"] > 0))
    # completeness tier
    if det_empty and not explicit:
        tier = "empty"
    elif label_only:
        tier = "label_only_or_boilerplate"
    elif vague_generic:
        tier = "generic_forensic_only"
    elif explicit and content_item and suspicious_item and anomaly_item and basis_item:
        tier = "complete_specific"
    elif explicit and (content_item or suspicious_item or basis_item):
        tier = "partial"
    else:
        tier = "weak_or_vague"
    # specificity tier
    obj_loc = bool(analysis.get("object_and_location"))
    if label_only or det_empty:
        spec = "label_only_or_boilerplate"
    elif obj and obj_loc and ev:
        spec = "specific_object_location_and_evidence"
    elif obj and ev:
        spec = "specific_object_and_evidence"
    elif obj and obj_loc:
        spec = "specific_object_and_location"
    elif obj:
        spec = "specific_object_only"
    elif mapped:
        spec = "location_only"
    elif ev:
        spec = "generic_forensic_only"
    else:
        spec = "vague_or_other"
    # generic lighting/shadow presence (whole text, clause level)
    light_any = analysis["lighting_shadow_segments_n"] > 0
    light_generic = analysis["lighting_shadow_generic_segments_n"] > 0
    out = {
        "explanation_available": bool(norm_basic(text)),
        "explicit_overall_judgment": explicit,
        "explicit_local_judgment": local_jud is not None,
        "explicit_any_judgment": explicit_any,
        "stated_local_label_proxy": local_jud,
        "stated_overall_label": stated,
        "judgment_rule": jud.get("rule"),
        "has_affirmative_abnormal": aff,
        "has_negative_statement": neg,
        "has_reliable_spatial_affirmative": bool(analysis["has_reliable_spatial_affirmative"]),
        "has_uncertain_statement": bool(analysis["has_uncertain_statement"]),
        "has_descriptive_only": bool(analysis["has_descriptive_only"]),
        "has_visual_evidence_type": bool(analysis["has_visual_evidence_type"]),
        "has_concrete_content": content_item,
        "has_suspicious_object_or_region": suspicious_item,
        "negative_explanation_adequate": negative_adequate,
        "has_anomaly_or_normality_description": anomaly_item,
        "has_basis_or_evidence": basis_item,
        "label_only_proxy": label_only,
        "label_only_strict_proxy": label_only_strict,
        "boilerplate_only_proxy": boilerplate_only,
        "vague_generic_only_proxy": vague_generic,
        "completeness_tier": tier,
        "specificity_tier": spec,
        "object_terms": analysis["object_terms"],
        "object_domains": analysis["object_domains"],
        "evidence_types": analysis["evidence_types"],
        "anomaly_affirmative_evidence_types": analysis["anomaly_affirmative_evidence_types"],
        "direction_terms": analysis["direction_terms"],
        "mapped_directions": analysis["mapped_directions"],
        "has_object_and_location": analysis["object_and_location"],
        "has_object_and_evidence": analysis["object_and_evidence"],
        "generic_forensic_only": analysis["generic_forensic_only"],
        "lighting_shadow_any": light_any,
        "lighting_shadow_generic_clause": light_generic,
        "segments_n": analysis["segments_n"],
        "affirmative_abnormal_segments_n": analysis["affirmative_abnormal_segments_n"],
        "affirmative_local_abnormal_segments_n": analysis["affirmative_local_abnormal_segments_n"],
        "reliable_spatial_mentions_n": analysis["reliable_spatial_mentions_n"],
        "affirmative_global_abnormal_segments_n": analysis["affirmative_global_abnormal_segments_n"],
        "negative_segments_n": analysis["negative_segments_n"],
        "uncertain_segments_n": analysis["uncertain_segments_n"],
        "descriptive_segments_n": analysis["descriptive_segments_n"],
        "expert_mention": analysis["expert_mention"],
        "has_anomaly_terms": bool(analysis["anomaly_terms"]),
        "anomaly_terms": analysis["anomaly_terms"],
        "detemplated_chars": len(det),
        "detemplated_empty": det_empty,
        "raw_chars": diag["chars"], "words_like": diag["words_like"],
        "abnormal_char_flag": diag["abnormal_char_flag"],
        "repetition_flag_text": diag["repetition_flag"],
        "detemplated_text": det,
        "segments": analysis["segments"],
    }
    if extra_flags:
        out.update(extra_flags)
    return out


# ---------------------------------------------------------------------------
# Spatial target grids & consistency evaluation
# ---------------------------------------------------------------------------
def _mask_to_grid(mask_path, grid=GRID):
    try:
        with Image.open(mask_path) as im:
            im = im.convert("L").resize((grid, grid), Image.Resampling.BILINEAR)
            arr = np.asarray(im) > 0
        return arr
    except Exception:
        return None


def _bbox_to_grid(bbox, grid=GRID):
    """bbox normalized 1000 [y0,x0,y1,x1] -> grid bool."""
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        return None
    try:
        y0, x0, y1, x1 = [float(v) for v in bbox]
    except Exception:
        return None
    if max(y0, x0, y1, x1) <= 1.5:  # already normalized 0..1
        y0, x0, y1, x1 = [v * 1000.0 for v in (y0, x0, y1, x1)]
    y0 = max(0, min(1000, min(y0, y1))); y1 = max(0, min(1000, max(y0, y1)))
    x0 = max(0, min(1000, min(x0, x1))); x1 = max(0, min(1000, max(x0, x1)))
    if y1 <= y0 or x1 <= x0:
        return None
    yy, xx = np.mgrid[0:grid, 0:grid]
    cy = (yy + 0.5) / grid * 1000.0
    cx = (xx + 0.5) / grid * 1000.0
    return (cy >= y0) & (cy <= y1) & (cx >= x0) & (cx <= x1)


def target_from_bboxes(bboxes):
    grids = []
    valid = []
    for b in bboxes or []:
        g = _bbox_to_grid(b)
        if g is not None and g.any():
            grids.append(g); valid.append(b)
    if not grids:
        return None, {"kind": "bbox_union", "n_regions": 0, "bboxes": []}
    union = np.zeros_like(grids[0])
    for g in grids:
        union |= g
    return union, {"kind": "bbox_union", "n_regions": len(grids), "bboxes": valid,
                   "area_fraction_grid": round(float(union.mean()), 4)}


def target_from_mask(mask_path, area_ratio=None, multi_region=None):
    g = _mask_to_grid(mask_path)
    if g is None or not g.any():
        return None, {"kind": "mask", "n_regions": 0, "area_fraction_grid": 0.0}
    return g, {"kind": "mask", "n_regions": 1, "area_fraction_grid": round(float(g.mean()), 4),
               "area_ratio_truth": area_ratio, "multi_region_truth": multi_region}


def region_bbox_summary(grid):
    if grid is None or not grid.any():
        return None
    ys, xs = np.where(grid)
    return {"y0": round(float(ys.min()) / GRID, 3), "x0": round(float(xs.min()) / GRID, 3),
            "y1": round(float(ys.max() + 1) / GRID, 3), "x1": round(float(xs.max() + 1) / GRID, 3),
            "grid_area_fraction": round(float(grid.mean()), 4)}


def eval_region_overlap(allowed_grid, target_grid, target_meta=None):
    if allowed_grid is None or target_grid is None:
        return {"status": "not_evaluable", "containment": None, "allowed_fill": None}
    tcount = int(target_grid.sum()); acount = int(allowed_grid.sum())
    if tcount == 0 or acount == 0:
        return {"status": "not_evaluable", "containment": None, "allowed_fill": None}
    inter = int((allowed_grid & target_grid).sum())
    containment = inter / tcount
    allowed_fill = inter / acount
    # target large / multi-region caution flag
    meta = target_meta or {}
    area_frac = meta.get("area_fraction_grid")
    caution = bool((isinstance(area_frac, (int, float)) and area_frac > 0.5) or meta.get("n_regions", 1) > 1
                   or meta.get("multi_region_truth"))
    if containment >= 0.6:
        status = "consistent"
    elif containment >= 0.2:
        status = "partial"
    else:
        status = "contradictory"
    return {"status": status, "containment": round(containment, 4),
            "allowed_fill": round(allowed_fill, 4),
            "intersection_grid": inter, "target_grid_n": tcount,
            "caution_large_or_multiregion": caution}


def mention_allowed_grid(seg):
    """Rebuild allowed grid for a segment record (directions stored as terms)."""
    reg = direction_region(seg.get("direction_terms") or seg.get("mapped_directions") or [])
    return reg.get("grid"), reg


def evaluate_mentions_against_target(mentions, target_grid, target_meta=None, gt_negative=False):
    """Mentions = list of segment dicts; evaluate reliable affirmative local mentions.
    gt_negative=True means no GT edit region exists (R/G real/unmodified)."""
    rel = [m for m in mentions if m.get("reliable_spatial") and m.get("affirmative_local_abnormal")]
    out = {"n_reliable_local_mentions": len(rel), "mention_results": [],
           "status": "no_reliable_local_mention", "best_status": None,
           "any_consistent": False, "any_contradictory": False,
           "any_partial": False, "mixed": False,
           "caution_large_or_multiregion": False}
    if not rel:
        if gt_negative:
            if any(m.get("affirmative_abnormal") for m in mentions):
                out["status"] = "affirmative_global_or_unmapped_on_negative_gt"
            elif any(m.get("negative_statement") for m in mentions):
                out["status"] = "consistent_negative"
            else:
                out["status"] = "no_claim"
        return out
    if gt_negative:
        out["status"] = "contradicts_gt_no_edit"
        out["any_contradictory"] = True
        return out
    if target_grid is None:
        out["status"] = "target_missing"
        return out
    res = []
    for m in rel:
        allowed, reg = mention_allowed_grid(m)
        if allowed is None:
            r = {"status": "not_evaluable", "containment": None, "mention_terms": reg.get("terms")}
        else:
            r = eval_region_overlap(allowed, target_grid, target_meta)
            r["mention_terms"] = reg.get("terms")
            r["mention_multi_region"] = reg.get("multi_region")
            r["mention_spanning"] = reg.get("spanning")
            r["sentence"] = m.get("sentence")
        res.append(r)
    out["mention_results"] = res
    statuses = [r.get("status") for r in res if r.get("status")]
    out["any_consistent"] = "consistent" in statuses
    out["any_partial"] = "partial" in statuses
    out["any_contradictory"] = "contradictory" in statuses
    out["mixed"] = out["any_consistent"] and out["any_contradictory"]
    if "consistent" in statuses:
        best = "consistent"
    elif "partial" in statuses:
        best = "partial"
    elif "contradictory" in statuses:
        best = "contradictory"
    else:
        best = "not_evaluable"
    out["best_status"] = best
    out["status"] = best
    out["caution_large_or_multiregion"] = any(r.get("caution_large_or_multiregion") for r in res)
    out["max_containment"] = max([r.get("containment") for r in res if isinstance(r.get("containment"), (int, float))] or [None]) if any(isinstance(r.get("containment"), (int, float)) for r in res) else None
    return out


# ---------------------------------------------------------------------------
# Paired statistics helpers
# ---------------------------------------------------------------------------
def safe_mcnemar_exact_two_sided(b, c):
    n = int(b) + int(c)
    if n == 0:
        return 1.0
    k = min(int(b), int(c))
    logn = math.lgamma(n + 1)
    logs = [logn - math.lgamma(i + 1) - math.lgamma(n - i + 1) - n * math.log(2.0)
            for i in range(k + 1)]
    mx = max(logs)
    s = sum(math.exp(x - mx) for x in logs)
    logp = math.log(2.0) + mx + math.log(s)
    if logp >= 0.0:
        return 1.0
    return min(1.0, math.exp(logp))


def paired_binary(a, b, ids=None, seed=SEED, n_boot=2000):
    """a,b lists aligned binary (0/1/None); paired only where both non-None.
    Returns n, rates, delta (b-a), discordant counts, McNemar p, bootstrap CI pp."""
    pairs = []
    for i, (x, y) in enumerate(zip(a, b)):
        if x is None or y is None:
            continue
        pairs.append((ids[i] if ids else i, int(bool(x)), int(bool(y))))
    n = len(pairs)
    if n == 0:
        return None
    ac = sum(x for _, x, _ in pairs); bc = sum(y for _, _, y in pairs)
    b_only = sum(1 for _, x, y in pairs if x == 0 and y == 1)
    a_only = sum(1 for _, x, y in pairs if x == 1 and y == 0)
    p = safe_mcnemar_exact_two_sided(a_only, b_only)
    diffs = np.array([y - x for _, x, y in pairs], dtype=np.float64)
    rng = np.random.default_rng(seed)
    # vectorized paired bootstrap (chunks to bound memory)
    boot_parts = []
    remaining = n_boot
    while remaining > 0:
        m = min(remaining, 500)
        idx = rng.integers(0, n, size=(m, n))
        boot_parts.append(diffs[idx].mean(axis=1) * 100.0)
        remaining -= m
    boot = np.sort(np.concatenate(boot_parts))
    lo = float(boot[int(0.025 * (len(boot) - 1))])
    hi = float(boot[int(0.975 * (len(boot) - 1))])
    return {
        "n": n, "a_correct_n": ac, "b_correct_n": bc,
        "a_rate": rate(ac, n), "b_rate": rate(bc, n),
        "delta_b_minus_a_pp": round((bc - ac) / n * 100.0, 4),
        "a_only_n": a_only, "b_only_n": b_only,
        "net_b_minus_a_n": bc - ac,
        "mcnemar_exact_p": round(p, 8),
        "paired_bootstrap_ci95_delta_pp": [round(lo, 2), round(hi, 2)],
    }


def paired_continuous(a, b, seed=SEED, n_boot=2000):
    pairs = [(float(x), float(y)) for x, y in zip(a, b)
             if isinstance(x, (int, float)) and isinstance(y, (int, float))
             and not isinstance(x, bool) and not isinstance(y, bool)]
    n = len(pairs)
    if n == 0:
        return None
    diffs = np.array([y - x for x, y in pairs], dtype=np.float64)
    mean_d = float(diffs.mean())
    rng = np.random.default_rng(seed)
    boot_parts = []
    remaining = n_boot
    while remaining > 0:
        m = min(remaining, 500)
        idx = rng.integers(0, n, size=(m, n))
        boot_parts.append(diffs[idx].mean(axis=1))
        remaining -= m
    boot = np.sort(np.concatenate(boot_parts))
    lo = float(boot[int(0.025 * (len(boot) - 1))])
    hi = float(boot[int(0.975 * (len(boot) - 1))])
    return {"n": n, "a_mean": round(sum(x for x, _ in pairs) / n, 6),
            "b_mean": round(sum(y for _, y in pairs) / n, 6),
            "delta_b_minus_a": round(mean_d, 6),
            "paired_bootstrap_ci95_delta": [round(lo, 6), round(hi, 6)]}
