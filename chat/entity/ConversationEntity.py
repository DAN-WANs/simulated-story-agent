from pydantic import BaseModel,Field


class ConversationEntity(BaseModel):
    question: str = Field(...,description="问题")
    username: str = Field(...,description="用户名")
    parent_id :int = Field(...,description="历史记录Id")
    answer: str = Field(...,description="答案")

