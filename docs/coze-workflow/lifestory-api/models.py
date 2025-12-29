"""
数据模型定义
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
import json


@dataclass
class ProtagonistInfo:
    """主人公信息"""
    type: str                          # 爸爸/妈妈/爸妈
    name: str                          # 姓名
    age: int                           # 年龄
    birth_year: int = None             # 出生年份
    birthplace: str = ""               # 出生地
    current_location: str = ""         # 现居住地
    
    # 家庭成员
    spouse: Dict = field(default_factory=dict)
    parents: List[Dict] = field(default_factory=list)
    siblings: List[Dict] = field(default_factory=list)
    children: List[Dict] = field(default_factory=list)
    
    # 性格与特点
    personality: List[str] = field(default_factory=list)
    speaking_style: str = ""
    
    # 人生时间线
    timeline: List[Dict] = field(default_factory=list)
    
    # 关键人物
    key_people: List[Dict] = field(default_factory=list)
    
    # 金句
    quotes: List[str] = field(default_factory=list)
    
    # 主题
    themes: List[str] = field(default_factory=list)
    
    # 原始信息（Markdown格式）
    raw_info: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "type": self.type,
            "name": self.name,
            "age": self.age,
            "birth_year": self.birth_year,
            "birthplace": self.birthplace,
            "current_location": self.current_location,
            "spouse": self.spouse,
            "parents": self.parents,
            "siblings": self.siblings,
            "children": self.children,
            "personality": self.personality,
            "speaking_style": self.speaking_style,
            "timeline": self.timeline,
            "key_people": self.key_people,
            "quotes": self.quotes,
            "themes": self.themes
        }


@dataclass
class GlobalSettings:
    """全局写作设定"""
    book_title: str = ""               # 书名
    subtitle: str = ""                 # 副标题
    book_type: str = "人生回忆录"       # 类型
    target_audience: str = ""          # 目标读者
    
    # 写作风格
    narrative_voice: str = "第一人称"   # 叙事视角
    language_style: str = ""           # 语言风格
    emotion_tone: str = ""             # 情感基调
    
    # 主题
    main_themes: List[str] = field(default_factory=list)
    
    # 原始设定（Markdown格式）
    raw_settings: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "book_title": self.book_title,
            "subtitle": self.subtitle,
            "book_type": self.book_type,
            "target_audience": self.target_audience,
            "narrative_voice": self.narrative_voice,
            "language_style": self.language_style,
            "emotion_tone": self.emotion_tone,
            "main_themes": self.main_themes
        }


@dataclass
class Chapter:
    """章节"""
    chapter_id: int                    # 章节ID（1-8）
    title: str                         # 章节标题
    subtitle: str = ""                 # 副标题
    time_period: str = ""              # 时间跨度
    age_range: str = ""                # 年龄范围
    keywords: List[str] = field(default_factory=list)
    summary: str = ""                  # 章节摘要
    interview_excerpts: str = ""       # 相关访谈摘录
    
    # 子节列表
    sections: List['Section'] = field(default_factory=list)
    
    # 生成状态
    outline_generated: bool = False
    content_generated: bool = False
    
    def to_dict(self) -> Dict:
        return {
            "chapter_id": self.chapter_id,
            "title": self.title,
            "subtitle": self.subtitle,
            "time_period": self.time_period,
            "age_range": self.age_range,
            "keywords": self.keywords,
            "summary": self.summary,
            "interview_excerpts": self.interview_excerpts,
            "section_count": len(self.sections)
        }


@dataclass
class Section:
    """子节"""
    section_id: str                    # 子节ID（如 "1-01"）
    chapter_id: int                    # 所属章节
    section_num: int                   # 章内序号
    title: str                         # 子节标题
    
    # 大纲信息
    section_type: str = ""             # 类型（场景型/叙述型/对话型）
    time_period: str = ""              # 时间
    location: str = ""                 # 地点
    characters: List[str] = field(default_factory=list)  # 人物
    outline: str = ""                  # 大纲
    key_elements: List[str] = field(default_factory=list)  # 关键元素
    
    # 生成的内容
    content: str = ""                  # 正文内容
    word_count: int = 0                # 字数
    
    # 上下文
    prev_summary: str = ""             # 前文摘要
    next_preview: str = ""             # 后文预览
    
    # 生成状态
    outline_generated: bool = False
    content_generated: bool = False
    
    def to_dict(self) -> Dict:
        return {
            "section_id": self.section_id,
            "chapter_id": self.chapter_id,
            "section_num": self.section_num,
            "title": self.title,
            "section_type": self.section_type,
            "time_period": self.time_period,
            "location": self.location,
            "characters": self.characters,
            "outline": self.outline,
            "key_elements": self.key_elements,
            "word_count": self.word_count
        }


@dataclass
class Book:
    """完整书籍"""
    # 元信息
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # 输入
    interview_text: str = ""           # 访谈原文
    
    # 生成的内容
    protagonist_info: ProtagonistInfo = None
    global_settings: GlobalSettings = None
    chapters: List[Chapter] = field(default_factory=list)
    
    # 附加内容
    preface: str = ""                  # 序言
    epilogue: str = ""                 # 后记
    appendix: str = ""                 # 附录
    
    # 统计
    total_chapters: int = 0
    total_sections: int = 0
    total_words: int = 0
    
    # 生成状态
    status: str = "pending"            # pending/in_progress/completed/failed
    progress: float = 0.0              # 进度 0-100
    
    def calculate_stats(self):
        """计算统计信息"""
        self.total_chapters = len(self.chapters)
        self.total_sections = sum(len(ch.sections) for ch in self.chapters)
        self.total_words = sum(
            sec.word_count 
            for ch in self.chapters 
            for sec in ch.sections
        )
        if self.preface:
            self.total_words += len(self.preface)
        if self.epilogue:
            self.total_words += len(self.epilogue)
    
    def update_progress(self):
        """更新进度"""
        if self.total_sections == 0:
            self.progress = 0
            return
        
        completed = sum(
            1 for ch in self.chapters 
            for sec in ch.sections 
            if sec.content_generated
        )
        self.progress = (completed / self.total_sections) * 100
    
    def to_dict(self) -> Dict:
        """转为字典"""
        return {
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "protagonist_info": self.protagonist_info.to_dict() if self.protagonist_info else None,
            "global_settings": self.global_settings.to_dict() if self.global_settings else None,
            "chapters": [ch.to_dict() for ch in self.chapters],
            "total_chapters": self.total_chapters,
            "total_sections": self.total_sections,
            "total_words": self.total_words,
            "status": self.status,
            "progress": self.progress
        }
    
    def to_json(self, indent: int = 2) -> str:
        """转为JSON字符串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)
    
    def save(self, filepath: str):
        """保存到文件"""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(self.to_json())
    
    @classmethod
    def load(cls, filepath: str) -> 'Book':
        """从文件加载"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        # TODO: 实现完整的反序列化
        return cls()


@dataclass
class GenerationContext:
    """生成上下文（用于传递给每个生成步骤）"""
    # 累积的内容
    prev_summary: str = ""             # 前文摘要（滚动更新）
    generated_content: List[str] = field(default_factory=list)  # 已生成内容
    
    # 当前位置
    current_chapter: int = 0
    current_section: int = 0
    
    # 访谈素材
    interview_text: str = ""
    
    # 引用信息
    protagonist_info: str = ""         # Markdown格式
    global_settings: str = ""          # Markdown格式
    chapter_outline: str = ""          # 当前章节大纲
    
    def update_summary(self, new_summary: str):
        """更新前文摘要"""
        self.prev_summary = new_summary
    
    def add_content(self, content: str):
        """添加已生成内容"""
        self.generated_content.append(content)
    
    def get_context_for_section(self, section: Section) -> Dict:
        """获取生成某个子节所需的上下文"""
        return {
            "prev_summary": self.prev_summary,
            "protagonist_info": self.protagonist_info,
            "global_settings": self.global_settings,
            "chapter_outline": self.chapter_outline,
            "interview_text": self.interview_text,
            "section": section.to_dict()
        }

