"""
传记生成器
核心生成逻辑，编排各个阶段的调用
"""

import os
import json
import time
import re
from typing import Dict, List, Optional, Callable
from datetime import datetime
from pathlib import Path

from coze_client import CozeClient, CozeAPIError
from models import Book, Chapter, Section, ProtagonistInfo, GlobalSettings, GenerationContext
from prompts import PromptManager
from config import GENERATION_CONFIG, OUTPUT_CONFIG


class LifeStoryGenerator:
    """
    人生传记生成器
    
    使用示例:
        generator = LifeStoryGenerator(
            bot_id="your_bot_id",
            workflow_id="your_workflow_id"  # 可选
        )
        
        book = generator.generate(
            type_="爸爸",
            father_name="于永乐",
            father_age=58,
            interview_text="访谈内容..."
        )
    """
    
    def __init__(
        self,
        bot_id: str = None,
        workflow_id: str = None,
        client: CozeClient = None
    ):
        """
        初始化生成器
        
        Args:
            bot_id: Coze Bot ID
            workflow_id: Coze 工作流 ID（可选，如果使用工作流模式）
            client: Coze 客户端实例
        """
        self.bot_id = bot_id
        self.workflow_id = workflow_id
        self.client = client or CozeClient()
        self.prompt_manager = PromptManager()
        
        # 当前生成的书籍
        self.book: Book = None
        self.context: GenerationContext = None
        
        # 回调函数
        self.on_progress: Callable[[str, float], None] = None
        self.on_section_complete: Callable[[Section], None] = None
        
        # 输出目录
        self.output_dir = Path(OUTPUT_CONFIG.get("output_dir", "./output"))
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(
        self,
        type_: str,
        interview_text: str,
        father_name: str = "",
        father_age: int = 0,
        mother_name: str = "",
        mother_age: int = 0,
        save_intermediate: bool = True
    ) -> Book:
        """
        生成完整的人生传记
        
        Args:
            type_: 类型（爸爸/妈妈/爸妈）
            interview_text: 访谈文本
            father_name: 爸爸姓名
            father_age: 爸爸年龄
            mother_name: 妈妈姓名
            mother_age: 妈妈年龄
            save_intermediate: 是否保存中间结果
            
        Returns:
            生成的书籍对象
        """
        # 初始化
        self.book = Book(interview_text=interview_text)
        self.context = GenerationContext(interview_text=interview_text)
        self.book.status = "in_progress"
        
        try:
            # 阶段1: 信息提取
            self._report_progress("正在提取主人公信息...", 5)
            protagonist_info = self._extract_info(
                type_=type_,
                father_name=father_name,
                father_age=father_age,
                mother_name=mother_name,
                mother_age=mother_age,
                interview_text=interview_text
            )
            self.context.protagonist_info = protagonist_info
            if save_intermediate:
                self._save_intermediate("01_protagonist_info.md", protagonist_info)
            
            # 阶段2: 全局设定
            self._report_progress("正在生成全局写作设定...", 10)
            global_settings = self._generate_global_settings(
                protagonist_info=protagonist_info,
                interview_text=interview_text
            )
            self.context.global_settings = global_settings
            if save_intermediate:
                self._save_intermediate("02_global_settings.md", global_settings)
            
            # 阶段3: 章节大纲
            self._report_progress("正在规划章节大纲...", 15)
            chapter_outline = self._generate_chapter_outline(
                protagonist_info=protagonist_info,
                global_settings=global_settings,
                interview_text=interview_text
            )
            if save_intermediate:
                self._save_intermediate("03_chapter_outline.md", chapter_outline)
            
            # 阶段3b: 提取章节数据
            self._report_progress("正在解析章节结构...", 18)
            chapters = self._extract_chapters(chapter_outline)
            self.book.chapters = chapters
            if save_intermediate:
                self._save_intermediate("03b_chapters.json", 
                    json.dumps([ch.to_dict() for ch in chapters], ensure_ascii=False, indent=2))
            
            # 阶段4: 批量生成小节大纲
            self._report_progress("正在生成小节大纲...", 20)
            section_outlines = []
            for i, chapter in enumerate(chapters):
                progress = 20 + (i / len(chapters)) * 15
                self._report_progress(f"正在生成第{chapter.chapter_id}章小节大纲...", progress)
                
                outline = self._generate_section_outline(
                    protagonist_info=protagonist_info,
                    global_settings=global_settings,
                    current_chapter=chapter.to_dict(),
                    interview_text=interview_text
                )
                section_outlines.append(outline)
                if save_intermediate:
                    self._save_intermediate(f"04_chapter{chapter.chapter_id}_sections.md", outline)
                
                time.sleep(GENERATION_CONFIG.get("batch_delay", 2))
            
            # 阶段4b: 提取小节数据
            self._report_progress("正在解析小节结构...", 35)
            all_sections = self._extract_sections(section_outlines, chapters)
            for chapter in self.book.chapters:
                chapter.sections = [s for s in all_sections if s.chapter_id == chapter.chapter_id]
            if save_intermediate:
                self._save_intermediate("04b_sections.json",
                    json.dumps([s.to_dict() for s in all_sections], ensure_ascii=False, indent=2))
            
            # 阶段5: 批量生成小节正文
            self._report_progress("正在生成正文内容...", 40)
            total_sections = len(all_sections)
            for i, section in enumerate(all_sections):
                progress = 40 + (i / total_sections) * 50
                self._report_progress(
                    f"正在生成第{section.chapter_id}章第{section.section_num}节正文 ({i+1}/{total_sections})...", 
                    progress
                )
                
                # 获取对应章节的大纲
                chapter_idx = section.chapter_id - 1
                chapter_outline_text = section_outlines[chapter_idx] if chapter_idx < len(section_outlines) else ""
                self.context.chapter_outline = chapter_outline_text
                
                # 生成正文
                content = self._generate_section_content(
                    protagonist_info=protagonist_info,
                    global_settings=global_settings,
                    chapter_outline=chapter_outline_text,
                    current_section=section.to_dict(),
                    prev_summary=self.context.prev_summary,
                    interview_text=interview_text
                )
                
                section.content = content
                section.word_count = len(content)
                section.content_generated = True
                
                if save_intermediate:
                    self._save_intermediate(
                        f"05_content_{section.section_id}.md",
                        f"# {section.title}\n\n{content}"
                    )
                
                # 更新摘要
                new_summary = self._update_summary(content, self.context.prev_summary)
                self.context.update_summary(new_summary)
                section.prev_summary = new_summary
                
                # 回调
                if self.on_section_complete:
                    self.on_section_complete(section)
                
                # 定期保存
                if (i + 1) % GENERATION_CONFIG.get("save_interval", 5) == 0:
                    self._save_book_state()
                
                time.sleep(GENERATION_CONFIG.get("batch_delay", 2))
            
            # 阶段6: 生成序言后记
            self._report_progress("正在生成序言和后记...", 92)
            extra_content = self._generate_preface_epilogue(
                protagonist_info=protagonist_info,
                global_settings=global_settings,
                chapter_outline=chapter_outline,
                book_summary=self.context.prev_summary
            )
            self._parse_extra_content(extra_content)
            if save_intermediate:
                self._save_intermediate("06_preface_epilogue.md", extra_content)
            
            # 完成
            self.book.status = "completed"
            self.book.calculate_stats()
            self.book.update_progress()
            self._report_progress("生成完成！", 100)
            
            # 保存最终结果
            self._save_final_book()
            
            return self.book
            
        except Exception as e:
            self.book.status = "failed"
            self._report_progress(f"生成失败: {str(e)}", -1)
            raise
    
    # ============ 各阶段生成方法 ============
    
    def _extract_info(
        self,
        type_: str,
        father_name: str,
        father_age: int,
        mother_name: str,
        mother_age: int,
        interview_text: str
    ) -> str:
        """阶段1: 提取主人公信息"""
        prompt = self.prompt_manager.get_info_extraction_prompt(
            type_=type_,
            father_name=father_name,
            father_age=father_age,
            mother_name=mother_name,
            mother_age=mother_age,
            interview_text=interview_text
        )
        
        return self._call_llm(prompt)
    
    def _generate_global_settings(
        self,
        protagonist_info: str,
        interview_text: str
    ) -> str:
        """阶段2: 生成全局设定"""
        prompt = self.prompt_manager.get_global_settings_prompt(
            protagonist_info=protagonist_info,
            interview_text=interview_text
        )
        
        return self._call_llm(prompt)
    
    def _generate_chapter_outline(
        self,
        protagonist_info: str,
        global_settings: str,
        interview_text: str
    ) -> str:
        """阶段3: 生成章节大纲"""
        prompt = self.prompt_manager.get_chapter_outline_prompt(
            protagonist_info=protagonist_info,
            global_settings=global_settings,
            interview_text=interview_text
        )
        
        return self._call_llm(prompt)
    
    def _generate_section_outline(
        self,
        protagonist_info: str,
        global_settings: str,
        current_chapter: Dict,
        interview_text: str
    ) -> str:
        """阶段4: 生成小节大纲"""
        prompt = self.prompt_manager.get_section_outline_prompt(
            protagonist_info=protagonist_info,
            global_settings=global_settings,
            current_chapter=current_chapter,
            interview_text=interview_text
        )
        
        return self._call_llm(prompt)
    
    def _generate_section_content(
        self,
        protagonist_info: str,
        global_settings: str,
        chapter_outline: str,
        current_section: Dict,
        prev_summary: str,
        interview_text: str
    ) -> str:
        """阶段5: 生成小节正文"""
        prompt = self.prompt_manager.get_section_content_prompt(
            protagonist_info=protagonist_info,
            global_settings=global_settings,
            chapter_outline=chapter_outline,
            current_section=current_section,
            prev_summary=prev_summary,
            interview_text=interview_text
        )
        
        return self._call_llm(prompt)
    
    def _generate_preface_epilogue(
        self,
        protagonist_info: str,
        global_settings: str,
        chapter_outline: str,
        book_summary: str
    ) -> str:
        """阶段6: 生成序言后记"""
        prompt = self.prompt_manager.get_preface_epilogue_prompt(
            protagonist_info=protagonist_info,
            global_settings=global_settings,
            chapter_outline=chapter_outline,
            book_summary=book_summary
        )
        
        return self._call_llm(prompt)
    
    def _update_summary(self, section_content: str, prev_summary: str) -> str:
        """阶段7: 更新摘要"""
        prompt = self.prompt_manager.get_summary_update_prompt(
            section_content=section_content,
            prev_summary=prev_summary
        )
        
        return self._call_llm(prompt)
    
    # ============ 数据提取方法 ============
    
    def _extract_chapters(self, chapter_outline: str) -> List[Chapter]:
        """从大纲Markdown中提取章节数据"""
        chapters = []
        
        # 匹配章节标题
        pattern = r'^#{1,2}\s*第([一二三四五六七八九十\d]+)章[：:\s]+(.+?)(?=\n|$)'
        matches = list(re.finditer(pattern, chapter_outline, re.MULTILINE))
        
        for i, match in enumerate(matches):
            chapter_num_str = match.group(1)
            title = match.group(2).strip()
            
            # 转换中文数字
            chapter_id = self._chinese_to_number(chapter_num_str)
            
            # 提取章节内容（到下一章或文档结束）
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(chapter_outline)
            content = chapter_outline[start:end].strip()
            
            # 解析章节详情
            chapter = Chapter(
                chapter_id=chapter_id,
                title=title,
                summary=self._extract_field(content, ["摘要", "概述", "内容"]),
                time_period=self._extract_field(content, ["时间", "年份", "时期"]),
                keywords=self._extract_list(content, ["关键词", "主题词"])
            )
            chapters.append(chapter)
        
        return chapters
    
    def _extract_sections(self, section_outlines: List[str], chapters: List[Chapter]) -> List[Section]:
        """从小节大纲中提取数据"""
        all_sections = []
        
        for chapter_idx, outline in enumerate(section_outlines):
            chapter_id = chapters[chapter_idx].chapter_id if chapter_idx < len(chapters) else chapter_idx + 1
            
            # 匹配小节
            pattern = r'(?:^|\n)(?:##?\s*)?(?:子节|小节)?(\d+)[：:\s]+(.+?)(?=\n|$)'
            matches = list(re.finditer(pattern, outline, re.MULTILINE | re.IGNORECASE))
            
            for i, match in enumerate(matches):
                section_num = int(match.group(1))
                title = match.group(2).strip().strip('*').strip()
                
                # 提取小节内容
                start = match.end()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(outline)
                content = outline[start:end].strip()
                
                section = Section(
                    section_id=f"{chapter_id}-{section_num:02d}",
                    chapter_id=chapter_id,
                    section_num=section_num,
                    title=title,
                    outline=self._extract_field(content, ["大纲", "概述", "摘要"]),
                    section_type=self._extract_field(content, ["类型"]),
                    time_period=self._extract_field(content, ["时间"]),
                    location=self._extract_field(content, ["地点", "场景"]),
                    characters=self._extract_list(content, ["人物", "角色"])
                )
                all_sections.append(section)
        
        return all_sections
    
    def _parse_extra_content(self, extra_content: str):
        """解析序言后记"""
        # 提取序言
        preface_match = re.search(r'#\s*序言\s*\n([\s\S]*?)(?=#|$)', extra_content)
        if preface_match:
            self.book.preface = preface_match.group(1).strip()
        
        # 提取后记
        epilogue_match = re.search(r'#\s*后记\s*\n([\s\S]*?)(?=#|$)', extra_content)
        if epilogue_match:
            self.book.epilogue = epilogue_match.group(1).strip()
    
    # ============ 辅助方法 ============
    
    def _call_llm(self, prompt: str) -> str:
        """调用LLM（通过Bot或工作流）"""
        if self.workflow_id:
            # 使用工作流
            result = self.client.run_workflow(
                workflow_id=self.workflow_id,
                parameters={"prompt": prompt}
            )
            return result.get("output", "")
        elif self.bot_id:
            # 使用Bot对话
            result = self.client.chat_and_wait(
                bot_id=self.bot_id,
                user_id="lifestory_generator",
                message=prompt
            )
            # 从消息列表中提取助手回复
            messages = result.get("messages", [])
            for msg in messages:
                if msg.get("role") == "assistant" and msg.get("type") == "answer":
                    return msg.get("content", "")
            return ""
        else:
            raise ValueError("Must provide either bot_id or workflow_id")
    
    def _extract_field(self, text: str, field_names: List[str]) -> str:
        """从文本中提取字段值"""
        for name in field_names:
            pattern = rf'[*-]?\s*\**{name}\**[：:]\s*(.+?)(?=\n|$)'
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""
    
    def _extract_list(self, text: str, field_names: List[str]) -> List[str]:
        """从文本中提取列表值"""
        value = self._extract_field(text, field_names)
        if value:
            # 按逗号、顿号分割
            items = re.split(r'[,，、]', value)
            return [item.strip() for item in items if item.strip()]
        return []
    
    def _chinese_to_number(self, s: str) -> int:
        """中文数字转阿拉伯数字"""
        if s.isdigit():
            return int(s)
        
        chinese_nums = {
            '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
            '六': 6, '七': 7, '八': 8, '九': 9, '十': 10
        }
        
        if len(s) == 1:
            return chinese_nums.get(s, 0)
        elif s.startswith('十'):
            return 10 + chinese_nums.get(s[1:], 0) if len(s) > 1 else 10
        elif s.endswith('十'):
            return chinese_nums.get(s[0], 0) * 10
        elif '十' in s:
            parts = s.split('十')
            return chinese_nums.get(parts[0], 0) * 10 + chinese_nums.get(parts[1], 0)
        
        return 0
    
    def _report_progress(self, message: str, progress: float):
        """报告进度"""
        print(f"[{progress:.1f}%] {message}")
        if self.on_progress:
            self.on_progress(message, progress)
    
    def _save_intermediate(self, filename: str, content: str):
        """保存中间结果"""
        filepath = self.output_dir / "intermediate" / filename
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    def _save_book_state(self):
        """保存当前书籍状态"""
        filepath = self.output_dir / "book_state.json"
        self.book.updated_at = datetime.now()
        self.book.calculate_stats()
        self.book.update_progress()
        self.book.save(str(filepath))
    
    def _save_final_book(self):
        """保存最终书籍"""
        # 保存JSON
        self._save_book_state()
        
        # 保存完整Markdown
        markdown_content = self._generate_full_markdown()
        filepath = self.output_dir / "完整书籍.md"
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
    
    def _generate_full_markdown(self) -> str:
        """生成完整的Markdown书籍"""
        lines = []
        
        # 书名
        if self.book.global_settings:
            lines.append(f"# {self.book.global_settings.book_title}")
            if self.book.global_settings.subtitle:
                lines.append(f"\n*{self.book.global_settings.subtitle}*\n")
        
        # 序言
        if self.book.preface:
            lines.append("\n---\n")
            lines.append("# 序言\n")
            lines.append(self.book.preface)
        
        # 目录
        lines.append("\n---\n")
        lines.append("# 目录\n")
        for chapter in self.book.chapters:
            lines.append(f"\n## 第{chapter.chapter_id}章 {chapter.title}\n")
            for section in chapter.sections:
                lines.append(f"- {section.section_num}. {section.title}")
        
        # 正文
        for chapter in self.book.chapters:
            lines.append("\n---\n")
            lines.append(f"# 第{chapter.chapter_id}章 {chapter.title}\n")
            if chapter.subtitle:
                lines.append(f"*{chapter.subtitle}*\n")
            
            for section in chapter.sections:
                lines.append(f"\n## {section.section_num}. {section.title}\n")
                if section.content:
                    lines.append(section.content)
        
        # 后记
        if self.book.epilogue:
            lines.append("\n---\n")
            lines.append("# 后记\n")
            lines.append(self.book.epilogue)
        
        return "\n".join(lines)


def create_generator(bot_id: str = None, workflow_id: str = None) -> LifeStoryGenerator:
    """创建生成器实例"""
    return LifeStoryGenerator(bot_id=bot_id, workflow_id=workflow_id)


if __name__ == "__main__":
    print("LifeStory Generator initialized")

