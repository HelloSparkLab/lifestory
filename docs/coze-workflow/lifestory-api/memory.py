"""
上下文记忆管理
负责管理生成过程中的上下文信息，保持前后文连贯性
"""

import json
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SectionMemory:
    """单个小节的记忆"""
    section_id: str                    # 小节ID
    chapter_id: int                    # 章节ID
    title: str                         # 标题
    
    # 内容摘要
    summary: str = ""                  # 本节摘要（200-300字）
    key_events: List[str] = field(default_factory=list)  # 关键事件
    key_people: List[str] = field(default_factory=list)  # 出场人物
    key_emotions: List[str] = field(default_factory=list)  # 情感关键词
    
    # 时间线
    time_period: str = ""              # 时间段
    age: str = ""                      # 主人公年龄
    
    # 连接点
    ending_state: str = ""             # 结尾状态（用于下一节衔接）
    foreshadowing: List[str] = field(default_factory=list)  # 埋下的伏笔
    
    def to_dict(self) -> Dict:
        return {
            "section_id": self.section_id,
            "chapter_id": self.chapter_id,
            "title": self.title,
            "summary": self.summary,
            "key_events": self.key_events,
            "key_people": self.key_people,
            "key_emotions": self.key_emotions,
            "time_period": self.time_period,
            "age": self.age,
            "ending_state": self.ending_state,
            "foreshadowing": self.foreshadowing
        }


@dataclass
class ChapterMemory:
    """章节记忆"""
    chapter_id: int
    title: str
    
    # 章节摘要
    summary: str = ""
    main_theme: str = ""
    
    # 小节记忆列表
    sections: List[SectionMemory] = field(default_factory=list)
    
    def add_section(self, section: SectionMemory):
        self.sections.append(section)
    
    def get_chapter_summary(self) -> str:
        """生成章节摘要"""
        if self.summary:
            return self.summary
        
        # 从小节摘要合成
        section_summaries = [s.summary for s in self.sections if s.summary]
        return " ".join(section_summaries[:3]) + "..."  # 取前3节
    
    def to_dict(self) -> Dict:
        return {
            "chapter_id": self.chapter_id,
            "title": self.title,
            "summary": self.summary,
            "main_theme": self.main_theme,
            "sections": [s.to_dict() for s in self.sections]
        }


class MemoryManager:
    """
    记忆管理器
    
    功能：
    1. 维护滚动摘要（前文内容的压缩）
    2. 跟踪人物出场情况
    3. 管理伏笔和回收
    4. 保持时间线一致性
    
    使用示例:
        memory = MemoryManager()
        
        # 添加小节记忆
        memory.add_section_memory(section_memory)
        
        # 获取上下文
        context = memory.get_context_for_section(chapter_id=1, section_num=5)
        
        # 获取滚动摘要
        summary = memory.get_rolling_summary(last_n_sections=5)
    """
    
    def __init__(self, max_summary_length: int = 2000):
        """
        初始化
        
        Args:
            max_summary_length: 滚动摘要的最大字数
        """
        self.max_summary_length = max_summary_length
        
        # 章节记忆
        self.chapters: Dict[int, ChapterMemory] = {}
        
        # 全局状态
        self.all_characters: Dict[str, Dict] = {}  # 人物出场记录
        self.foreshadowing_pool: List[Dict] = []   # 未回收的伏笔
        self.timeline: List[Dict] = []              # 时间线事件
        
        # 滚动摘要
        self.rolling_summary: str = ""
        
        # 当前位置
        self.current_chapter: int = 0
        self.current_section: int = 0
    
    def add_section_memory(self, memory: SectionMemory):
        """添加小节记忆"""
        chapter_id = memory.chapter_id
        
        # 确保章节存在
        if chapter_id not in self.chapters:
            self.chapters[chapter_id] = ChapterMemory(
                chapter_id=chapter_id,
                title=f"第{chapter_id}章"
            )
        
        self.chapters[chapter_id].add_section(memory)
        
        # 更新人物出场记录
        for person in memory.key_people:
            if person not in self.all_characters:
                self.all_characters[person] = {
                    "name": person,
                    "first_appearance": memory.section_id,
                    "appearances": []
                }
            self.all_characters[person]["appearances"].append(memory.section_id)
        
        # 更新伏笔池
        for hint in memory.foreshadowing:
            self.foreshadowing_pool.append({
                "hint": hint,
                "section_id": memory.section_id,
                "resolved": False
            })
        
        # 更新时间线
        if memory.time_period:
            self.timeline.append({
                "time": memory.time_period,
                "section_id": memory.section_id,
                "events": memory.key_events
            })
        
        # 更新滚动摘要
        self._update_rolling_summary(memory)
        
        # 更新当前位置
        self.current_chapter = chapter_id
        self.current_section = len(self.chapters[chapter_id].sections)
    
    def _update_rolling_summary(self, new_memory: SectionMemory):
        """更新滚动摘要"""
        # 添加新摘要
        new_part = f"【{new_memory.title}】{new_memory.summary}"
        self.rolling_summary = self.rolling_summary + "\n" + new_part
        
        # 如果超长，压缩旧内容
        if len(self.rolling_summary) > self.max_summary_length:
            # 保留后半部分
            self.rolling_summary = self.rolling_summary[-self.max_summary_length:]
            # 找到第一个完整的句子开始
            first_period = self.rolling_summary.find('。')
            if first_period > 0:
                self.rolling_summary = self.rolling_summary[first_period + 1:]
    
    def get_rolling_summary(self, last_n_sections: int = None) -> str:
        """
        获取滚动摘要
        
        Args:
            last_n_sections: 只获取最近N个小节的摘要
        """
        if last_n_sections is None:
            return self.rolling_summary
        
        # 收集最近N个小节
        all_sections = []
        for chapter in self.chapters.values():
            all_sections.extend(chapter.sections)
        
        recent = all_sections[-last_n_sections:] if len(all_sections) > last_n_sections else all_sections
        
        summaries = [f"【{s.title}】{s.summary}" for s in recent if s.summary]
        return "\n".join(summaries)
    
    def get_context_for_section(
        self,
        chapter_id: int,
        section_num: int,
        include_characters: bool = True,
        include_foreshadowing: bool = True
    ) -> Dict:
        """
        获取生成某个小节所需的上下文
        
        Args:
            chapter_id: 章节ID
            section_num: 小节序号
            include_characters: 是否包含人物信息
            include_foreshadowing: 是否包含伏笔信息
            
        Returns:
            上下文信息字典
        """
        context = {
            "prev_summary": self.get_rolling_summary(last_n_sections=5),
            "current_position": f"第{chapter_id}章 第{section_num}节"
        }
        
        # 上一节信息
        prev_section = self._get_previous_section(chapter_id, section_num)
        if prev_section:
            context["prev_ending"] = prev_section.ending_state
            context["prev_title"] = prev_section.title
        
        # 本章之前的小节
        if chapter_id in self.chapters:
            chapter = self.chapters[chapter_id]
            context["chapter_progress"] = f"{len(chapter.sections)}/{10}"  # 假设每章10节
        
        # 人物信息
        if include_characters:
            context["introduced_characters"] = list(self.all_characters.keys())
        
        # 伏笔信息
        if include_foreshadowing:
            unresolved = [f["hint"] for f in self.foreshadowing_pool if not f["resolved"]]
            context["pending_foreshadowing"] = unresolved[:5]  # 最多5个
        
        # 时间线
        if self.timeline:
            last_time = self.timeline[-1]
            context["last_time_period"] = last_time["time"]
        
        return context
    
    def _get_previous_section(self, chapter_id: int, section_num: int) -> Optional[SectionMemory]:
        """获取上一个小节"""
        if section_num > 1:
            # 同章节的上一节
            if chapter_id in self.chapters:
                sections = self.chapters[chapter_id].sections
                if len(sections) >= section_num - 1:
                    return sections[section_num - 2]  # 索引从0开始
        elif chapter_id > 1:
            # 上一章节的最后一节
            prev_chapter_id = chapter_id - 1
            if prev_chapter_id in self.chapters:
                sections = self.chapters[prev_chapter_id].sections
                if sections:
                    return sections[-1]
        return None
    
    def mark_foreshadowing_resolved(self, hint: str, resolved_in: str):
        """标记伏笔已回收"""
        for f in self.foreshadowing_pool:
            if f["hint"] == hint and not f["resolved"]:
                f["resolved"] = True
                f["resolved_in"] = resolved_in
                break
    
    def get_character_info(self, name: str) -> Optional[Dict]:
        """获取人物信息"""
        return self.all_characters.get(name)
    
    def save(self, filepath: str):
        """保存记忆到文件"""
        data = {
            "chapters": {k: v.to_dict() for k, v in self.chapters.items()},
            "all_characters": self.all_characters,
            "foreshadowing_pool": self.foreshadowing_pool,
            "timeline": self.timeline,
            "rolling_summary": self.rolling_summary,
            "current_chapter": self.current_chapter,
            "current_section": self.current_section
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load(self, filepath: str):
        """从文件加载记忆"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # TODO: 完整的反序列化
        self.all_characters = data.get("all_characters", {})
        self.foreshadowing_pool = data.get("foreshadowing_pool", [])
        self.timeline = data.get("timeline", [])
        self.rolling_summary = data.get("rolling_summary", "")
        self.current_chapter = data.get("current_chapter", 0)
        self.current_section = data.get("current_section", 0)
    
    def get_statistics(self) -> Dict:
        """获取统计信息"""
        total_sections = sum(len(ch.sections) for ch in self.chapters.values())
        return {
            "total_chapters": len(self.chapters),
            "total_sections": total_sections,
            "total_characters": len(self.all_characters),
            "unresolved_foreshadowing": len([f for f in self.foreshadowing_pool if not f["resolved"]]),
            "timeline_events": len(self.timeline),
            "summary_length": len(self.rolling_summary)
        }


def create_section_memory_from_content(
    section_id: str,
    chapter_id: int,
    title: str,
    content: str
) -> SectionMemory:
    """
    从生成的内容创建小节记忆
    
    这个函数会分析内容，提取关键信息
    
    Args:
        section_id: 小节ID
        chapter_id: 章节ID
        title: 标题
        content: 生成的正文内容
        
    Returns:
        小节记忆对象
    """
    import re
    
    memory = SectionMemory(
        section_id=section_id,
        chapter_id=chapter_id,
        title=title
    )
    
    # 生成摘要（取前200字）
    clean_content = re.sub(r'\s+', ' ', content)
    memory.summary = clean_content[:200] + "..."
    
    # 提取人物（简单的引号检测）
    quote_pattern = r'「(.+?)」|"(.+?)"|【(.+?)】'
    # 这里需要更复杂的NER，暂时简化
    
    # 提取最后一句作为结尾状态
    sentences = re.split(r'[。！？]', content)
    if sentences:
        memory.ending_state = sentences[-2] if len(sentences) > 1 else sentences[-1]
    
    return memory


if __name__ == "__main__":
    # 测试
    manager = MemoryManager()
    
    # 添加测试记忆
    memory1 = SectionMemory(
        section_id="1-01",
        chapter_id=1,
        title="雪夜降生",
        summary="1966年腊月的一个雪夜，于永乐出生在山东章丘的于家庄...",
        key_people=["于德山", "刘玉兰"],
        time_period="1966年腊月",
        ending_state="婴儿的啼哭声响彻了整个院落"
    )
    
    manager.add_section_memory(memory1)
    
    print("记忆统计:", manager.get_statistics())
    print("滚动摘要:", manager.get_rolling_summary())

