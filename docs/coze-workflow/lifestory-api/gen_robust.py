#!/usr/bin/env python3
"""
健壮的8章自传生成器 - 支持断点续传
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime

from autobiography_system import AutobiographyGenerator, CHAPTER_STRUCTURE
from ebook_book_style import generate_book_style_html

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)
PROGRESS_FILE = OUTPUT_DIR / "generation_progress.json"


def load_progress():
    """加载进度"""
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, 'r') as f:
            return json.load(f)
    return {"completed_chapters": [], "chapters_data": [], "total_words": 0}


def save_progress(progress):
    """保存进度"""
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)
    print(f"💾 进度已保存")


async def generate_all_chapters(start_chapter=1):
    """生成所有章节"""
    print("=" * 70)
    print("🚀 开始生成《于永乐自传》")
    print("=" * 70)
    
    # 加载进度
    progress = load_progress()
    completed = set(progress.get("completed_chapters", []))
    chapters_data = progress.get("chapters_data", [])
    total_words = progress.get("total_words", 0)
    
    generator = AutobiographyGenerator()
    
    for i, chapter in enumerate(CHAPTER_STRUCTURE, 1):
        if i < start_chapter:
            continue
            
        if i in completed:
            print(f"\n⏭️ 第{i}章已完成，跳过")
            continue
        
        print(f"\n{'=' * 70}")
        print(f"📖 第{i}章: {chapter['title']}")
        print(f"   时间段: {chapter['time_period']}")
        print("=" * 70)
        
        try:
            # 生成章节
            chapter_data = await generator.generate_chapter(chapter)
            
            # 更新进度
            chapters_data.append(chapter_data)
            chapter_words = sum(s.get('word_count', 0) for s in chapter_data.get('sections', []))
            total_words += chapter_words
            completed.add(i)
            
            print(f"\n✅ 第{i}章完成！共 {chapter_words:,} 字")
            
            # 保存进度
            progress = {
                "completed_chapters": list(completed),
                "chapters_data": chapters_data,
                "total_words": total_words,
                "last_update": datetime.now().isoformat()
            }
            save_progress(progress)
            
            # 每章生成后保存单独的文件
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            chapter_file = OUTPUT_DIR / f"chapter{i}_{timestamp}.json"
            with open(chapter_file, 'w') as f:
                json.dump(chapter_data, f, ensure_ascii=False, indent=2)
            print(f"📁 章节文件: {chapter_file}")
            
        except Exception as e:
            print(f"\n❌ 第{i}章生成失败: {e}")
            print("💾 已保存当前进度，可稍后继续")
            save_progress(progress)
            raise
    
    # 生成最终文件
    print("\n" + "=" * 70)
    print("📚 生成最终文件...")
    print("=" * 70)
    
    # 按章节排序
    sorted_chapters = sorted(chapters_data, key=lambda x: x.get('chapter_num', 0))
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存JSON
    json_path = OUTPUT_DIR / f"autobiography_complete_{timestamp}.json"
    with open(json_path, 'w') as f:
        json.dump({
            'title': '于永乐自传',
            'protagonist': '于永乐',
            'total_chapters': len(sorted_chapters),
            'total_words': total_words,
            'generated_at': timestamp,
            'chapters': sorted_chapters
        }, f, ensure_ascii=False, indent=2)
    
    # 生成HTML
    html = generate_book_style_html(
        book_title='于永乐自传',
        subtitle='一个普通中国农民的人生故事',
        protagonist_name='于永乐',
        chapters=sorted_chapters
    )
    
    html_path = OUTPUT_DIR / f"autobiography_complete_{timestamp}.html"
    with open(html_path, 'w') as f:
        f.write(html)
    
    # 打印总结
    print("\n" + "=" * 70)
    print("🎉 自传生成完成！")
    print("=" * 70)
    print(f"📊 总章数: {len(sorted_chapters)} 章")
    print(f"📊 总字数: {total_words:,} 字")
    print(f"📁 JSON: {json_path}")
    print(f"📁 HTML: {html_path}")
    print(f"🌐 预览: http://localhost:8080/{html_path.name}")
    
    # 清理进度文件
    if PROGRESS_FILE.exists():
        PROGRESS_FILE.unlink()


if __name__ == "__main__":
    start = 1
    if len(sys.argv) > 1:
        try:
            start = int(sys.argv[1])
            print(f"从第{start}章开始生成")
        except:
            pass
    
    asyncio.run(generate_all_chapters(start))

