#!/usr/bin/env python3
"""
人生传记生成系统 - 一键启动脚本
"""

import os
import sys
import json
import webbrowser
import subprocess
from pathlib import Path
from datetime import datetime

# 项目根目录
PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
CHECKPOINT_DIR = PROJECT_DIR / "checkpoints"


def print_banner():
    """打印横幅"""
    print()
    print("╔" + "═" * 58 + "╗")
    print("║" + " " * 58 + "║")
    print("║" + "     📖 人生传记生成系统 v2.0".center(50) + "║")
    print("║" + "     AI智能生成 · 50万字完整传记".center(50) + "║")
    print("║" + " " * 58 + "║")
    print("╚" + "═" * 58 + "╝")
    print()


def print_menu():
    """打印菜单"""
    print("请选择操作：")
    print()
    print("  [1] 🚀 快速演示 - 生成第一章并预览")
    print("  [2] 📝 完整生成 - 生成全部8章传记")
    print("  [3] 📖 预览电子书 - 在浏览器中打开")
    print("  [4] ⚙️  Coze配置 - 查看Bot/工作流配置指南")
    print("  [5] 📊 查看统计 - 显示已生成内容统计")
    print("  [6] 🗑️  清除缓存 - 删除检查点和临时文件")
    print("  [0] 退出")
    print()


def quick_demo():
    """快速演示"""
    print("\n" + "=" * 50)
    print("🚀 快速演示模式")
    print("=" * 50)
    
    # 导入生成器
    from advanced_generator import AdvancedBiographyGenerator, GenerationConfig
    from ebook_template_v2 import generate_ebook_html_v2
    
    # 配置
    config = GenerationConfig(
        protagonist_name="于永乐",
        protagonist_type="爸爸",
        protagonist_age=58,
        target_chapters=1,
        sections_per_chapter=10
    )
    
    # 生成
    generator = AdvancedBiographyGenerator(config)
    generator.set_interview_text("示例访谈文本...")
    
    result = generator.generate(resume=False)
    
    # 使用v2模板保存
    html = generate_ebook_html_v2(
        book_title=result["title"],
        subtitle=result["subtitle"],
        protagonist_name=result["protagonist"],
        chapters=result["chapters"],
        preface=result["preface"],
        epilogue=result["epilogue"]
    )
    
    output_file = OUTPUT_DIR / "demo_ebook.html"
    OUTPUT_DIR.mkdir(exist_ok=True)
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"\n✅ 演示电子书已生成: {output_file}")
    
    # 打开浏览器
    open_browser = input("\n是否在浏览器中打开？(Y/n): ").strip().lower()
    if open_browser != 'n':
        webbrowser.open(f"file://{output_file}")


def full_generate():
    """完整生成"""
    print("\n" + "=" * 50)
    print("📝 完整生成模式")
    print("=" * 50)
    
    print("\n⚠️ 完整生成需要：")
    print("  1. 在 Coze 平台发布 Bot 或工作流")
    print("  2. 访谈文本文件")
    print("  3. 较长的运行时间（约30-60分钟）")
    
    # 检查访谈文件
    interview_file = PROJECT_DIR.parent / "coze-prompts" / "99_访谈示例.md"
    
    if interview_file.exists():
        print(f"\n找到访谈文件: {interview_file.name}")
    else:
        print("\n❌ 未找到访谈文件")
        interview_path = input("请输入访谈文件路径: ").strip()
        interview_file = Path(interview_path)
        if not interview_file.exists():
            print("文件不存在，返回主菜单")
            return
    
    # 确认生成
    confirm = input("\n确认开始生成？(y/N): ").strip().lower()
    if confirm != 'y':
        print("已取消")
        return
    
    # 导入生成器
    from advanced_generator import AdvancedBiographyGenerator, GenerationConfig
    from ebook_template_v2 import generate_ebook_html_v2
    
    # 配置
    config = GenerationConfig(
        protagonist_name="于永乐",
        protagonist_type="爸爸",
        protagonist_age=58,
        target_chapters=8,
        sections_per_chapter=10
    )
    
    # 生成
    generator = AdvancedBiographyGenerator(config)
    generator.load_interview(str(interview_file))
    
    result = generator.generate(resume=True)
    
    # 保存
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # HTML
    html = generate_ebook_html_v2(
        book_title=result["title"],
        subtitle=result["subtitle"],
        protagonist_name=result["protagonist"],
        chapters=result["chapters"],
        preface=result["preface"],
        epilogue=result["epilogue"]
    )
    
    html_file = OUTPUT_DIR / f"biography_{timestamp}.html"
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)
    
    # JSON
    json_file = OUTPUT_DIR / f"biography_{timestamp}.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 生成完成！")
    print(f"  HTML: {html_file}")
    print(f"  JSON: {json_file}")
    
    # 打开浏览器
    webbrowser.open(f"file://{html_file}")


def preview_ebook():
    """预览电子书"""
    print("\n" + "=" * 50)
    print("📖 预览电子书")
    print("=" * 50)
    
    # 列出所有HTML文件
    html_files = list(OUTPUT_DIR.glob("*.html"))
    
    if not html_files:
        print("\n❌ 没有找到电子书文件")
        print("请先运行生成命令")
        return
    
    print("\n可用的电子书：")
    for i, f in enumerate(html_files, 1):
        size = f.stat().st_size / 1024
        mtime = datetime.fromtimestamp(f.stat().st_mtime).strftime("%m-%d %H:%M")
        print(f"  [{i}] {f.name} ({size:.1f}KB, {mtime})")
    
    choice = input("\n选择要打开的文件 (输入编号): ").strip()
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(html_files):
            webbrowser.open(f"file://{html_files[idx]}")
            print(f"✅ 已在浏览器中打开: {html_files[idx].name}")
        else:
            print("无效的编号")
    except ValueError:
        print("请输入有效的数字")


def show_coze_guide():
    """显示Coze配置指南"""
    print("\n" + "=" * 50)
    print("⚙️ Coze 配置指南")
    print("=" * 50)
    
    # 读取Bot信息
    bots_file = PROJECT_DIR / "bots_created.json"
    if bots_file.exists():
        with open(bots_file, "r", encoding="utf-8") as f:
            bots_data = json.load(f)
        
        print("\n已创建的 Bot：")
        for bot in bots_data.get("bots", []):
            print(f"  • {bot['name']}")
            print(f"    ID: {bot['bot_id']}")
    
    print("\n" + "-" * 50)
    print("\n📋 发布步骤：")
    print("""
1. 访问 https://www.coze.cn
2. 进入 Lifestory 工作空间
3. 对每个 Bot 执行：
   a. 点击进入 Bot 编辑页面
   b. 点击右上角「发布」
   c. 勾选「Agent as API」
   d. 确认发布

发布完成后，即可使用完整生成功能。
""")
    
    # 打开指南文件
    guide_file = PROJECT_DIR / "workflow_setup_guide.md"
    if guide_file.exists():
        open_guide = input("是否打开详细配置指南？(y/N): ").strip().lower()
        if open_guide == 'y':
            webbrowser.open(f"file://{guide_file}")


def show_stats():
    """显示统计信息"""
    print("\n" + "=" * 50)
    print("📊 生成统计")
    print("=" * 50)
    
    # 统计输出文件
    json_files = list(OUTPUT_DIR.glob("*.json"))
    
    if not json_files:
        print("\n暂无生成记录")
        return
    
    total_words = 0
    total_chapters = 0
    total_sections = 0
    
    print("\n生成记录：")
    for f in json_files:
        try:
            with open(f, "r", encoding="utf-8") as file:
                data = json.load(file)
            
            meta = data.get("metadata", {})
            words = meta.get("total_words", 0)
            chapters = meta.get("total_chapters", 0)
            sections = meta.get("total_sections", 0)
            
            total_words += words
            total_chapters += chapters
            total_sections += sections
            
            print(f"\n  📄 {f.name}")
            print(f"     章节: {chapters}章 · {sections}节")
            print(f"     字数: {words:,}字")
        except:
            pass
    
    print("\n" + "-" * 50)
    print(f"\n总计：")
    print(f"  📚 {total_chapters} 章 · {total_sections} 节")
    print(f"  ✍️  {total_words:,} 字 ({total_words/10000:.1f}万字)")


def clear_cache():
    """清除缓存"""
    print("\n" + "=" * 50)
    print("🗑️ 清除缓存")
    print("=" * 50)
    
    confirm = input("\n确认删除所有检查点和临时文件？(y/N): ").strip().lower()
    if confirm != 'y':
        print("已取消")
        return
    
    # 删除检查点
    checkpoint_count = 0
    if CHECKPOINT_DIR.exists():
        for f in CHECKPOINT_DIR.glob("*.json"):
            f.unlink()
            checkpoint_count += 1
    
    print(f"\n✅ 已删除 {checkpoint_count} 个检查点文件")


def main():
    """主函数"""
    os.chdir(PROJECT_DIR)
    OUTPUT_DIR.mkdir(exist_ok=True)
    CHECKPOINT_DIR.mkdir(exist_ok=True)
    
    print_banner()
    
    while True:
        print_menu()
        choice = input("请输入选项 (0-6): ").strip()
        
        if choice == '0':
            print("\n👋 再见！")
            break
        elif choice == '1':
            quick_demo()
        elif choice == '2':
            full_generate()
        elif choice == '3':
            preview_ebook()
        elif choice == '4':
            show_coze_guide()
        elif choice == '5':
            show_stats()
        elif choice == '6':
            clear_cache()
        else:
            print("\n❌ 无效的选项，请重新输入")
        
        print()
        input("按 Enter 键继续...")
        print("\n" * 2)


if __name__ == "__main__":
    main()

