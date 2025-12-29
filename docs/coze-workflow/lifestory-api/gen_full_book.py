#!/usr/bin/env python3
"""
生成完整的8章自传
"""

import asyncio
import json
from pathlib import Path
from datetime import datetime

# 导入生成器
from autobiography_system import AutobiographyGenerator, CHAPTER_STRUCTURE
from ebook_book_style import generate_book_style_html

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


async def generate_full_book():
    """生成完整的8章自传"""
    print("=" * 70)
    print("🚀 开始生成《于永乐自传》完整8章")
    print("=" * 70)
    
    generator = AutobiographyGenerator()
    all_chapters = []
    total_words = 0
    
    for i, chapter in enumerate(CHAPTER_STRUCTURE, 1):
        print(f"\n{'=' * 70}")
        print(f"📖 第{i}章: {chapter['title']}")
        print(f"   时间段: {chapter['time_period']}")
        print("=" * 70)
        
        # 生成章节
        chapter_data = await generator.generate_chapter(chapter)
        all_chapters.append(chapter_data)
        
        # 统计字数
        chapter_words = sum(s['word_count'] for s in chapter_data['sections'])
        total_words += chapter_words
        print(f"\n✅ 第{i}章完成！共 {chapter_words:,} 字")
        
        # 每章生成后保存进度
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        progress_path = OUTPUT_DIR / f"progress_ch{i}_{timestamp}.json"
        with open(progress_path, 'w', encoding='utf-8') as f:
            json.dump({
                'completed_chapters': i,
                'total_words': total_words,
                'chapters': all_chapters
            }, f, ensure_ascii=False, indent=2)
        print(f"💾 进度已保存: {progress_path}")
    
    # 生成最终文件
    print("\n" + "=" * 70)
    print("📚 生成最终文件...")
    print("=" * 70)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存JSON
    json_path = OUTPUT_DIR / f"full_autobiography_{timestamp}.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({
            'title': '于永乐自传',
            'protagonist': '于永乐',
            'total_chapters': len(all_chapters),
            'total_words': total_words,
            'generated_at': timestamp,
            'chapters': all_chapters
        }, f, ensure_ascii=False, indent=2)
    
    # 生成HTML
    html = generate_book_style_html(
        book_title='于永乐自传',
        subtitle='一个普通中国农民的人生故事',
        protagonist_name='于永乐',
        chapters=all_chapters
    )
    
    html_path = OUTPUT_DIR / f"full_autobiography_{timestamp}.html"
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    # 打印总结
    print("\n" + "=" * 70)
    print("🎉 自传生成完成！")
    print("=" * 70)
    print(f"📊 总章数: {len(all_chapters)} 章")
    print(f"📊 总字数: {total_words:,} 字")
    print(f"📁 JSON: {json_path}")
    print(f"📁 HTML: {html_path}")
    print(f"🌐 预览: http://localhost:8080/{html_path.name}")


if __name__ == "__main__":
    asyncio.run(generate_full_book())

