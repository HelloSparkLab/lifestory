#!/usr/bin/env python3
"""
于永乐自传 - 完整8章生成脚本
=====================================

生成完整的50万字自传：
- 8章 × 10节 × 约6250字 = 500,000字
- 预计耗时：约90分钟

用法：
    python3 generate_full_autobiography.py           # 生成全部8章
    python3 generate_full_autobiography.py --chapter 2  # 只生成第2章
    python3 generate_full_autobiography.py --resume     # 从上次中断处继续
"""

import argparse
import asyncio
import sys
from pathlib import Path

# 导入主生成系统
from autobiography_system import (
    AutobiographyGenerator, 
    CHAPTER_STRUCTURE, 
    OUTPUT_DIR,
    TOTAL_CHAPTERS
)


async def main():
    parser = argparse.ArgumentParser(description="于永乐自传 - 完整生成")
    parser.add_argument("--chapter", "-c", type=int, 
                       help="只生成指定章节 (1-8)")
    parser.add_argument("--chapters", type=str,
                       help="生成指定范围的章节，如 '1-3' 或 '2,4,6'")
    parser.add_argument("--resume", "-r", action="store_true",
                       help="从上次中断处继续")
    
    args = parser.parse_args()
    
    # 确定要生成的章节
    if args.chapter:
        chapters_to_generate = [args.chapter]
    elif args.chapters:
        if "-" in args.chapters:
            start, end = map(int, args.chapters.split("-"))
            chapters_to_generate = list(range(start, end + 1))
        else:
            chapters_to_generate = [int(x) for x in args.chapters.split(",")]
    else:
        chapters_to_generate = list(range(1, TOTAL_CHAPTERS + 1))
    
    # 验证章节范围
    for ch in chapters_to_generate:
        if ch < 1 or ch > TOTAL_CHAPTERS:
            print(f"❌ 无效的章节号: {ch}")
            sys.exit(1)
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   📖  于永乐自传 - 完整生成                                   ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝

📋 生成计划：
   - 章节: {chapters_to_generate}
   - 每章小节数: 10
   - 每节目标字数: 6,250
   - 预计总字数: {len(chapters_to_generate) * 10 * 6250:,}
   - 预计时间: {len(chapters_to_generate) * 10}分钟
""")
    
    # 创建生成器并执行
    generator = AutobiographyGenerator()
    await generator.generate_full_book(chapters_to_generate=chapters_to_generate)
    
    print("\n🎉 生成完成！查看 output/ 目录获取结果。")


if __name__ == "__main__":
    asyncio.run(main())

