from pydantic import BaseModel, Field


class RoleCreateEntity(BaseModel):
    """创建一段新剧情（新角色）的请求体"""
    username: str = Field(..., description="登录用户名")
    role_name: str = Field(default="席德·卡盖诺", description="角色名（默认即暗影本人）")
    romance_enabled: bool = Field(default=True, description="是否开启外部羁绊/恋爱线；七影绝对忠诚不受影响")


class RoleStateEntity(BaseModel):
    """当前剧情的角色状态（不设等级与觉醒）"""
    username: str = Field(..., description="登录用户名")
    history_id: int = Field(..., description="该剧情链头 ID")
    role_name: str = Field(default="席德·卡盖诺", description="角色名")
    day: int = Field(default=1, description="第几天")
    phase: str = Field(default="day", description="当前时段：day 白天 / night 夜晚")
    identity: str = Field(default="sid", description="当前身份：sid 路人·席德 / shadow 暗影大人")
    identity_name: str = Field(default="路人·席德", description="当前身份中文名")
    scene: str = Field(default="米德加魔剑士学园", description="当前地点")
    hp: int = Field(default=100, description="生命值")
    satiety: int = Field(default=70, description="饱食度")
    energy: int = Field(default=80, description="体力")
    supplies: dict = Field(default_factory=dict, description="物资")
    attributes: dict = Field(default_factory=dict, description="属性")
    system_points: int = Field(default=0, description="兼容旧存档字段，不再用于升级")
    skills: list = Field(default_factory=list, description="技能")
    inventory: list = Field(default_factory=list, description="随身物品")
    active_task: str = Field(default="在学园维持路人身份，夜里以暗影之名下达指示", description="当前行动目标")
    flags: list = Field(default_factory=list, description="剧情标记")
    romance_enabled: bool = Field(default=True, description="是否开启外部羁绊/恋爱线")
    relationships: dict = Field(default_factory=dict, description="七影忠诚恒 100，外部羁绊好感 0~100")
