"""
提示词管理
加载和格式化各阶段的提示词模板
"""

import os
from typing import Dict, Any
from pathlib import Path


# 提示词模板目录（相对于项目根目录）
PROMPTS_DIR = Path(__file__).parent.parent / "coze-prompts"


class PromptManager:
    """
    提示词管理器
    
    负责加载和格式化各阶段的提示词
    """
    
    def __init__(self, prompts_dir: str = None):
        """
        初始化
        
        Args:
            prompts_dir: 提示词目录路径
        """
        self.prompts_dir = Path(prompts_dir) if prompts_dir else PROMPTS_DIR
        self._cache = {}
    
    def load_prompt(self, prompt_name: str) -> str:
        """
        加载提示词文件
        
        Args:
            prompt_name: 提示词名称（不含.md后缀）
            
        Returns:
            提示词内容
        """
        if prompt_name in self._cache:
            return self._cache[prompt_name]
        
        # 尝试多种文件名格式
        possible_files = [
            f"{prompt_name}.md",
            f"{prompt_name}prompt.md",
            f"{prompt_name}_prompt.md",
        ]
        
        for filename in possible_files:
            filepath = self.prompts_dir / filename
            if filepath.exists():
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                self._cache[prompt_name] = content
                return content
        
        raise FileNotFoundError(f"Prompt file not found: {prompt_name}")
    
    def format_prompt(self, prompt_name: str, variables: Dict[str, Any]) -> str:
        """
        加载并格式化提示词
        
        Args:
            prompt_name: 提示词名称
            variables: 变量字典，用于替换 {{variable}} 占位符
            
        Returns:
            格式化后的提示词
        """
        template = self.load_prompt(prompt_name)
        
        # 替换变量
        for key, value in variables.items():
            placeholder = "{{" + key + "}}"
            if isinstance(value, (dict, list)):
                import json
                value = json.dumps(value, ensure_ascii=False, indent=2)
            template = template.replace(placeholder, str(value))
        
        return template
    
    # ============ 各阶段提示词 ============
    
    def get_info_extraction_prompt(
        self,
        type_: str,
        father_name: str = "",
        father_age: int = 0,
        mother_name: str = "",
        mother_age: int = 0,
        interview_text: str = ""
    ) -> str:
        """
        获取信息提取提示词
        
        Args:
            type_: 类型（爸爸/妈妈/爸妈）
            father_name: 爸爸姓名
            father_age: 爸爸年龄
            mother_name: 妈妈姓名
            mother_age: 妈妈年龄
            interview_text: 访谈文本
        """
        return self.format_prompt("01_信息提取", {
            "type": type_,
            "father_name": father_name,
            "father_age": father_age,
            "mother_name": mother_name,
            "mother_age": mother_age,
            "interview_text": interview_text
        })
    
    def get_global_settings_prompt(
        self,
        protagonist_info: str,
        interview_text: str
    ) -> str:
        """
        获取全局设定提示词
        
        Args:
            protagonist_info: 主人公信息（Markdown）
            interview_text: 访谈文本
        """
        return self.format_prompt("02_全局设定", {
            "protagonist_info": protagonist_info,
            "interview_text": interview_text
        })
    
    def get_chapter_outline_prompt(
        self,
        protagonist_info: str,
        global_settings: str,
        interview_text: str
    ) -> str:
        """
        获取章节大纲提示词
        
        Args:
            protagonist_info: 主人公信息
            global_settings: 全局设定
            interview_text: 访谈文本
        """
        return self.format_prompt("03_章节大纲", {
            "protagonist_info": protagonist_info,
            "global_settings": global_settings,
            "interview_text": interview_text
        })
    
    def get_section_outline_prompt(
        self,
        protagonist_info: str,
        global_settings: str,
        current_chapter: Dict,
        interview_text: str
    ) -> str:
        """
        获取小节大纲提示词
        
        Args:
            protagonist_info: 主人公信息
            global_settings: 全局设定
            current_chapter: 当前章节信息
            interview_text: 访谈文本
        """
        return self.format_prompt("04_小节大纲", {
            "protagonist_info": protagonist_info,
            "global_settings": global_settings,
            "current_chapter": current_chapter,
            "interview_text": interview_text
        })
    
    def get_section_content_prompt(
        self,
        protagonist_info: str,
        global_settings: str,
        chapter_outline: str,
        current_section: Dict,
        prev_summary: str,
        interview_text: str
    ) -> str:
        """
        获取小节正文提示词
        
        Args:
            protagonist_info: 主人公信息
            global_settings: 全局设定
            chapter_outline: 章节大纲
            current_section: 当前小节信息
            prev_summary: 前文摘要
            interview_text: 访谈文本
        """
        return self.format_prompt("05_小节正文", {
            "protagonist_info": protagonist_info,
            "global_settings": global_settings,
            "chapter_outline": chapter_outline,
            "current_section": current_section,
            "prev_summary": prev_summary,
            "interview_text": interview_text
        })
    
    def get_preface_epilogue_prompt(
        self,
        protagonist_info: str,
        global_settings: str,
        chapter_outline: str,
        book_summary: str
    ) -> str:
        """
        获取序言后记提示词
        
        Args:
            protagonist_info: 主人公信息
            global_settings: 全局设定
            chapter_outline: 章节大纲
            book_summary: 全书摘要
        """
        return self.format_prompt("06_序言后记", {
            "protagonist_info": protagonist_info,
            "global_settings": global_settings,
            "chapter_outline": chapter_outline,
            "book_summary": book_summary
        })
    
    def get_summary_update_prompt(
        self,
        section_content: str,
        prev_summary: str
    ) -> str:
        """
        获取摘要更新提示词
        
        Args:
            section_content: 刚生成的小节内容
            prev_summary: 之前的摘要
        """
        return self.format_prompt("07_摘要更新", {
            "section_content": section_content,
            "prev_summary": prev_summary
        })


# 内置的系统提示词（用于没有独立提示词文件的情况）
SYSTEM_PROMPTS = {
    "info_extraction": """你是一位专业的口述史整理专家和传记作家，擅长从访谈文本中提取关键信息。

你的任务是从访谈中提取以下信息：
1. 主人公基本信息（姓名、年龄、出生地等）
2. 家庭成员信息
3. 人生时间线
4. 关键人物
5. 金句摘录
6. 贯穿主题

对于访谈中未明确提及的信息，你需要：
- 基于已知信息进行合理推理
- 根据时代背景进行历史还原
- 明确标注信息来源（[访谈] / [推理] / [补充]）""",

    "global_settings": """你是一位资深的文学编辑和传记策划人。

根据主人公信息和访谈内容，生成本书的全局写作设定，包括：
1. 书籍信息（书名、副标题等）
2. 写作风格（叙事视角、语言风格等）
3. 情感框架
4. 主题元素
5. 写作原则""",

    "chapter_outline": """你是一位经验丰富的传记作家。

根据主人公信息和全局设定，规划8个章节的大纲：
1. 按时间顺序划分人生阶段
2. 每章确定时间跨度、核心主题
3. 提取相关的访谈素材
4. 编写章节摘要""",

    "section_content": """你是一位才华横溢的传记作家。

根据小节大纲，生成5000-6000字的正文内容：
1. 遵循全局写作设定
2. 保持与前文的连贯性
3. 丰富的场景描写和情感刻画
4. 适当的对话内容"""
}


def get_prompt_manager() -> PromptManager:
    """获取提示词管理器单例"""
    return PromptManager()


if __name__ == "__main__":
    # 测试
    pm = PromptManager()
    print(f"Prompts directory: {pm.prompts_dir}")
    
    # 列出可用的提示词文件
    if pm.prompts_dir.exists():
        for f in pm.prompts_dir.glob("*.md"):
            print(f"  - {f.name}")

