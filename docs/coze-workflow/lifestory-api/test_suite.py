#!/usr/bin/env python3
"""
自动化测试套件
测试传记生成系统的各个模块
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from datetime import datetime

# 添加项目路径
PROJECT_DIR = Path(__file__).parent
sys.path.insert(0, str(PROJECT_DIR))


# ========================================
# 测试结果
# ========================================

class TestResult:
    """测试结果"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.start_time = None
        self.end_time = None
    
    def add_pass(self, name):
        self.passed += 1
        print(f"  ✅ {name}")
    
    def add_fail(self, name, error):
        self.failed += 1
        self.errors.append((name, str(error)))
        print(f"  ❌ {name}: {error}")
    
    def summary(self):
        duration = (self.end_time - self.start_time).total_seconds()
        total = self.passed + self.failed
        
        print("\n" + "=" * 50)
        print("测试结果汇总")
        print("=" * 50)
        print(f"总计: {total} 项测试")
        print(f"通过: {self.passed} ✅")
        print(f"失败: {self.failed} ❌")
        print(f"耗时: {duration:.2f} 秒")
        
        if self.errors:
            print("\n失败详情:")
            for name, error in self.errors:
                print(f"  • {name}: {error}")
        
        print("=" * 50)
        return self.failed == 0


# ========================================
# 测试用例
# ========================================

def test_imports(result: TestResult):
    """测试模块导入"""
    print("\n--- 测试模块导入 ---")
    
    modules = [
        ("config", "配置模块"),
        ("prompts_optimized", "提示词模块"),
        ("ebook_template_v2", "电子书模板v2"),
        ("advanced_generator", "高级生成器"),
        ("multi_agent_framework", "多智能体框架"),
        ("knowledge_base", "知识库模块"),
        ("content_analyzer", "内容分析器"),
        ("chapter_templates", "章节模板"),
        ("coze_workflow_client", "工作流客户端")
    ]
    
    for module_name, description in modules:
        try:
            __import__(module_name)
            result.add_pass(f"导入 {description}")
        except Exception as e:
            result.add_fail(f"导入 {description}", e)


def test_prompts(result: TestResult):
    """测试提示词"""
    print("\n--- 测试提示词 ---")
    
    try:
        from prompts_optimized import get_prompt
        
        stages = [
            "info_extract", "global_settings", "chapter_outline",
            "section_outline", "content_generate", "summary_update",
            "preface_epilogue"
        ]
        
        for stage in stages:
            try:
                prompt = get_prompt(stage,
                    protagonist_type="爸爸",
                    protagonist_name="于永乐",
                    protagonist_age=58,
                    interview_text="测试",
                    protagonist_info="测试",
                    global_settings="测试",
                    chapter_num=1,
                    chapter_title="测试",
                    chapter_info="测试",
                    global_settings_summary="测试",
                    interview_excerpts="测试",
                    section_info="测试",
                    context_summary="测试",
                    available_materials="测试",
                    new_content="测试",
                    previous_summary="测试",
                    book_summary="测试"
                )
                if len(prompt) > 100:
                    result.add_pass(f"提示词 {stage} ({len(prompt)}字符)")
                else:
                    result.add_fail(f"提示词 {stage}", "内容过短")
            except Exception as e:
                result.add_fail(f"提示词 {stage}", e)
    except Exception as e:
        result.add_fail("提示词模块", e)


def test_ebook_template(result: TestResult):
    """测试电子书模板"""
    print("\n--- 测试电子书模板 ---")
    
    try:
        from ebook_template_v2 import generate_ebook_html_v2
        
        test_chapters = [
            {
                "title": "测试章节",
                "time_period": "2024年",
                "sections": [
                    {"title": "测试子节", "content": "这是测试内容。" * 100}
                ]
            }
        ]
        
        html = generate_ebook_html_v2(
            book_title="测试书名",
            subtitle="测试副标题",
            protagonist_name="测试人",
            chapters=test_chapters,
            preface="测试序言",
            epilogue="测试后记"
        )
        
        if len(html) > 5000 and "<!DOCTYPE html>" in html:
            result.add_pass(f"电子书模板生成 ({len(html)}字符)")
        else:
            result.add_fail("电子书模板生成", "HTML内容不完整")
        
        # 检查关键元素
        if "测试书名" in html:
            result.add_pass("书名渲染正确")
        else:
            result.add_fail("书名渲染", "书名未找到")
            
    except Exception as e:
        result.add_fail("电子书模板", e)


def test_knowledge_base(result: TestResult):
    """测试知识库"""
    print("\n--- 测试知识库 ---")
    
    try:
        from knowledge_base import KnowledgeBase
        
        # 创建临时知识库
        kb = KnowledgeBase("output/test_kb")
        
        # 测试添加访谈
        count = kb.add_interview("这是测试访谈内容。这是第二段。\n\n这是第三段。")
        if count > 0:
            result.add_pass(f"添加访谈 ({count}段)")
        else:
            result.add_fail("添加访谈", "未添加任何段落")
        
        # 测试添加人物
        kb.add_character("测试人物", "这是测试人物描述", "测试关系")
        result.add_pass("添加人物")
        
        # 测试搜索
        results = kb.search_relevant_content("测试", top_k=3)
        if len(results) > 0:
            result.add_pass(f"搜索功能 ({len(results)}结果)")
        else:
            result.add_fail("搜索功能", "未返回结果")
        
        # 测试统计
        stats = kb.get_statistics()
        if stats["interview_count"] > 0:
            result.add_pass("统计功能")
        else:
            result.add_fail("统计功能", "统计数据错误")
            
    except Exception as e:
        result.add_fail("知识库", e)


def test_content_analyzer(result: TestResult):
    """测试内容分析器"""
    print("\n--- 测试内容分析器 ---")
    
    try:
        from content_analyzer import ContentAnalyzer
        
        analyzer = ContentAnalyzer()
        
        test_text = """
        那是1966年的一个雪夜，我出生在山东章丘的于家庄。
        父亲在外面焦急地等待，听到我的第一声啼哭时，他高兴得手都发抖。
        "是个小子！"接生婆喊道。
        那时候的日子虽然清苦，但也有别样的温暖。
        """
        
        result_data = analyzer.analyze(test_text, "1966年")
        
        # 测试情感分析
        if "emotion" in result_data:
            result.add_pass(f"情感分析 (主情感: {result_data['emotion']['primary']})")
        else:
            result.add_fail("情感分析", "缺少emotion字段")
        
        # 测试风格检查
        if "style" in result_data:
            result.add_pass(f"风格检查 (分数: {result_data['style']['score']})")
        else:
            result.add_fail("风格检查", "缺少style字段")
        
        # 测试总分
        if "overall_score" in result_data:
            result.add_pass(f"综合评分 ({result_data['overall_score']}/100)")
        else:
            result.add_fail("综合评分", "缺少overall_score字段")
            
    except Exception as e:
        result.add_fail("内容分析器", e)


def test_chapter_templates(result: TestResult):
    """测试章节模板"""
    print("\n--- 测试章节模板 ---")
    
    try:
        from chapter_templates import CHAPTER_TEMPLATES, get_chapter_template, get_section_template
        
        # 测试章节数量
        if len(CHAPTER_TEMPLATES) == 8:
            result.add_pass("8章模板存在")
        else:
            result.add_fail("章节模板", f"期望8章，实际{len(CHAPTER_TEMPLATES)}章")
        
        # 测试每章子节数量
        for chapter in CHAPTER_TEMPLATES:
            if len(chapter.sections) >= 10:
                result.add_pass(f"第{chapter.chapter_num}章子节 ({len(chapter.sections)}节)")
            else:
                result.add_fail(f"第{chapter.chapter_num}章子节", f"期望>=10节，实际{len(chapter.sections)}节")
        
        # 测试获取函数
        template = get_chapter_template(1)
        if template.title == "雪夜出生的鹤炜":
            result.add_pass("获取章节模板")
        else:
            result.add_fail("获取章节模板", "标题不匹配")
        
        section = get_section_template(1, 1)
        if section.title == "雪夜降生":
            result.add_pass("获取子节模板")
        else:
            result.add_fail("获取子节模板", "标题不匹配")
            
    except Exception as e:
        result.add_fail("章节模板", e)


def test_advanced_generator(result: TestResult):
    """测试高级生成器"""
    print("\n--- 测试高级生成器 ---")
    
    try:
        from advanced_generator import (
            GenerationConfig, GenerationProgress, 
            ProgressDisplay, QualityChecker, CheckpointManager
        )
        
        # 测试配置
        config = GenerationConfig()
        if config.target_chapters == 8:
            result.add_pass("生成配置")
        else:
            result.add_fail("生成配置", "默认章节数不是8")
        
        # 测试进度
        progress = GenerationProgress()
        progress.stage = "测试"
        progress.total_words = 50000
        progress_dict = progress.to_dict()
        if progress_dict["total_words"] == 50000:
            result.add_pass("进度追踪")
        else:
            result.add_fail("进度追踪", "字数不匹配")
        
        # 测试质量检查
        checker = QualityChecker(config)
        check_result = checker.check_section("测试内容" * 1000)  # 约4000字
        if not check_result["passed"]:  # 应该不通过（字数不足）
            result.add_pass("质量检查-字数不足")
        else:
            result.add_fail("质量检查", "未检测到字数不足")
        
        # 测试检查点管理
        checkpoint = CheckpointManager("output/test_checkpoints")
        checkpoint.save("test_interview", {"test": "data"})
        if checkpoint.exists("test_interview"):
            result.add_pass("检查点保存/检测")
        else:
            result.add_fail("检查点", "保存后未检测到")
        
        checkpoint.clear("test_interview")
        if not checkpoint.exists("test_interview"):
            result.add_pass("检查点清除")
        else:
            result.add_fail("检查点清除", "清除后仍存在")
            
    except Exception as e:
        result.add_fail("高级生成器", e)


async def test_multi_agent_framework(result: TestResult):
    """测试多智能体框架"""
    print("\n--- 测试多智能体框架 ---")
    
    try:
        from multi_agent_framework import (
            AgentRole, AgentMessage, MultiAgentSystem,
            InterviewerAgent, MemoryCuratorAgent
        )
        
        # 测试角色枚举
        roles = list(AgentRole)
        if len(roles) >= 5:
            result.add_pass(f"智能体角色 ({len(roles)}种)")
        else:
            result.add_fail("智能体角色", f"角色数量不足")
        
        # 测试消息创建
        msg = AgentMessage(
            sender=AgentRole.INTERVIEWER,
            receiver=AgentRole.MEMORY_CURATOR,
            content={"test": "data"},
            message_type="task"
        )
        if msg.sender == AgentRole.INTERVIEWER:
            result.add_pass("消息创建")
        else:
            result.add_fail("消息创建", "发送者不匹配")
        
        # 测试系统创建
        system = MultiAgentSystem()
        if system.coordinator is not None:
            result.add_pass("多智能体系统创建")
        else:
            result.add_fail("多智能体系统", "协调者未创建")
            
    except Exception as e:
        result.add_fail("多智能体框架", e)


def test_file_outputs(result: TestResult):
    """测试文件输出"""
    print("\n--- 测试文件输出 ---")
    
    output_dir = PROJECT_DIR / "output"
    
    # 检查输出目录
    if output_dir.exists():
        result.add_pass("输出目录存在")
    else:
        result.add_fail("输出目录", "目录不存在")
        return
    
    # 检查HTML文件
    html_files = list(output_dir.glob("*.html"))
    if len(html_files) > 0:
        result.add_pass(f"HTML文件 ({len(html_files)}个)")
    else:
        result.add_fail("HTML文件", "无HTML输出")
    
    # 检查JSON文件
    json_files = list(output_dir.glob("*.json"))
    if len(json_files) > 0:
        result.add_pass(f"JSON文件 ({len(json_files)}个)")
    else:
        result.add_fail("JSON文件", "无JSON输出")
    
    # 验证JSON格式
    for json_file in json_files[:1]:  # 只检查第一个
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "chapters" in data or "title" in data:
                result.add_pass(f"JSON格式验证 ({json_file.name})")
            else:
                result.add_fail(f"JSON格式", "缺少必要字段")
        except Exception as e:
            result.add_fail(f"JSON解析", str(e))


def test_coze_client(result: TestResult):
    """测试Coze客户端"""
    print("\n--- 测试Coze客户端 ---")
    
    try:
        from coze_workflow_client import (
            CozeWorkflowClient, CozeChatClient, 
            BiographyWorkflowClient, WorkflowStatus
        )
        
        # 测试状态枚举
        statuses = list(WorkflowStatus)
        if len(statuses) >= 3:
            result.add_pass("工作流状态枚举")
        else:
            result.add_fail("工作流状态", "状态数量不足")
        
        # 测试客户端创建
        workflow_client = CozeWorkflowClient("test_token")
        if workflow_client.token == "test_token":
            result.add_pass("工作流客户端创建")
        else:
            result.add_fail("工作流客户端", "token不匹配")
        
        # 测试传记客户端
        bio_client = BiographyWorkflowClient("test_token")
        result.add_pass("传记工作流客户端创建")
        
    except Exception as e:
        result.add_fail("Coze客户端", e)


# ========================================
# 主函数
# ========================================

def main():
    """运行所有测试"""
    print("=" * 50)
    print("人生传记生成系统 - 自动化测试")
    print("=" * 50)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    result = TestResult()
    result.start_time = datetime.now()
    
    # 运行测试
    test_imports(result)
    test_prompts(result)
    test_ebook_template(result)
    test_knowledge_base(result)
    test_content_analyzer(result)
    test_chapter_templates(result)
    test_advanced_generator(result)
    asyncio.run(test_multi_agent_framework(result))
    test_file_outputs(result)
    test_coze_client(result)
    
    result.end_time = datetime.now()
    
    # 输出结果
    success = result.summary()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())

