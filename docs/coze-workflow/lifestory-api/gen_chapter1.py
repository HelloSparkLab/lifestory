#!/usr/bin/env python3
"""生成第一章完整内容"""

import asyncio
from autobiography_system import AutobiographyGenerator, CHAPTER_STRUCTURE
from ebook_book_style import generate_book_style_html
from pathlib import Path
from datetime import datetime
import json

OUTPUT_DIR = Path(__file__).parent / "output"

async def main():
    print('🚀 开始生成第一章《雪夜降生》')
    print('=' * 60)
    
    generator = AutobiographyGenerator()
    chapter = CHAPTER_STRUCTURE[0]
    
    # 生成第一章
    chapter_data = await generator.generate_chapter(chapter)
    
    # 计算总字数
    total_words = sum(s['word_count'] for s in chapter_data['sections'])
    print(f'\n📊 第一章总字数: {total_words:,}')
    
    # 保存JSON
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    json_path = OUTPUT_DIR / f'chapter1_{timestamp}.json'
    with open(json_path, 'w') as f:
        json.dump({'chapters': [chapter_data]}, f, ensure_ascii=False, indent=2)
    
    # 生成HTML
    html = generate_book_style_html(
        book_title='于永乐自传',
        subtitle='第一章预览',
        protagonist_name='于永乐',
        chapters=[chapter_data]
    )
    
    html_path = OUTPUT_DIR / f'chapter1_{timestamp}.html'
    with open(html_path, 'w') as f:
        f.write(html)
    
    print(f'\n✅ 生成完成！')
    print(f'📁 JSON: {json_path}')
    print(f'📁 HTML: {html_path}')
    print(f'🌐 预览: http://localhost:8080/{html_path.name}')

if __name__ == "__main__":
    asyncio.run(main())

