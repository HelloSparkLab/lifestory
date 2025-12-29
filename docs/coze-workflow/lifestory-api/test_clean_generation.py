#!/usr/bin/env python3
"""
测试优化后的生成效果 - 验证内容清理
"""

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path

# 导入优化后的模块
from autobiography_system import (
    CozeClient, SYSTEM_PROMPT, USER_PROMPT_TEMPLATE,
    INTERVIEW_MATERIAL, CHAPTER_STRUCTURE
)
from ebook_book_style import generate_book_style_html, clean_markdown_content

OUTPUT_DIR = Path(__file__).parent / "output"


async def test_one_section():
    """测试生成一个小节"""
    print("🧪 测试优化后的生成效果")
    print("=" * 60)
    
    client = CozeClient()
    
    # 取第1章第1节测试
    chapter = CHAPTER_STRUCTURE[0]
    section = chapter["sections"][0]
    
    print(f"📝 生成: 第{chapter['chapter_num']}章 第{section['num']}节《{section['title']}》")
    
    # 构建提示词
    prompt = SYSTEM_PROMPT + "\n\n" + USER_PROMPT_TEMPLATE.format(
        chapter_num=chapter["chapter_num"],
        chapter_title=chapter["title"],
        section_num=section["num"],
        section_title=section["title"],
        time_period=chapter["time_period"],
        section_focus=section.get("focus", ""),
        context="这是第一节，没有上文。",
        interview_excerpt=INTERVIEW_MATERIAL[:800]
    )
    
    print("⏳ 调用API生成中...")
    content = await client.generate(prompt)
    
    if not content:
        print("❌ 生成失败")
        return
    
    # 原始内容检查
    print("\n📊 原始内容分析:")
    has_word_count = bool(re.search(r'本节约.*字', content))
    has_now = bool(re.search(r'如今.*俺.*老', content))
    has_next = bool(re.search(r'下一节.*讲', content))
    
    print(f"  - 字数标注: {'❌ 有' if has_word_count else '✅ 无'}")
    print(f"  - 跳出情景: {'❌ 有' if has_now else '✅ 无'}")
    print(f"  - 预告下节: {'❌ 有' if has_next else '✅ 无'}")
    
    # 清理后内容
    cleaned = clean_markdown_content(content)
    
    print("\n📊 清理后内容分析:")
    has_word_count2 = bool(re.search(r'本节约.*字', cleaned))
    has_now2 = bool(re.search(r'如今.*俺.*老', cleaned))
    has_next2 = bool(re.search(r'下一节.*讲', cleaned))
    
    print(f"  - 字数标注: {'❌ 有' if has_word_count2 else '✅ 无'}")
    print(f"  - 跳出情景: {'❌ 有' if has_now2 else '✅ 无'}")
    print(f"  - 预告下节: {'❌ 有' if has_next2 else '✅ 无'}")
    
    word_count = len(re.findall(r'[\u4e00-\u9fa5]', cleaned))
    print(f"  - 字数: {word_count}")
    
    # 保存测试结果
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存原始内容
    with open(OUTPUT_DIR / f"test_raw_{timestamp}.md", "w") as f:
        f.write(content)
    
    # 保存清理后内容
    with open(OUTPUT_DIR / f"test_cleaned_{timestamp}.md", "w") as f:
        f.write(cleaned)
    
    # 生成HTML
    chapters = [{
        "chapter_num": 1,
        "title": chapter["title"],
        "time_period": chapter["time_period"],
        "sections": [{
            "section_num": 1,
            "title": section["title"],
            "content": cleaned,
            "word_count": word_count
        }]
    }]
    
    html = generate_book_style_html(
        book_title="于永乐自传",
        subtitle="测试章节",
        protagonist_name="于永乐",
        chapters=chapters
    )
    
    html_path = OUTPUT_DIR / f"test_result_{timestamp}.html"
    with open(html_path, "w") as f:
        f.write(html)
    
    print(f"\n✅ 测试完成！")
    print(f"📁 原始内容: output/test_raw_{timestamp}.md")
    print(f"📁 清理后: output/test_cleaned_{timestamp}.md")
    print(f"📁 HTML预览: output/test_result_{timestamp}.html")
    
    # 打印内容片段
    print(f"\n📖 内容预览 (前1500字):")
    print("-" * 60)
    print(cleaned[:1500])
    print("-" * 60)
    print("...(更多内容请查看文件)")


if __name__ == "__main__":
    asyncio.run(test_one_section())

