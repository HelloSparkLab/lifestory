#!/usr/bin/env python3
"""
Coze 平台配置脚本
用于通过 API 创建和配置智能体、工作流

注意：部分功能可能需要在 Coze 网页端手动操作
"""

import json
import os
from pathlib import Path
from typing import Dict, List

from coze_client import CozeClient
from config import COZE_TOKEN


class CozeSetup:
    """
    Coze 平台配置助手
    
    功能：
    1. 创建 Bot（智能体）
    2. 配置提示词
    3. 创建工作流
    """
    
    def __init__(self, token: str = None):
        self.client = CozeClient(token=token or COZE_TOKEN)
        self.prompts_dir = Path(__file__).parent.parent / "coze-prompts"
    
    def load_prompt(self, name: str) -> str:
        """加载提示词文件"""
        filepath = self.prompts_dir / f"{name}.md"
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()
        return ""
    
    def print_setup_guide(self):
        """打印设置指南"""
        guide = """
╔══════════════════════════════════════════════════════════════╗
║          人生传记生成系统 - Coze 平台配置指南                  ║
╚══════════════════════════════════════════════════════════════╝

📋 概述
────────────────────────────────────────────────────────────────
本系统需要在 Coze 平台创建以下组件：

1️⃣  主工作流（完整流程）
    └── 包含所有节点的完整工作流

2️⃣  或者多个独立 Bot
    ├── 信息提取 Bot
    ├── 全局设定 Bot  
    ├── 章节大纲 Bot
    ├── 小节大纲 Bot
    ├── 正文生成 Bot
    └── 摘要更新 Bot


📌 方案一：创建工作流（推荐）
────────────────────────────────────────────────────────────────

步骤 1: 登录 Coze 平台
    访问: https://www.coze.cn
    进入: 项目开发 → 新建工作流

步骤 2: 创建工作流节点
    
    节点结构：
    ┌─────────────────────────────────────────────────────────┐
    │  开始节点                                                │
    │    ↓                                                    │
    │  [LLM] 01_信息提取 → protagonist_info                   │
    │    ↓                                                    │
    │  [LLM] 02_全局设定 → global_settings                    │
    │    ↓                                                    │
    │  [LLM] 03_章节大纲 → chapter_outline                    │
    │    ↓                                                    │
    │  [Code] 03b_章节提取 → chapters[]                       │
    │    ↓                                                    │
    │  [批处理] 遍历 chapters                                  │
    │    ├── [LLM] 04_小节大纲 → section_outline              │
    │    └── 收集输出 → section_outlines[]                    │
    │    ↓                                                    │
    │  [Code] 04b_小节提取 → sections[]                       │
    │    ↓                                                    │
    │  [批处理] 遍历 sections                                  │
    │    ├── [LLM] 05_小节正文 → section_content              │
    │    ├── [LLM] 07_摘要更新 → prev_summary                 │
    │    └── 收集输出 → section_contents[]                    │
    │    ↓                                                    │
    │  [LLM] 06_序言后记 → extra_content                      │
    │    ↓                                                    │
    │  结束节点 (输出完整书籍)                                  │
    └─────────────────────────────────────────────────────────┘

步骤 3: 配置每个 LLM 节点
    
    信息提取节点:
    - 系统提示词: 复制 01_信息提取prompt.md 内容
    - 输入变量: type, father_name, father_age, mother_name, mother_age, interview_text
    - 输出变量: protagonist_info
    
    全局设定节点:
    - 系统提示词: 复制 02_全局设定prompt.md 内容
    - 输入变量: protagonist_info, interview_text
    - 输出变量: global_settings
    
    (其他节点类似配置...)

步骤 4: 配置代码节点
    
    章节提取 (Python):
    - 复制 03b_大纲提取.py 或 03b_章节提取.py 内容
    - 输入: chapter_outline (字符串)
    - 输出: chapters (JSON数组)
    
    小节提取 (Python):
    - 复制 04b_小节提取.py 内容
    - 输入: section_outlines (字符串数组)
    - 输出: sections (JSON数组)

步骤 5: 配置批处理节点
    
    章节批处理:
    - 输入数组: chapters
    - 循环变量: current_chapter
    - 子节点: 04_小节大纲 LLM
    
    小节批处理:
    - 输入数组: sections
    - 循环变量: current_section
    - 子节点: 05_小节正文 LLM, 07_摘要更新 LLM

步骤 6: 发布工作流
    - 点击"发布"
    - 记录工作流 ID


📌 方案二：创建独立 Bot
────────────────────────────────────────────────────────────────

如果使用 Bot 而非工作流，需要创建一个综合 Bot：

步骤 1: 创建 Bot
    访问: https://www.coze.cn
    进入: 主页 → 创建 → 创建 Bot

步骤 2: 配置 Bot
    - 名称: 人生传记生成器
    - 描述: 根据访谈自动生成人生回忆录
    
步骤 3: 设置系统提示词
    将所有提示词整合为一个系统提示词，或使用多轮对话

步骤 4: 发布并获取 Bot ID
    - 点击发布
    - 在设置中找到 Bot ID


📌 获取 API 凭证
────────────────────────────────────────────────────────────────

1. 访问: https://www.coze.cn/open/docs
2. 进入: API 管理 → 创建令牌
3. 复制令牌到 config.py 或命令行参数


📌 运行程序
────────────────────────────────────────────────────────────────

# 使用工作流模式
python main.py --type 爸爸 --name 于永乐 --age 58 \\
    --interview 99_访谈示例.md \\
    --workflow-id YOUR_WORKFLOW_ID

# 使用 Bot 模式
python main.py --type 爸爸 --name 于永乐 --age 58 \\
    --interview 99_访谈示例.md \\
    --bot-id YOUR_BOT_ID


📌 提示词文件列表
────────────────────────────────────────────────────────────────
"""
        
        print(guide)
        
        # 列出提示词文件
        if self.prompts_dir.exists():
            print("可用的提示词文件:")
            for f in sorted(self.prompts_dir.glob("*.md")):
                print(f"  📄 {f.name}")
            print()
            
            print("Python 代码文件:")
            for f in sorted(self.prompts_dir.glob("*.py")):
                print(f"  🐍 {f.name}")
    
    def generate_workflow_config(self) -> Dict:
        """
        生成工作流配置
        （用于参考，实际创建需要在 Coze 网页端）
        """
        config = {
            "name": "人生传记生成工作流",
            "description": "根据访谈文本自动生成50万字人生回忆录",
            "nodes": [
                {
                    "id": "start",
                    "type": "start",
                    "inputs": [
                        {"name": "type", "type": "string", "description": "类型（爸爸/妈妈/爸妈）"},
                        {"name": "father_name", "type": "string", "description": "爸爸姓名"},
                        {"name": "father_age", "type": "number", "description": "爸爸年龄"},
                        {"name": "mother_name", "type": "string", "description": "妈妈姓名"},
                        {"name": "mother_age", "type": "number", "description": "妈妈年龄"},
                        {"name": "interview_text", "type": "string", "description": "访谈文本"}
                    ]
                },
                {
                    "id": "info_extract",
                    "type": "llm",
                    "name": "01_信息提取",
                    "prompt_file": "01_信息提取prompt.md",
                    "inputs": ["type", "father_name", "father_age", "mother_name", "mother_age", "interview_text"],
                    "outputs": ["protagonist_info"]
                },
                {
                    "id": "global_settings",
                    "type": "llm",
                    "name": "02_全局设定",
                    "prompt_file": "02_全局设定prompt.md",
                    "inputs": ["protagonist_info", "interview_text"],
                    "outputs": ["global_settings"]
                },
                {
                    "id": "chapter_outline",
                    "type": "llm",
                    "name": "03_章节大纲",
                    "prompt_file": "03_章节大纲prompt.md",
                    "inputs": ["protagonist_info", "global_settings", "interview_text"],
                    "outputs": ["chapter_outline"]
                },
                {
                    "id": "chapter_extract",
                    "type": "code",
                    "name": "03b_章节提取",
                    "code_file": "03b_大纲提取.py",
                    "inputs": ["chapter_outline"],
                    "outputs": ["book_info", "chapters"]
                },
                {
                    "id": "section_outline_batch",
                    "type": "batch",
                    "name": "章节批处理",
                    "input_array": "chapters",
                    "item_name": "current_chapter",
                    "sub_nodes": [
                        {
                            "id": "section_outline",
                            "type": "llm",
                            "name": "04_小节大纲",
                            "prompt_file": "04_小节大纲prompt.md",
                            "inputs": ["protagonist_info", "global_settings", "current_chapter", "interview_text"],
                            "outputs": ["section_outline"]
                        }
                    ],
                    "outputs": ["section_outlines"]
                },
                {
                    "id": "section_extract",
                    "type": "code",
                    "name": "04b_小节提取",
                    "code_file": "04b_小节提取.py",
                    "inputs": ["section_outlines", "chapters"],
                    "outputs": ["sections"]
                },
                {
                    "id": "content_batch",
                    "type": "batch",
                    "name": "小节批处理",
                    "input_array": "sections",
                    "item_name": "current_section",
                    "sub_nodes": [
                        {
                            "id": "section_content",
                            "type": "llm",
                            "name": "05_小节正文",
                            "prompt_file": "05_小节正文prompt.md",
                            "inputs": ["protagonist_info", "global_settings", "chapter_outline", "current_section", "prev_summary", "interview_text"],
                            "outputs": ["section_content"]
                        },
                        {
                            "id": "summary_update",
                            "type": "llm",
                            "name": "07_摘要更新",
                            "prompt_file": "07_摘要更新prompt.md",
                            "inputs": ["section_content", "prev_summary"],
                            "outputs": ["prev_summary"]
                        }
                    ],
                    "outputs": ["section_contents"]
                },
                {
                    "id": "preface_epilogue",
                    "type": "llm",
                    "name": "06_序言后记",
                    "prompt_file": "06_序言后记prompt.md",
                    "inputs": ["protagonist_info", "global_settings", "chapter_outline", "prev_summary"],
                    "outputs": ["extra_content"]
                },
                {
                    "id": "end",
                    "type": "end",
                    "outputs": ["book_info", "chapters", "sections", "section_contents", "extra_content"]
                }
            ],
            "edges": [
                {"from": "start", "to": "info_extract"},
                {"from": "info_extract", "to": "global_settings"},
                {"from": "global_settings", "to": "chapter_outline"},
                {"from": "chapter_outline", "to": "chapter_extract"},
                {"from": "chapter_extract", "to": "section_outline_batch"},
                {"from": "section_outline_batch", "to": "section_extract"},
                {"from": "section_extract", "to": "content_batch"},
                {"from": "content_batch", "to": "preface_epilogue"},
                {"from": "preface_epilogue", "to": "end"}
            ]
        }
        
        return config
    
    def export_workflow_config(self, filepath: str = "workflow_config.json"):
        """导出工作流配置为 JSON"""
        config = self.generate_workflow_config()
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 工作流配置已导出到: {filepath}")
        print("   请参考此配置在 Coze 网页端创建工作流")
    
    def test_api_connection(self):
        """测试 API 连接"""
        print("正在测试 Coze API 连接...")
        
        try:
            # 尝试创建一个会话来测试
            result = self.client.create_conversation()
            print(f"✅ API 连接成功!")
            print(f"   会话 ID: {result.get('id', 'N/A')}")
            return True
        except Exception as e:
            print(f"❌ API 连接失败: {e}")
            return False


def main():
    """主函数"""
    import sys
    
    setup = CozeSetup()
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        if cmd == "guide":
            setup.print_setup_guide()
        elif cmd == "export":
            filepath = sys.argv[2] if len(sys.argv) > 2 else "workflow_config.json"
            setup.export_workflow_config(filepath)
        elif cmd == "test":
            setup.test_api_connection()
        else:
            print(f"未知命令: {cmd}")
            print("可用命令: guide, export, test")
    else:
        # 默认显示指南
        setup.print_setup_guide()


if __name__ == "__main__":
    main()

