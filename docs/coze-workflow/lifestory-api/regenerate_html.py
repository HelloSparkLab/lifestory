#!/usr/bin/env python3
"""
重新生成HTML电子书
使用最新的书本样式模板
"""

import json
from pathlib import Path
from datetime import datetime
from ebook_book_style import generate_book_style_html

OUTPUT_DIR = Path(__file__).parent / "output"

def main():
    # 读取最新的数据
    data_file = OUTPUT_DIR / "optimized_data_20251228_174329.json"
    
    print(f"📖 读取数据: {data_file}")
    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    chapters = data.get("chapters", [])
    stats = data.get("stats", {})
    context = data.get("context", {})
    
    print(f"   章节数: {len(chapters)}")
    print(f"   总字数: {stats.get('total_words', 0):,}")
    
    # 生成新的HTML
    html = generate_book_style_html(
        book_title="父亲的山河岁月",
        subtitle="一个普通人的不平凡一生",
        protagonist_name="鹤炜",
        chapters=chapters,
        context_summary=context.get("rolling_summary", "")
    )
    
    # 保存
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"book_style_{timestamp}.html"
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"\n✅ 电子书已生成: {output_path}")
    print(f"\n🌐 请在浏览器中打开查看")


if __name__ == "__main__":
    main()

