"""
视频生成工作流数据模型
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime
import json


class ShotType(Enum):
    """镜头类型"""
    WIDE = "wide"           # 远景
    FULL = "full"           # 全景
    MEDIUM = "medium"       # 中景
    CLOSE_UP = "close_up"   # 近景
    EXTREME_CLOSE = "extreme_close"  # 特写


class CameraMotion(Enum):
    """镜头运动"""
    STATIC = "static"       # 固定
    PAN = "pan"             # 横摇
    TILT = "tilt"           # 俯仰
    ZOOM_IN = "zoom_in"     # 推镜
    ZOOM_OUT = "zoom_out"   # 拉镜
    DOLLY = "dolly"         # 移动
    TRACKING = "tracking"   # 跟拍
    AERIAL = "aerial"       # 航拍


class GenerationStatus(Enum):
    """生成状态"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Character:
    """角色模型"""
    id: str
    name: str
    age: int = 0
    gender: str = ""
    relationship: str = ""  # 与主角关系
    
    # 外观描述
    appearance: str = ""
    clothing: str = ""
    
    # 参考图像
    reference_image_path: str = ""
    reference_image_url: str = ""
    reference_embedding: Optional[List[float]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "relationship": self.relationship,
            "appearance": self.appearance,
            "clothing": self.clothing,
            "reference_image_path": self.reference_image_path,
            "reference_image_url": self.reference_image_url,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Character":
        return cls(
            id=data.get("id", ""),
            name=data.get("name", ""),
            age=data.get("age", 0),
            gender=data.get("gender", ""),
            relationship=data.get("relationship", ""),
            appearance=data.get("appearance", ""),
            clothing=data.get("clothing", ""),
            reference_image_path=data.get("reference_image_path", ""),
            reference_image_url=data.get("reference_image_url", ""),
        )


@dataclass
class Shot:
    """镜头模型"""
    shot_id: str
    chapter_id: int
    chapter_name: str
    duration: int  # 秒
    
    # 提示词
    image_prompt: str
    video_prompt: str
    narration: str
    
    # 可选元数据
    shot_type: ShotType = ShotType.MEDIUM
    camera_motion: CameraMotion = CameraMotion.STATIC
    subtitle: str = ""
    
    # 生成结果
    image_url: str = ""
    image_path: str = ""
    video_url: str = ""
    video_path: str = ""
    
    # 状态
    image_status: GenerationStatus = GenerationStatus.PENDING
    video_status: GenerationStatus = GenerationStatus.PENDING
    
    # 角色引用
    characters: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "shot_id": self.shot_id,
            "chapter_id": self.chapter_id,
            "chapter_name": self.chapter_name,
            "duration": self.duration,
            "image_prompt": self.image_prompt,
            "video_prompt": self.video_prompt,
            "narration": self.narration,
            "shot_type": self.shot_type.value,
            "camera_motion": self.camera_motion.value,
            "subtitle": self.subtitle,
            "image_url": self.image_url,
            "image_path": self.image_path,
            "video_url": self.video_url,
            "video_path": self.video_path,
            "image_status": self.image_status.value,
            "video_status": self.video_status.value,
            "characters": self.characters,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Shot":
        return cls(
            shot_id=data.get("shot_id", ""),
            chapter_id=data.get("chapter_id", 0),
            chapter_name=data.get("chapter_name", ""),
            duration=data.get("duration", 5),
            image_prompt=data.get("image_prompt", ""),
            video_prompt=data.get("video_prompt", ""),
            narration=data.get("narration", ""),
            shot_type=ShotType(data.get("shot_type", "medium")),
            camera_motion=CameraMotion(data.get("camera_motion", "static")),
            subtitle=data.get("subtitle", ""),
            image_url=data.get("image_url", ""),
            image_path=data.get("image_path", ""),
            video_url=data.get("video_url", ""),
            video_path=data.get("video_path", ""),
            image_status=GenerationStatus(data.get("image_status", "pending")),
            video_status=GenerationStatus(data.get("video_status", "pending")),
            characters=data.get("characters", []),
        )


@dataclass
class Storyboard:
    """分镜脚本模型"""
    id: str
    title: str
    subtitle: str = ""
    
    # 视频信息
    total_duration: int = 180
    total_chapters: int = 8
    style: str = "温情纪录片"
    
    # 镜头列表
    shots: List[Shot] = field(default_factory=list)
    
    # 角色列表
    characters: List[Character] = field(default_factory=list)
    
    # 元数据
    created_at: str = ""
    updated_at: str = ""
    status: GenerationStatus = GenerationStatus.PENDING
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    @property
    def total_shots(self) -> int:
        return len(self.shots)
    
    @property
    def actual_duration(self) -> int:
        return sum(shot.duration for shot in self.shots)
    
    def get_shots_by_chapter(self, chapter_id: int) -> List[Shot]:
        return [s for s in self.shots if s.chapter_id == chapter_id]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "subtitle": self.subtitle,
            "total_duration": self.total_duration,
            "total_chapters": self.total_chapters,
            "total_shots": self.total_shots,
            "actual_duration": self.actual_duration,
            "style": self.style,
            "shots": [s.to_dict() for s in self.shots],
            "characters": [c.to_dict() for c in self.characters],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "status": self.status.value,
        }
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Storyboard":
        storyboard = cls(
            id=data.get("id", ""),
            title=data.get("title", ""),
            subtitle=data.get("subtitle", ""),
            total_duration=data.get("total_duration", 180),
            total_chapters=data.get("total_chapters", 8),
            style=data.get("style", ""),
            created_at=data.get("created_at", ""),
            status=GenerationStatus(data.get("status", "pending")),
        )
        
        # 解析镜头
        for shot_data in data.get("shots", []):
            storyboard.shots.append(Shot.from_dict(shot_data))
        
        # 解析角色
        for char_data in data.get("characters", []):
            storyboard.characters.append(Character.from_dict(char_data))
        
        return storyboard
    
    @classmethod
    def from_json(cls, json_str: str) -> "Storyboard":
        return cls.from_dict(json.loads(json_str))


@dataclass
class GenerationTask:
    """生成任务模型"""
    task_id: str
    task_type: str  # "image" / "video" / "storyboard"
    shot_id: str = ""
    
    # 输入
    prompt: str = ""
    reference_image: str = ""
    
    # 输出
    output_url: str = ""
    output_path: str = ""
    
    # 状态
    status: GenerationStatus = GenerationStatus.PENDING
    error_message: str = ""
    
    # 时间戳
    created_at: str = ""
    started_at: str = ""
    completed_at: str = ""
    
    # 成本
    cost: float = 0.0
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "shot_id": self.shot_id,
            "prompt": self.prompt,
            "reference_image": self.reference_image,
            "output_url": self.output_url,
            "output_path": self.output_path,
            "status": self.status.value,
            "error_message": self.error_message,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "cost": self.cost,
        }


@dataclass
class WorkflowResult:
    """工作流结果模型"""
    workflow_id: str
    status: GenerationStatus = GenerationStatus.PENDING
    
    # 结果
    storyboard: Optional[Storyboard] = None
    tasks: List[GenerationTask] = field(default_factory=list)
    
    # 统计
    total_images: int = 0
    completed_images: int = 0
    total_videos: int = 0
    completed_videos: int = 0
    
    # 成本
    total_cost: float = 0.0
    
    # 时间
    started_at: str = ""
    completed_at: str = ""
    
    # 错误
    errors: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.started_at:
            self.started_at = datetime.now().isoformat()
    
    @property
    def progress(self) -> float:
        total = self.total_images + self.total_videos
        if total == 0:
            return 0.0
        completed = self.completed_images + self.completed_videos
        return completed / total * 100
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "status": self.status.value,
            "storyboard": self.storyboard.to_dict() if self.storyboard else None,
            "tasks": [t.to_dict() for t in self.tasks],
            "total_images": self.total_images,
            "completed_images": self.completed_images,
            "total_videos": self.total_videos,
            "completed_videos": self.completed_videos,
            "progress": self.progress,
            "total_cost": self.total_cost,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "errors": self.errors,
        }


# ============ 辅助函数 ============

def parse_coze_storyboard_output(output: Dict[str, Any]) -> Storyboard:
    """
    解析Coze工作流输出的分镜脚本
    
    Args:
        output: Coze工作流返回的JSON
        
    Returns:
        Storyboard对象
    """
    video_info = output.get("video_info", {})
    
    storyboard = Storyboard(
        id=f"sb_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        title=video_info.get("title", "回忆录视频"),
        subtitle=video_info.get("subtitle", ""),
        total_duration=video_info.get("total_duration", 180),
        total_chapters=video_info.get("total_chapters", 8),
        style=video_info.get("style", "温情纪录片"),
    )
    
    # 解析镜头
    for shot_data in output.get("shots", []):
        shot = Shot(
            shot_id=shot_data.get("shot_id", ""),
            chapter_id=shot_data.get("chapter_id", 0),
            chapter_name=shot_data.get("chapter_name", ""),
            duration=shot_data.get("duration", 5),
            image_prompt=shot_data.get("image_prompt", ""),
            video_prompt=shot_data.get("video_prompt", ""),
            narration=shot_data.get("narration", ""),
        )
        storyboard.shots.append(shot)
    
    return storyboard


if __name__ == "__main__":
    # 测试模型
    character = Character(
        id="char_001",
        name="张三",
        age=58,
        gender="male",
        appearance="中等身材，略显发福，头发花白",
    )
    
    shot = Shot(
        shot_id="1-01",
        chapter_id=1,
        chapter_name="童年时光",
        duration=5,
        image_prompt="1966年中国农村，冬季雪景...",
        video_prompt="航拍镜头缓缓下降...",
        narration="那一年的冬天，雪下得很大。",
    )
    
    storyboard = Storyboard(
        id="sb_001",
        title="我们的来时路",
        subtitle="一对普通夫妻的半生记忆",
        shots=[shot],
        characters=[character],
    )
    
    print(storyboard.to_json())

