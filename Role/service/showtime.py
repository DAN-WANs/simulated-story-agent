"""暗影剧场 · 台词时刻引擎（中二台词 / 名场面演出）。

原著最迷人的不是数值，而是席德压低声线念出中二台词的那一瞬间：
静场 → 报上名号或咏唱奥义 → 观众（敌人 / 七影）惊愕误读 → 收刀谢幕 → 心底一句反差吐槽。

本模块只负责挑选台词并生成【本幕暗影剧场】提示，由 event_engine 注入 SystemMessage；
台词原文见 Role/data/novel_quotes.py（逐字核自原作原文）。
"""
import random
import re

from Role.data.novel_quotes import QUOTES, QUOTE_BY_ID

# 普通回合触发「台词时刻」的概率；夜晚 / 暗影身份更高
SHOWTIME_RATE = 0.55
SHOWTIME_NIGHT_BONUS = 0.12
SHOWTIME_SHADOW_BONUS = 0.10
SHOWTIME_RATE_CAP = 0.85

# 玩家明确 cue 表演时必定触发：按关键词选台词组（顺序即优先级）
CUE_GROUPS = [
    ("extra", r"伊普西隆|伊普西龙|性感姿势|彩蛋"),
    ("atomic", r"原子|Atomic|奥义|核弹|大招|绝招|清场|放炮|一炮"),
    ("mob", r"路人奥义|假摔|假死|路人式|演路人|武心祭"),
    ("inner", r"内心|心里话|心声|吐槽|独白"),
    ("declare", r"台词|咏唱|登场|亮相|报上名号|自报家门|中二|装逼|装一下|耍帅|摆.{0,3}姿势|pose|念白|宣言|名场面|演出|现身|出场|帅气"),
]

STAGES = {
    "day": [
        "日光正盛的公开场合：人声忽然低下去，围观者的视线被一道不该存在的黑影牵住。",
        "教团的胁迫或处刑正要落下，你从人群后方缓步走出，四周的魔力灯一盏盏暗下。",
        "学园中庭或王都街市的正午，风忽然停了，所有人同时回头。",
    ],
    "night": [
        "月色下的屋顶或钟楼边缘：你立于高处俯视下方，黑袍下摆被夜风卷起。",
        "据点大厅：烛火依次熄灭，七影单膝列队，只余你的影子投在墙上。",
        "深夜的石板路：雾气贴地流动，你的脚步声在空旷的街道上格外清晰。",
    ],
}

# 随机回合各时段的台词组权重：夜晚更偏奥义对决，白天更偏登场与路人演出
GROUP_WEIGHTS = {
    "night": [("declare", 40), ("atomic", 36), ("inner", 14), ("mob", 10)],
    "day": [("declare", 38), ("mob", 20), ("inner", 24), ("atomic", 18)],
}


def _quote_for_group(group, flags, allow_repeat=False):
    """按组挑一条未被用过的台词；全用过时允许重复（换舞台重演）。"""
    pool = [
        q for q in QUOTES
        if q.get("group") == group and (group == "extra" or q["id"] != "q_epsilon_pose")
    ]
    if not pool:
        return None
    unused = [q for q in pool if f"show_{q['id']}" not in flags]
    if unused:
        return random.choice(unused)
    return random.choice(pool) if allow_repeat else None


def _stage_for(phase, ident, quote, forced):
    group = quote.get("group")
    if group == "inner":
        base = "刚念完台词或刚收刀的半拍空白，四周还沉浸在震惊里，声音忽然安静下来。"
    elif group == "mob":
        base = "众目睽睽的公开场合（竞技场、广场、走廊人群）——看客越多越好，越狼狈越像路人。"
    elif group == "extra":
        base = "据点大厅，七影列队，气氛刚松弛下来，某人忽然认真地报出了不得了的招式名。"
    else:
        phase_key = "night" if phase == "night" else "day"
        base = random.choice(STAGES[phase_key])
        if ident == "shadow" and phase_key == "day":
            base += "（你此刻已换上黑袍；若要在白天现身，须先写清如何借面具、拟态或暗道遮掩。）"
    if forced:
        return "玩家主动要求演出：顺着玩家的中二，把舞台、灯光与观众反应全部配合到位，绝不打断或嘲讽。" + base
    return base


def _hint(quote, stage):
    lines = "\n".join(f"    {ln}" for ln in quote["lines"])
    return (
        f"【本幕暗影剧场 · 台词时刻：{quote['title']}】\n"
        "这是本幕的最高潮，必须完整演出，不得一笔带过，也不得被其他事件冲淡。\n"
        f"- 舞台（就在当前地点内展开，不得瞬移）：{stage}\n"
        f"- 必念台词（原文照用，可加动作与停顿，不得改写，也不得只转述成「他说了句很中二的话」）：\n{lines}\n"
        f"- 念白方式：{quote['delivery']}\n"
        "- 演出五拍：静场（风 / 灯 / 脚步 / 魔力骤停）→ 压低嗓音 → 完整念出台词 → "
        "敌人或七影的惊愕、误读 → 谢幕（收刀、转身、黑袍一扬）。\n"
        f"- 内心反差：帅气台词之后，必须补一句只有玩家听得见的席德式内心吐槽（参考：{quote['inner']}），"
        "形成原著的双声道喜剧。\n"
        "- 选项要求：2~4 个选项里至少一个「继续加码演出」（再补一句更狂的台词、摆出招牌姿势、或把谢幕做到极致）；"
        "选择它不得冷场或嘲讽，周围反应要配得上这个舞台。"
    )


def match_cue(question):
    """玩家输入若在点名要求演出，返回对应台词组；否则 None。"""
    text = question or ""
    for group, pattern in CUE_GROUPS:
        if re.search(pattern, text, re.I):
            return group
    return None


def roll_showtime(state, question):
    """返回 {event, quote, forced, hint} 或 None；只生成提示，不修改 state。"""
    flags = set(state.get("flags") or [])
    phase = state.get("phase", "day")
    ident = state.get("identity", "sid")

    # 1. 玩家明确 cue：必定来一次台词时刻
    cue = match_cue(question)
    if cue:
        quote = None
        if cue == "atomic":
            # 点名具体招式时优先给对应的那一句
            for pattern, qid in (
                (r"All\s*Range", "q_all_range_atomic"),
                (r"Atomic\s*Sword", "q_atomic_sword"),
                (r"Recovery", "q_recovery_atomic"),
                (r"Atomic|原子", "q_atomic"),
            ):
                if re.search(pattern, question or "", re.I):
                    quote = QUOTE_BY_ID[qid]
                    break
        if quote is None:
            quote = _quote_for_group(cue, flags, allow_repeat=True)
        if quote:
            stage = _stage_for(phase, ident, quote, forced=True)
            return {
                "event": f"show_{quote['id']}",
                "quote": quote["id"],
                "forced": True,
                "hint": _hint(quote, stage),
            }

    # 2. 随机回合：按概率触发，优先没演过的台词
    rate = SHOWTIME_RATE
    if phase == "night":
        rate += SHOWTIME_NIGHT_BONUS
    if ident == "shadow":
        rate += SHOWTIME_SHADOW_BONUS
    if random.random() >= min(rate, SHOWTIME_RATE_CAP):
        return None

    weights = GROUP_WEIGHTS["night" if phase == "night" else "day"]
    groups = [g for g, _ in weights]
    w = [x for _, x in weights]
    order = random.choices(groups, weights=w, k=len(groups))
    # 去重并保持随机顺序
    seen = set()
    for g in order:
        if g in seen:
            continue
        seen.add(g)
        quote = _quote_for_group(g, flags, allow_repeat=False)
        if quote:
            stage = _stage_for(phase, ident, quote, forced=False)
            return {
                "event": f"show_{quote['id']}",
                "quote": quote["id"],
                "forced": False,
                "hint": _hint(quote, stage),
            }

    # 3. 全部台词都演过了：允许用最经典的两句换舞台重演
    fallback = _quote_for_group("declare", flags, allow_repeat=True)
    if fallback:
        stage = _stage_for(phase, ident, fallback, forced=False)
        return {
            "event": f"show_{fallback['id']}",
            "quote": fallback["id"],
            "forced": False,
            "hint": _hint(fallback, stage),
        }
    return None
