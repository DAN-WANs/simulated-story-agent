import json
import os
import sys
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, BaseMessage, SystemMessage

# 直接运行本文件时，把项目根目录加入 sys.path，保证能找到 ai、chat、Role 包
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

from ai.LoadLLM import load_model
from chat.dao import chatdao
from chat.dao import HistoryDao
from chat.entity.ConversationEntity import ConversationEntity
from Role.prompt import build_system_prompt
from Role.service.role_state import get_state, settle_state
from Role.service.event_engine import roll_event, EVENT_POOL, ROMANCE_ONCE_EVENT_IDS
from Role.data.novel_quotes import QUOTES
from Role.service.novel_graph import subgraph_context, query_novel_cypher

SHOWTIME_EVENT_IDS = {f"show_{q['id']}" for q in QUOTES}
ONCE_EVENT_IDS = {e["id"] for e in EVENT_POOL if e.get("once")} | ROMANCE_ONCE_EVENT_IDS | SHOWTIME_EVENT_IDS

llm = load_model()
# 关系网由程序每轮自动查 Neo4j 并注入 SystemMessage，不额外增加模型工具调用轮次；
# 如需让模型主动用 Cypher 查关系，可将 llm = load_model().bind_tools([...]) 并在此注册工具。
tools_map = {"query_novel_graph": query_novel_cypher}

# ===== 上下文配置 =====
MAX_HISTORY_TURNS = 10       # 最多保留最近 N 轮对话
MAX_CONTEXT_CHARS = 8000     # 历史总字符上限

SETTLE_START = "<<<SETTLE>>>"
SETTLE_END = "<</SETTLE>>>"

# ===== 缩略摘要（长回复自动生成 2~4 句梗概，折叠时展示） =====
SUMMARY_MIN_CHARS = 260          # 短回复不生成摘要
SUMMARY_SYSTEM_PROMPT = (
    "你是文字冒险游戏的剧情档案员。玩家刚读完一段较长的旁白，现在需要一份「缩略梗概」来决定下一步行动。\n"
    "请用 2~4 句连贯的中文概括这段旁白，按发生顺序交代：\n"
    "① 地点与起因（谁、在哪、正在做什么）；\n"
    "② 主角做了什么，说出了哪句关键台词或使出了什么招式（只点明名称即可）；\n"
    "③ 造成了什么结果，谁注意到了、谁被惊动；\n"
    "④ 眼下留下的问题、风险或气氛（若文末列出了可选行动，用一句话点出可走的方向，不必逐条复述）。\n"
    "要求：只写剧情事实，不抒情、不评价文笔；不照抄大段原句；不出现「本段」「上文」「回复」「摘要」等字眼；"
    "纯文本一段，不要标题、不要列表、不要 Markdown、不要引号包裹；总长 70~140 字。"
)


def _summarize_reply(text: str) -> str:
    """调用同一模型给长回复生成极简剧情摘要；失败时返回空串，不影响主流程。"""
    try:
        msg = llm.invoke([
            SystemMessage(content=SUMMARY_SYSTEM_PROMPT),
            HumanMessage(content=text[:6000]),
        ])
        out = (msg.content or "").strip().strip("`").strip()
        for prefix in ("摘要：", "摘要:", "梗概：", "梗概:"):
            if out.startswith(prefix):
                out = out[len(prefix):].strip()
        if out.startswith("「") and out.endswith("」") and out.count("「") == 1:
            out = out[1:-1].strip()
        return out
    except Exception as e:
        print(f"[chatservice] 摘要生成失败：{e}")
        return ""


class _SettleFilter:
    """流式过滤结算标记，只把剧情文本 yield 给前端，并收集结算 JSON。"""

    def __init__(self):
        self.buf = ""
        self.in_settle = False
        self.settle_raw = None

    @staticmethod
    def _trailing_partial(text: str, marker: str) -> int:
        for k in range(min(len(text), len(marker) - 1), 0, -1):
            if text.endswith(marker[:k]):
                return k
        return 0

    def feed(self, text: str) -> str:
        if not text:
            return ""
        if self.in_settle:
            self.buf += text
            if SETTLE_END in self.buf:
                settle_part, after = self.buf.split(SETTLE_END, 1)
                self.settle_raw = settle_part
                self.buf = ""
                self.in_settle = False
                return self.feed(after)
            return ""

        self.buf += text
        keep = self._trailing_partial(self.buf, SETTLE_START)
        stable = self.buf[:len(self.buf) - keep] if keep else self.buf
        self.buf = self.buf[len(self.buf) - keep:] if keep else ""

        if SETTLE_START in stable:
            before, after = stable.split(SETTLE_START, 1)
            self.in_settle = True
            self.buf = after
            if SETTLE_END in self.buf:
                settle_part, tail = self.buf.split(SETTLE_END, 1)
                self.settle_raw = settle_part
                self.buf = ""
                self.in_settle = False
                return before + self.feed(tail)
            return before
        return stable

    def finish(self) -> str:
        rest = self.buf
        self.buf = ""
        if self.in_settle:
            self.in_settle = False
            return SETTLE_START + rest
        return rest


def build_context(parent_id: int, username: str) -> list[BaseMessage]:
    """沿 parent_id 查历史链，转成从旧到新的 LangChain 消息。"""
    if not parent_id:
        return []

    rows = HistoryDao.get_context_chain(parent_id) or []
    messages: list[BaseMessage] = []
    for row in rows:
        if row.get("username") and row["username"] != username:
            continue
        if row.get("question"):
            messages.append(HumanMessage(content=row["question"]))
        if row.get("answer"):
            messages.append(AIMessage(content=row["answer"]))
    return messages


def trim_context(messages: list[BaseMessage]) -> list[BaseMessage]:
    """按轮数和总字符数裁剪上下文，保留最近的部分。"""
    if not messages:
        return messages

    turns: list[list[BaseMessage]] = []
    for msg in messages:
        if isinstance(msg, HumanMessage) or not turns:
            turns.append([msg])
        else:
            turns[-1].append(msg)

    turns = turns[-MAX_HISTORY_TURNS:]

    def total_chars() -> int:
        return sum(len(m.content or "") for turn in turns for m in turn)

    while len(turns) > 1 and total_chars() > MAX_CONTEXT_CHARS:
        turns.pop(0)

    return [msg for turn in turns for msg in turn]


def chat(question: str, username: str = "cc", parent_id: int = 0):
    def generator():
        # 1. 读取当前剧情状态 + 本幕随机事件/搜索判定 + Neo4j 关系网子图，注入系统提示词
        state = get_state(username, parent_id)
        rolled = roll_event(state, question)
        graph_ctx = subgraph_context(state, question)
        messages = [SystemMessage(content=build_system_prompt(state, rolled["hint"], graph_ctx))]
        messages += trim_context(build_context(parent_id, username))
        messages.append(HumanMessage(content=question))
        answer_parts = []
        settle_filter = _SettleFilter()

        # 2. 流式生成：过滤结算块，只把剧情文本发给前端
        while True:
            ai_msg = None
            for chunk in llm.stream(messages):
                visible = settle_filter.feed(chunk.content or "")
                if visible:
                    answer_parts.append(visible)
                    yield visible
                if chunk.tool_call_chunks:
                    ai_msg = chunk if ai_msg is None else ai_msg + chunk

            if not ai_msg or not ai_msg.tool_calls:
                break

            messages.append(ai_msg)
            for tc in ai_msg.tool_calls:
                tool = tools_map.get(tc["name"])
                if tool is None:
                    result = {"error": f"未注册工具: {tc['name']}"}
                else:
                    result = tool.invoke(tc["args"])
                messages.append(ToolMessage(
                    content=json.dumps(result, ensure_ascii=False, default=str),
                    tool_call_id=tc["id"],
                ))

        tail = settle_filter.finish()
        if tail:
            answer_parts.append(tail)
            yield tail

        # 3. 解析结算块，合并随机掉落与一次性事件标记，确定性更新角色状态
        if settle_filter.settle_raw:
            try:
                settle = json.loads(settle_filter.settle_raw.strip())
                if isinstance(settle, dict):
                    if rolled["event"]:
                        settle["event_id"] = rolled["event"]
                    loot = rolled["loot_delta"]
                    for name, delta in loot["supplies_delta"].items():
                        settle["supplies_delta"] = settle.get("supplies_delta") or {}
                        settle["supplies_delta"][name] = int(settle["supplies_delta"].get(name, 0) or 0) + delta
                    for item in loot["new_items"]:
                        settle["new_items"] = settle.get("new_items") or []
                        if item not in settle["new_items"]:
                            settle["new_items"].append(item)
                    if rolled["event"] in ONCE_EVENT_IDS:
                        settle["flags"] = settle.get("flags") or []
                        if rolled["event"] not in settle["flags"]:
                            settle["flags"].append(rolled["event"])
                    if rolled["new_npcs"]:
                        settle["new_npcs"] = settle.get("new_npcs") or []
                        for npc in rolled["new_npcs"]:
                            if npc not in settle["new_npcs"]:
                                settle["new_npcs"].append(npc)
                    new_state = settle_state(username, parent_id, settle)
                    yield {"_state": new_state}
            except Exception as e:
                print(f"[chatservice] 结算解析失败：{e}，原始内容：{settle_filter.settle_raw}")

        # 4. 长回复先压一份极简梗概（折叠缩略时给玩家看「发生了什么」），再连同入库
        full_answer = "".join(answer_parts).strip()
        summary = ""
        if len(full_answer) >= SUMMARY_MIN_CHARS:
            summary = _summarize_reply(full_answer)
            if summary:
                yield {"_summary": summary}
        try:
            history_id = chatdao.save_conversation_result(
                question=question,
                username=username,
                answer=full_answer,
                parent_id=parent_id,
                summary=summary,
            )
            yield {"_saved_history_id": history_id}
        except Exception as e:
            print(f"[chatservice] 保存对话记录失败：{e}")
            yield {"_saved_history_id": None, "_save_error": str(e)}

    return generator()


def save_conversation_result(conversationEntity: ConversationEntity):
    question = getattr(conversationEntity, "question", None)
    username = getattr(conversationEntity, "username", "cc") or "cc"
    answer = getattr(conversationEntity, "answer", None)
    parent_id = getattr(conversationEntity, "parent_id", 0) or 0

    if not question or not answer:
        return {"code": -1, "msg": "question/answer 不能为空", "history_id": 0}

    history_id = chatdao.save_conversation_result(
        question=question,
        username=username,
        answer=answer,
        parent_id=parent_id,
    )
    if history_id and history_id != 0:
        return {
            "code": 200,
            "msg": "保存成功",
            "data": history_id,
        }
    return {
        "code": 500,
        "msg": "保存失败",
        "data": None,
    }


if __name__ == '__main__':
    chunks = list(chat("1"))
    answer = "".join(c for c in chunks if isinstance(c, str))
    history_id = next((c.get("_saved_history_id") for c in chunks if isinstance(c, dict)), None)
    print(answer)
    print("已存入 history_id =", history_id)
