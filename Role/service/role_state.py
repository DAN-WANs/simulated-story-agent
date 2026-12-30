"""《我想成为影之强者》角色状态的创建、读取与结算（双重身份 + 七影绝对忠诚 + 昼夜）。

玩家即席德·卡盖诺 / 暗影本人：不设等级、经验或魔力觉醒阶段。
暗影庭园七影对「暗影」的忠诚与仰慕恒为 100，不需要培养，也不允许被结算增减。
"""
from chat.dao import chatdao
from Role.dao import RoleDao

# 暗影庭园核心成员：对「暗影」绝对忠诚与崇拜，好感恒为 100（与原著一致）
SHADOW_GARDEN_VASSALS = {
    "阿尔法": "七影之首，精灵参谋兼现场指挥，辅佐影之强者",
    "贝塔": "机动部队指挥，记录并传播「影之强者」传说",
    "伽玛": "参谋，将「暗影睿智」奉为神谕",
    "戴尔塔": "七影中战斗天赋最强，使用巨镰，只愿为吾主而战",
    "伊普西隆": "调查与后勤支援，沉着执行吾主指令",
    "泽塔": "魔力理论派，兼具理论与感觉，曾指导拉拉诺娅",
    "纽": "特殊化妆师，以史莱姆削出五官为席德伪造吉米那身份",
}
LOYALTY_VALUE = 100

# 外部可深交 / 轻恋爱线对象白名单（不含七影与亲姐姐克莱儿）
ROMANCE_NPCS = {
    "亚蕾克西雅": "米德加王国公主，嘴硬心软，称席德为「波奇」",
    "爱丽丝": "米德加王国公主，红发剑士，亚蕾克西雅的姐姐",
    "萝丝": "奥里亚纳王国公主，米德加魔剑士学园的绝对王者",
    "拉拉诺娅": "阳之泉的混血精灵少女，纳佐诺之徒，王位继承权第 84 位",
    "雪莉": "魔道具研究者，副学园长鲁斯兰·巴奈特之女",
    "玛莉": "最资深的吸血鬼猎人，狩猎噬血女王伊莉莎白",
}

# 模型可写入的所有合法 NPC（七影 + 外部）
KNOWN_NPCS = set(SHADOW_GARDEN_VASSALS) | set(ROMANCE_NPCS)


# 原著向的五项物资（键 → 初始值）。都是席德/暗影在原著里真正要花心思筹谋的东西：
#   gold   金币：影之强者的活动资金（原著：一枚金币值十万戒尼）
#   slime  史莱姆：暗影战衣、黑刃与拟态的原料（可吸收野生史莱姆补充）
#   potion 伤药：负伤后的治疗用药
#   gadget 魔道具：演出与潜入用的小道具（烟雾、变声、照明之类）
#   intel  情报：已掌握的线索 / 暗影庭园传回的情报条数
SUPPLY_DEFAULTS = {"gold": 3, "slime": 5, "potion": 1, "gadget": 1, "intel": 0}
LEGACY_SUPPLY_KEYS = ("food", "water", "med", "ammo", "fuel")


def _normalize_supplies(raw) -> dict:
    """把任意（含旧末世版存档）的物资字典整理成当前五项；未知键丢弃，缺项补默认。"""
    raw = raw if isinstance(raw, dict) else {}
    out = dict(SUPPLY_DEFAULTS)
    if any(k in raw for k in LEGACY_SUPPLY_KEYS):
        # 旧存档：只有药品有意义（换算为伤药），其余作废
        raw = {"potion": raw.get("med", SUPPLY_DEFAULTS["potion"])}
    for key in SUPPLY_DEFAULTS:
        if key in raw:
            try:
                out[key] = max(0, int(raw[key]))
            except (TypeError, ValueError):
                pass
    return out


def identity_for(phase: str) -> tuple[str, str]:
    """按昼夜给出默认身份；白天演路人席德，夜里以暗影之姿行动。"""
    if phase == "night":
        return "shadow", "暗影大人"
    return "sid", "路人·席德"


def _resolve_identity(value, phase: str) -> tuple[str, str]:
    if value in ("shadow", "暗影", "暗影大人", "影之强者"):
        return "shadow", "暗影大人"
    if value in ("sid", "席德", "路人", "路人·席德", "路人席德"):
        return "sid", "路人·席德"
    return identity_for(phase)


def default_state(role_name: str = "席德·卡盖诺", romance_enabled: bool = True) -> dict:
    relationships = {name: LOYALTY_VALUE for name in SHADOW_GARDEN_VASSALS}
    if romance_enabled:
        relationships["亚蕾克西雅"] = 5
    return {
        "role_name": role_name,
        "day": 1,
        "phase": "day",
        "identity": "sid",
        "identity_name": "路人·席德",
        "scene": "米德加魔剑士学园",
        "hp": 100,
        "satiety": 70,
        "energy": 80,
        "supplies": dict(SUPPLY_DEFAULTS),
        "attributes": {"strength": 5, "agility": 5, "intellect": 5, "spirit": 5},
        "system_points": 0,
        "skills": [],
        "inventory": ["练习木剑", "路人用旧制服", "暗影面具与黑袍"],
        "active_task": "在学园维持路人身份，夜里以暗影之名下达指示",
        "flags": [],
        "romance_enabled": bool(romance_enabled),
        "relationships": relationships,
    }


def create_role(username: str, role_name: str = "席德·卡盖诺", romance_enabled: bool = True) -> dict:
    """
    开一段新剧情：在 stu_history 建一条链头（parent_id=0），
    并以该 history_id 绑定一份初始状态。开局直接是暗影大人，不设绑定/觉醒流程。
    """
    RoleDao.init_table()
    state = default_state(role_name, romance_enabled)
    opening = (
        "【第一幕 · 白日】米德加魔剑士学园的钟声敲过，你坐在靠窗的座位上，"
        "摊开刻意写着中下分数的考卷，任由周围同学把你当不起眼的路人A。"
        "走廊尽头，亚蕾克西雅公主被簇拥着走过，余光扫到你，嘴角一挑，似乎又想喊你「波奇」。"
        if romance_enabled else
        "【第一幕 · 白日】米德加魔剑士学园的钟声敲过，你坐在靠窗的座位上，"
        "摊开刻意写着中下分数的考卷，任由周围同学把你当不起眼的路人A。"
    )
    opening += (
        "\n\n【第一幕 · 入夜】暗影庭园的地下据点，阿尔法、贝塔、伽玛、戴尔塔、伊普西隆、泽塔与纽已列队待命。"
        "黑袍与面具之下，你是「暗影」——她们眼中不容置疑的影之强者，七影的忠诚从未动摇。"
        "贝塔翻开新一页《影之强者》手稿，阿尔法低声请示今晚的指示。"
        "潜伏于暗影之中，狩猎暗影之人。第一幕，从你下达这道命令开始。"
    )
    history_id = chatdao.save_conversation_result(
        question=f"【新剧情】{role_name}的影之强者之路",
        username=username,
        answer=opening,
        parent_id=0,
    )
    if not history_id:
        return {"code": 500, "msg": "剧情创建失败（请检查 MySQL 是否启动）", "data": None}

    RoleDao.save_state(username, history_id, state)
    return {
        "code": 200,
        "msg": "剧情创建成功",
        "data": {"historyId": history_id, "state": state, "opening": opening},
    }


def get_state(username: str, parent_id: int) -> dict:
    """读当前剧情状态；parent_id 为 0 或查不到时返回默认初始状态。"""
    if not parent_id:
        return default_state()
    saved = RoleDao.load_state(username, parent_id)
    if not saved:
        return default_state()

    # 兼容旧存档：清除觉醒字段，补齐身份与七影满忠诚
    for key in ("awakening", "awakening_level", "awakening_name", "awakening_notice"):
        saved.pop(key, None)
    saved.setdefault("romance_enabled", True)
    saved.setdefault("phase", "day")
    # 物资统一成原著向五项（旧末世版 food/water/med/ammo/fuel 在这里迁移）
    saved["supplies"] = _normalize_supplies(saved.get("supplies"))
    ident, ident_name = _resolve_identity(saved.get("identity"), saved.get("phase", "day"))
    saved["identity"] = ident
    saved["identity_name"] = ident_name

    relationships = saved.setdefault("relationships", {})
    for name in SHADOW_GARDEN_VASSALS:
        relationships[name] = LOYALTY_VALUE
    if saved["romance_enabled"] and "亚蕾克西雅" not in relationships:
        relationships["亚蕾克西雅"] = 5
    return saved


def _clamp(value, low=0, high=100):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return None


def settle_state(username: str, parent_id: int, settle: dict) -> dict:
    """
    按模型给出的结算增量更新状态并入库，返回更新后的状态。
    数值、时段与身份均由这里确定性计算，模型只负责叙事；七影忠诚恒为 100。
    """
    state = get_state(username, parent_id)
    old_phase = state.get("phase", "day")

    for key, low, high in (("hp", 0, 100), ("satiety", 0, 100), ("energy", 0, 100)):
        delta = settle.get(f"{key}_delta")
        if delta is None:
            continue
        try:
            cur = int(state.get(key, 0)) + int(delta)
            state[key] = max(low, min(high, cur))
        except (TypeError, ValueError):
            pass

    supplies = state.setdefault("supplies", {})
    for name, delta in (settle.get("supplies_delta") or {}).items():
        if name in SUPPLY_DEFAULTS:
            try:
                supplies[name] = max(0, int(supplies.get(name, 0)) + int(delta))
            except (TypeError, ValueError):
                pass

    try:
        state["system_points"] = max(0, int(state.get("system_points", 0)) + int(settle.get("system_points_delta", 0) or 0))
    except (TypeError, ValueError):
        pass

    for item in settle.get("new_items") or []:
        if item and item not in state["inventory"]:
            state["inventory"].append(item)
    for skill in settle.get("new_skills") or []:
        if skill and skill not in state["skills"]:
            state["skills"].append(skill)
    for flag in settle.get("flags") or []:
        if flag and flag not in state["flags"]:
            state["flags"].append(flag)

    # 羁绊：七影忠诚锁定 100；外部对象只接受白名单且已认识的角色，好感 clamp 0~100
    relationships = state.setdefault("relationships", {})
    for name in SHADOW_GARDEN_VASSALS:
        relationships[name] = LOYALTY_VALUE
    if state.get("romance_enabled", True):
        for npc in settle.get("new_npcs") or []:
            if npc in ROMANCE_NPCS and npc not in relationships:
                relationships[npc] = 0
        for npc, delta in (settle.get("affinity_delta") or {}).items():
            # 七影不参与好感增减，暗影大人无需刷忠诚
            if npc in SHADOW_GARDEN_VASSALS:
                relationships[npc] = LOYALTY_VALUE
                continue
            if npc in relationships:
                try:
                    relationships[npc] = max(0, min(100, int(relationships[npc]) + int(delta)))
                except (TypeError, ValueError):
                    pass

    # 昼夜：模型只能声明 day / night，跨入新的一天时自动推进天数
    phase = settle.get("phase")
    if phase in ("day", "night"):
        state["phase"] = phase
    if old_phase == "night" and state["phase"] == "day" and not settle.get("day_delta"):
        state["day"] = max(1, int(state.get("day", 1)) + 1)
    if settle.get("day_delta"):
        try:
            state["day"] = max(1, int(state.get("day", 1)) + int(settle["day_delta"]))
        except (TypeError, ValueError):
            pass

    # 身份：模型可显式切换（白天换上黑袍 / 夜间回归学园），否则随昼夜默认切换
    ident, ident_name = _resolve_identity(settle.get("identity"), state.get("phase", "day"))
    state["identity"] = ident
    state["identity_name"] = ident_name

    if settle.get("scene"):
        state["scene"] = str(settle["scene"])
    if settle.get("active_task"):
        state["active_task"] = str(settle["active_task"])

    if parent_id:
        RoleDao.save_state(username, parent_id, state)
    return state
