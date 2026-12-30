"""《影之强者》剧情随机事件、搜索掉落、七影忠诚与外部羁绊引擎（确定性落库，随机仅用于触发提示）。"""
import random

from Role.service.showtime import roll_showtime, match_cue

# 每幕触发随机事件的概率（其余回合平静推进，由模型自由演绎）
EVENT_TRIGGER_RATE = 0.65
# 已认识外部 NPC 时触发羁绊事件的概率
ROMANCE_EVENT_RATE = 0.35
# 七影对暗影的绝对忠诚 / 误会喜剧事件概率（不刷好感，纯原著氛围）
LOYALTY_EVENT_RATE = 0.28
# 未认识第二位外部可攻略对象时，每幕遇到她的概率
MEET_SECOND_NPC_RATE = 0.25

# 事件池：weight 越大越容易抽到；phase 限定白天/夜晚；once=True 触发后记入 flags
EVENT_POOL = [
    {
        "id": "cult_assassination", "weight": 12, "once": False, "phase": "night",
        "title": "教团暗杀者",
        "hint": "夜色里迪亚布罗斯教团的暗杀者潜入当前地点，按威胁档案写明其伪装与下手方式。"
                "给玩家紧张的应对空间，不要直接判定死亡，也不要让席德的身份暴露。",
    },
    {
        "id": "demon_possessed_plea", "weight": 10, "once": False, "phase": "both",
        "title": "〈恶魔附体者〉的求助",
        "hint": "一名被冠以「恶魔附体者」污名的幸存者向玩家求助，身后可能跟着教团眼线。"
                "收留、交换情报、设防试探、交给圣教或拒绝都是合法选择，不做道德预设，不贴标签，后果按世界逻辑结算。",
    },
    {
        "id": "shadow_wisdom_chocolate", "weight": 10, "once": True, "phase": "day",
        "title": "暗影睿智·巧克力",
        "hint": "伽玛拿着一份甜点配方来问「暗影大人」的启示，玩家可把前世知识包装成暗影睿智交给四越商会试做。"
                "写清这一步如何成为日后王都热卖的巧克力，以及伽玛如何把一句随口的话解读为深不可测的布局。",
    },
    {
        "id": "academy_terrorists", "weight": 8, "once": True, "phase": "day",
        "title": "学园被占据",
        "hint": "武装分子占据米德加魔剑士学园，挟持学生并点名要找出「恶魔附体者」。"
                "玩家可选择以席德身份周旋，或换上暗影装束制造戏剧化登场，但必须守住双重身份不暴露。",
    },
    {
        "id": "goddess_trial_invite", "weight": 8, "once": True, "phase": "day",
        "title": "圣地来信",
        "hint": "阿尔法捎来一封信，只有一句「没事做的话，就到圣地林德布尔姆来吧」。"
                "给玩家一个前往圣地、介入「女神的考验」的明确动机与代价。",
    },
    {
        "id": "martial_festival", "weight": 9, "once": True, "phase": "day",
        "title": "武心祭",
        "hint": "王都武心祭开幕，爱丽丝公主、萝丝与杰诺老师都在场，教团也可能借赛事布局。"
                "让玩家在比试、观战与暗线操作之间做选择。",
    },
    {
        "id": "yotsue_rumor", "weight": 10, "once": False, "phase": "day",
        "title": "四越商会的新品",
        "hint": "王都街市都在讨论四越商会露娜推出的新奇商品，商会后台却面临大商会联盟的挤压。"
                "可用暗影睿智助其一臂，也可只当路人围观，代价与收益如实结算。",
    },
    {
        "id": "counterfeit_plan", "weight": 9, "once": True, "phase": "both",
        "title": "伪钞流通",
        "hint": "暗影庭园计划借商会竞争投放伪钞扰乱敌方资金链，纽已备好伪装与模具。"
                "让玩家决定投放规模、目标与退出路线，风险要写清。",
    },
    {
        "id": "blood_moon", "weight": 11, "once": False, "phase": "night",
        "title": "红月之夜",
        "hint": "月亮泛红，吸血鬼眷属与食尸鬼变得躁动，无法治都市方向传来魔力波动。"
                "高压之下可铺垫噬血女王与玛莉的线，不要直接判死。",
    },
    {
        "id": "ghoul_swarm", "weight": 10, "once": False, "phase": "night",
        "title": "食尸鬼群经过",
        "hint": "成群的食尸鬼被声响吸引沿街移动，玩家必须躲藏、绕行或制造声响引开它们。",
    },
    {
        "id": "noble_conspiracy", "weight": 9, "once": False, "phase": "day",
        "title": "贵族密谋",
        "hint": "几名贵族在暗处交换与教团、圣教有关的密信，其中可能牵涉奥里亚纳王室或萝丝的未婚夫。"
                "是截获证据、暗中改写局势还是暂且旁观，交给玩家决定。",
    },
    {
        "id": "shadow_briefing", "weight": 12, "once": False, "phase": "night",
        "title": "七影夜间汇报",
        "hint": "阿尔法、贝塔与伽玛在据点汇报情报与「暗影睿智」的新进展，等待「暗影」下达下一步指示。"
                "保持七影各自的性格与立场，写出她们对吾主不容置疑的敬奉，不替玩家做决定。",
    },
    {
        "id": "ancient_relic", "weight": 6, "once": True, "phase": "both",
        "title": "古代遗物线索",
        "hint": "伊塔在研究报告里提到一件与古代文字有关的遗物，可能牵出灾厄魔女欧萝拉的封印。",
    },
    {
        "id": "shadow_decree", "weight": 10, "once": False, "phase": "both",
        "title": "暗影的密令",
        "hint": "阿尔法呈上整理好的情报简报，七影静候「暗影」圈定今晚的目标与尺度。"
                "把决定权交回玩家，不替玩家拟定计划，也不设任务等级或积分奖励。",
    },
]

# 七影忠诚事件池：她们对「暗影」的忠诚恒为 100，只写敬奉、误会与执行，绝不刷好感
LOYALTY_EVENT_POOL = [
    {
        "id": "loyalty_alpha_schedule", "weight": 10, "once": False, "npc": "阿尔法", "phase": "night",
        "title": "吾主的作息",
        "hint": "阿尔法把据点的日程表放到「暗影」面前，默默划掉了本该属于睡眠的修行时段，只说「请保重身体」。"
                "若玩家随口说「差不多该休息了」，她会郑重记成「暗影大人连休息都算进了布局」。"
                "以信赖与敬意为重，不写越界告白，不产生好感增减。",
    },
    {
        "id": "loyalty_beta_novel", "weight": 10, "once": False, "npc": "贝塔", "phase": "both",
        "title": "《影之强者》新章节",
        "hint": "贝塔捧着刚写好的「影之强者」故事来请示细节，银发下的蓝眸亮得藏不住兴奋。"
                "玩家随口一句无关紧要的吐槽会被她当成更深一层的伏笔，写得越平淡她解读得越庄重。",
    },
    {
        "id": "loyalty_gamma_wisdom", "weight": 9, "once": False, "npc": "伽玛", "phase": "both",
        "title": "暗影睿智的推演",
        "hint": "伽玛把「暗影」昨夜一句随口的话推演成整套自洽却离谱的战略笔记，来请吾主确认。"
                "玩家可顺水推舟、含糊带过或直接否认——否认也会被她理解为「连真意都要隐藏」。",
    },
    {
        "id": "loyalty_delta_training", "weight": 9, "once": False, "npc": "戴尔塔", "phase": "night",
        "title": "一击指点",
        "hint": "戴尔塔提着巨镰请求与「暗影」对练，只求吾主随手一击的指点，并把每一道指令都当作试炼认真执行。"
                "不写越界情感，写她纯粹对强者的执着与仰慕。",
    },
    {
        "id": "loyalty_epsilon_report", "weight": 9, "once": False, "npc": "伊普西隆", "phase": "night",
        "title": "眼线排查报告",
        "hint": "伊普西隆递交教团眼线与王都暗流的排查报告，安静等候「暗影」圈定范围。"
                "只写沉着执行与绝对服从，不刷好感，不替玩家定目标。",
    },
    {
        "id": "loyalty_nine_disguise", "weight": 8, "once": False, "npc": "纽", "phase": "both",
        "title": "拟态与假身份",
        "hint": "纽展示新削出的史莱姆拟态面具，汇报「吉米那·赛涅」这层掩护的可用性，等待「暗影」决定下次公开现身用哪张脸。",
    },
]

# 外部可深交对象的一次性登场事件
MEET_EVENTS = [
    {
        "id": "meet_laranova", "weight": 1, "once": True, "npc": "拉拉诺娅", "phase": "both",
        "title": "阳之泉的混血少女",
        "hint": "圣域附近一名黑发紫眸的精灵少女被纯血派纠缠，她自称拉拉诺娅，是精灵之王安诺里昂之女，"
                "师匠纳佐诺就在不远处的咖啡馆等她。请让她自然登场，把选择权交回玩家，由玩家决定是出手、搭话还是避开；"
                "若玩家友善相待，可在结算块的 new_npcs 中写入「拉拉诺娅」并给少量 affinity_delta。",
    },
]

# 外部羁绊事件池：按已认识 NPC、最低好感度与时段过滤，好感增减由模型按玩家选择给出
ROMANCE_EVENT_POOL = [
    {
        "id": "bond_alexia_1", "weight": 12, "once": False, "npc": "亚蕾克西雅", "min_affinity": 0, "phase": "day",
        "title": "波奇的差遣",
        "hint": "亚蕾克西雅带着惯有的恶劣微笑把一枚金币丢到玩家面前，喊你「波奇」，要你替她跑一趟。"
                "给玩家配合、讨价还价或拒绝的空间，不同态度对应不同好感变化，不替玩家做关系决定。",
    },
    {
        "id": "bond_alexia_deep", "weight": 8, "once": False, "npc": "亚蕾克西雅", "min_affinity": 60, "phase": "night",
        "title": "顶楼之外",
        "hint": "亚蕾克西雅在学园顶楼等玩家，罕见地没有摆出公主架子，只说了一句「别再叫我王姐了」。"
                "保持轻小说式的克制与分寸，不替玩家表白或确定关系。",
    },
    {
        "id": "bond_alice_1", "weight": 10, "once": False, "npc": "爱丽丝", "min_affinity": 0, "phase": "day",
        "title": "剑与巧克力",
        "hint": "爱丽丝公主提着四越商会的点心来找玩家，说起武心祭上那场没能尽兴的剑术对练。",
    },
    {
        "id": "bond_rose_1", "weight": 9, "once": False, "npc": "萝丝", "min_affinity": 0, "phase": "day",
        "title": "王者的午休",
        "hint": "萝丝避开女仆玛格丽特，独自坐在练剑场边，提起未婚夫多艾姆与父王要她回国的压力。",
    },
    {
        "id": "bond_laranova_1", "weight": 10, "once": False, "npc": "拉拉诺娅", "min_affinity": 0, "phase": "both",
        "title": "师徒之外",
        "hint": "拉拉诺娅被纯血派讥讽混血出身，嘴上倔强，却在无人的角落攥紧了剑柄。"
                "给玩家搭话、分担或保持距离的空间，尊重她想靠自己证明的意愿。",
    },
    {
        "id": "bond_laranova_deep", "weight": 8, "once": False, "npc": "拉拉诺娅", "min_affinity": 60, "phase": "night",
        "title": "阳之泉的约定",
        "hint": "拉拉诺娅在篝火旁说起师父纳佐诺的禁令与追查教团的往事，第一次把背后交给了玩家。保持克制，不替玩家做关系决定。",
    },
    {
        "id": "bond_sherry_1", "weight": 9, "once": False, "npc": "雪莉", "min_affinity": 0, "phase": "both",
        "title": "深夜的研究室",
        "hint": "雪莉·巴奈特还在核对爱丽丝公主委托的魔道具资料，粉红色头发被散落的手稿埋住，请玩家帮忙辨认一段古代文字。",
    },
    {
        "id": "bond_mary_1", "weight": 9, "once": False, "npc": "玛莉", "min_affinity": 0, "phase": "night",
        "title": "猎人的直觉",
        "hint": "玛莉在红月下擦拭猎杀吸血鬼的武器，察觉玩家身上有不属于普通人的魔力气息，却选择先不追问。",
    },
]

ROMANCE_ONCE_EVENT_IDS = (
    {e["id"] for e in MEET_EVENTS + ROMANCE_EVENT_POOL + LOYALTY_EVENT_POOL if e.get("once")}
)

# 搜索行为掉落表（权重随机，结果由代码合并进最终结算，不依赖模型自觉）
# 只产出原著里真正用得上的五类物资：金币 / 史莱姆 / 伤药 / 魔道具 / 情报
LOOT_TABLE = [
    {"weight": 16, "supplies_delta": {"gold": 1}, "items": [], "hint": "在旧外套的夹层里翻出几枚金币（原著一枚值十万戒尼），正好充作影之强者的活动资金"},
    {"weight": 18, "supplies_delta": {"slime": 3}, "items": [], "hint": "搜寻时撞见落单的野生史莱姆并将其吸收，史莱姆原料小有盈余"},
    {"weight": 11, "supplies_delta": {"potion": 1}, "items": ["绷带"], "hint": "找到一小瓶伤药与一卷绷带"},
    {"weight": 10, "supplies_delta": {"gadget": 1}, "items": [], "hint": "找到一件品相尚可的旧魔道具，烟雾、照明或变声一类，演出与潜入都用得上"},
    {"weight": 10, "supplies_delta": {"intel": 1}, "items": [], "hint": "从废弃的联络点对上暗影庭园的暗号，得到一条可用的情报"},
    {"weight": 11, "supplies_delta": {}, "items": ["古代文字残片"], "hint": "只捡到一块刻着古代文字的残片"},
    {"weight": 22, "supplies_delta": {}, "items": [], "hint": "一无所获，还弄出了不小的动静，可能引来教团眼线或按威胁档案点明的危险"},
    {"weight": 13, "supplies_delta": {}, "items": ["松露巧克力"], "hint": "找到一盒四越商会新出的松露巧克力，但惊动了附近按威胁档案点明的危险"},
]

# 判定为「搜索/探索」行为的关键词
SEARCH_KEYWORDS = ("搜", "找", "翻", "探索", "查看", "进屋", "撬开", "打开", "去商会", "去高塔")


def _pick_by_weight(items):
    total = sum(i["weight"] for i in items)
    r = random.uniform(0, total)
    upto = 0
    for item in items:
        upto += item["weight"]
        if r <= upto:
            return item
    return items[-1]


def _phase_ok(event: dict, phase: str) -> bool:
    allowed = event.get("phase", "both")
    return allowed == "both" or allowed == phase


def roll_event(state: dict, question: str) -> dict:
    """
    每回合调用一次，返回本幕随机事件提示、搜索掉落与羁绊判定。
    只产出提示和增量，不直接修改 state；实际状态由 chatservice 结算时写库。
    """
    flags = set(state.get("flags") or [])
    relationships = state.get("relationships") or {}
    phase = state.get("phase", "day")
    result = {
        "event": None,
        "hint": "",
        "loot_delta": {"supplies_delta": {}, "new_items": []},
        "new_npcs": [],
    }

    is_search = any(k in (question or "") for k in SEARCH_KEYWORDS)
    if is_search:
        # 夜间搜索更容易惊动东西，收益略低（去掉最好的一档）
        table = LOOT_TABLE if phase == "day" else LOOT_TABLE[1:]
        loot = _pick_by_weight(table)
        result["loot_delta"] = {
            "supplies_delta": dict(loot["supplies_delta"]),
            "new_items": list(loot["items"]),
        }
        result["hint"] = f"【本幕搜索判定】{loot['hint']}。请如实把该结果写进剧情与结算。"

    # 玩家明确点名要念台词 / 登场 / 耍帅：最高优先级，不被邂逅、羁绊或忠诚事件挤掉
    if match_cue(question):
        showtime = roll_showtime(state, question)
        if showtime:
            prefix = showtime["hint"]
            result["event"] = showtime["event"]
            result["hint"] = (prefix + "\n" + result["hint"]) if result["hint"] else prefix
            return result

    romance_enabled = state.get("romance_enabled", True)
    if romance_enabled:
        # 1. 外部第二位 NPC 的一次性登场
        meet_pool = [e for e in MEET_EVENTS if _phase_ok(e, phase) and not (e.get("once") and e["id"] in flags)]
        if meet_pool and "拉拉诺娅" not in relationships and random.random() < MEET_SECOND_NPC_RATE:
            event = _pick_by_weight(meet_pool)
            prefix = f"【本幕羁绊事件：{event['title']}】{event['hint']}"
            result["event"] = event["id"]
            result["new_npcs"] = [event["npc"]]
            result["hint"] = (prefix + "\n" + result["hint"]) if result["hint"] else prefix
            return result

        # 2. 已认识外部 NPC 的羁绊事件
        bond_pool = [
            e for e in ROMANCE_EVENT_POOL
            if _phase_ok(e, phase)
            and e["npc"] in relationships
            and relationships[e["npc"]] >= e.get("min_affinity", 0)
            and not (e.get("once") and e["id"] in flags)
        ]
        if bond_pool and random.random() < ROMANCE_EVENT_RATE:
            event = _pick_by_weight(bond_pool)
            prefix = f"【本幕羁绊事件：{event['title']}（{event['npc']}）】{event['hint']}"
            result["event"] = event["id"]
            result["hint"] = (prefix + "\n" + result["hint"]) if result["hint"] else prefix
            return result

    # 3. 七影绝对忠诚 / 误会喜剧事件（不刷好感，纯原著氛围）
    loyalty_pool = [
        e for e in LOYALTY_EVENT_POOL
        if _phase_ok(e, phase) and not (e.get("once") and e["id"] in flags)
    ]
    if loyalty_pool and random.random() < LOYALTY_EVENT_RATE:
        event = _pick_by_weight(loyalty_pool)
        prefix = f"【本幕暗影庭园：{event['title']}（{event['npc']}）】{event['hint']}"
        result["event"] = event["id"]
        result["hint"] = (prefix + "\n" + result["hint"]) if result["hint"] else prefix
        return result

    # 4. 暗影剧场：台词时刻（玩家 cue 必触发；否则按概率抽一条没演过的原著台词）
    showtime = roll_showtime(state, question)
    if showtime:
        prefix = showtime["hint"]
        result["event"] = showtime["event"]
        result["hint"] = (prefix + "\n" + result["hint"]) if result["hint"] else prefix
        return result

    # 5. 常规随机事件（按当前时段过滤）
    if random.random() < EVENT_TRIGGER_RATE:
        pool = [e for e in EVENT_POOL if _phase_ok(e, phase) and not (e.get("once") and e["id"] in flags)]
        if pool:
            event = _pick_by_weight(pool)
            prefix = f"【本幕随机事件：{event['title']}】{event['hint']}"
            result["event"] = event["id"]
            result["hint"] = (prefix + "\n" + result["hint"]) if result["hint"] else prefix

    return result
