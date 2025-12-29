#!/usr/bin/env python3
"""
人生传记生成系统 - 主入口
使用 Coze API 自动生成人生回忆录

使用方式:
    python main.py --type 爸爸 --name 于永乐 --age 58 --interview interview.txt
    python main.py --type 爸妈 --father-name 于永乐 --father-age 58 --mother-name 王红云 --mother-age 58
"""

import os
import sys
import argparse
import json
from pathlib import Path
from datetime import datetime

from generator import LifeStoryGenerator
from coze_client import CozeClient
from config import COZE_TOKEN


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='人生传记自动生成系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 单人传记（爸爸）
  python main.py --type 爸爸 --name 于永乐 --age 58 --interview interview.txt
  
  # 单人传记（妈妈）
  python main.py --type 妈妈 --name 王红云 --age 58 --interview interview.txt
  
  # 双人传记（爸妈）
  python main.py --type 爸妈 --father-name 于永乐 --father-age 58 --mother-name 王红云 --mother-age 58 --interview interview.txt
  
  # 使用工作流模式
  python main.py --type 爸爸 --name 于永乐 --age 58 --interview interview.txt --workflow-id YOUR_WORKFLOW_ID
        '''
    )
    
    # 基本参数
    parser.add_argument('--type', '-t', required=True, choices=['爸爸', '妈妈', '爸妈'],
                        help='传记类型')
    parser.add_argument('--interview', '-i', required=True,
                        help='访谈文本文件路径')
    
    # 单人参数
    parser.add_argument('--name', '-n', help='主人公姓名（单人模式）')
    parser.add_argument('--age', '-a', type=int, help='主人公年龄（单人模式）')
    
    # 双人参数
    parser.add_argument('--father-name', help='爸爸姓名')
    parser.add_argument('--father-age', type=int, help='爸爸年龄')
    parser.add_argument('--mother-name', help='妈妈姓名')
    parser.add_argument('--mother-age', type=int, help='妈妈年龄')
    
    # Coze 配置
    parser.add_argument('--bot-id', help='Coze Bot ID')
    parser.add_argument('--workflow-id', help='Coze Workflow ID')
    parser.add_argument('--token', default=COZE_TOKEN, help='Coze API Token')
    
    # 输出配置
    parser.add_argument('--output', '-o', default='./output', help='输出目录')
    parser.add_argument('--no-intermediate', action='store_true', help='不保存中间结果')
    
    args = parser.parse_args()
    
    # 验证参数
    if args.type == '爸爸':
        father_name = args.name or args.father_name
        father_age = args.age or args.father_age
        if not father_name or not father_age:
            parser.error('爸爸类型需要提供 --name/--father-name 和 --age/--father-age')
        mother_name = ""
        mother_age = 0
    elif args.type == '妈妈':
        mother_name = args.name or args.mother_name
        mother_age = args.age or args.mother_age
        if not mother_name or not mother_age:
            parser.error('妈妈类型需要提供 --name/--mother-name 和 --age/--mother-age')
        father_name = ""
        father_age = 0
    else:  # 爸妈
        father_name = args.father_name
        father_age = args.father_age
        mother_name = args.mother_name
        mother_age = args.mother_age
        if not all([father_name, father_age, mother_name, mother_age]):
            parser.error('爸妈类型需要提供所有父母信息')
    
    # 读取访谈文本
    interview_path = Path(args.interview)
    if not interview_path.exists():
        print(f"错误: 访谈文件不存在: {args.interview}")
        sys.exit(1)
    
    with open(interview_path, 'r', encoding='utf-8') as f:
        interview_text = f.read()
    
    print("=" * 60)
    print("人生传记自动生成系统")
    print("=" * 60)
    print(f"类型: {args.type}")
    if father_name:
        print(f"爸爸: {father_name} ({father_age}岁)")
    if mother_name:
        print(f"妈妈: {mother_name} ({mother_age}岁)")
    print(f"访谈文本: {interview_path.name} ({len(interview_text)} 字)")
    print(f"输出目录: {args.output}")
    print("=" * 60)
    
    # 检查 Coze 配置
    if not args.bot_id and not args.workflow_id:
        print("\n⚠️ 警告: 未提供 bot-id 或 workflow-id")
        print("请提供以下之一:")
        print("  --bot-id YOUR_BOT_ID")
        print("  --workflow-id YOUR_WORKFLOW_ID")
        print("\n进入演示模式（不实际调用API）...")
        demo_mode = True
    else:
        demo_mode = False
    
    # 创建生成器
    if demo_mode:
        print("\n[演示模式] 将模拟生成流程...")
        demo_generate(
            type_=args.type,
            father_name=father_name,
            father_age=father_age,
            mother_name=mother_name,
            mother_age=mother_age,
            interview_text=interview_text,
            output_dir=args.output
        )
    else:
        generator = LifeStoryGenerator(
            bot_id=args.bot_id,
            workflow_id=args.workflow_id,
            client=CozeClient(token=args.token)
        )
        
        # 设置输出目录
        generator.output_dir = Path(args.output)
        
        # 开始生成
        try:
            book = generator.generate(
                type_=args.type,
                interview_text=interview_text,
                father_name=father_name,
                father_age=father_age,
                mother_name=mother_name,
                mother_age=mother_age,
                save_intermediate=not args.no_intermediate
            )
            
            print("\n" + "=" * 60)
            print("✅ 生成完成!")
            print("=" * 60)
            print(f"总章节: {book.total_chapters}")
            print(f"总小节: {book.total_sections}")
            print(f"总字数: {book.total_words:,}")
            print(f"输出文件: {generator.output_dir / '完整书籍.md'}")
            
        except Exception as e:
            print(f"\n❌ 生成失败: {e}")
            sys.exit(1)


def demo_generate(
    type_: str,
    father_name: str,
    father_age: int,
    mother_name: str,
    mother_age: int,
    interview_text: str,
    output_dir: str
):
    """
    演示模式 - 不实际调用API，展示流程
    """
    print("\n" + "-" * 40)
    print("演示模式：展示生成流程")
    print("-" * 40)
    
    steps = [
        ("阶段 1/7", "信息提取", "从访谈文本中提取主人公基本信息、家庭成员、人生时间线..."),
        ("阶段 2/7", "全局设定", "生成书名、写作风格、情感基调、主题元素..."),
        ("阶段 3/7", "章节大纲", "规划8个章节的标题、时间跨度、核心主题..."),
        ("阶段 4/7", "小节大纲", "为每章生成10-12个小节的详细大纲..."),
        ("阶段 5/7", "正文生成", "逐节生成5000-6000字的正文内容..."),
        ("阶段 6/7", "摘要更新", "每节生成后更新上下文摘要，保持连贯性..."),
        ("阶段 7/7", "序言后记", "生成序言、后记和附录..."),
    ]
    
    for step_id, step_name, description in steps:
        print(f"\n[{step_id}] {step_name}")
        print(f"  → {description}")
    
    print("\n" + "-" * 40)
    print("预期输出结构:")
    print("-" * 40)
    
    # 根据类型确定主人公
    if type_ == "爸爸":
        protagonist = father_name
    elif type_ == "妈妈":
        protagonist = mother_name
    else:
        protagonist = f"{father_name}和{mother_name}"
    
    output_structure = {
        "book_info": {
            "title": f"《{protagonist}的人生回忆录》",
            "type": "人生传记",
            "protagonist": protagonist
        },
        "chapters": {
            "ch_1": {"title": "第一章：童年时光", "sections": 10},
            "ch_2": {"title": "第二章：求学岁月", "sections": 10},
            "ch_3": {"title": "第三章：青春年华", "sections": 10},
            "ch_4": {"title": "第四章：成家立业", "sections": 10},
            "ch_5": {"title": "第五章：事业拼搏", "sections": 10},
            "ch_6": {"title": "第六章：人生转折", "sections": 10},
            "ch_7": {"title": "第七章：岁月沉淀", "sections": 10},
            "ch_8": {"title": "第八章：回望人生", "sections": 10},
        },
        "statistics": {
            "total_chapters": 8,
            "total_sections": 80,
            "target_words": "约50万字",
            "words_per_section": "5000-6000字"
        }
    }
    
    print(json.dumps(output_structure, ensure_ascii=False, indent=2))
    
    print("\n" + "-" * 40)
    print("要开始实际生成，请提供:")
    print("-" * 40)
    print("1. 在 Coze 平台创建 Bot 或 工作流")
    print("2. 获取 bot_id 或 workflow_id")
    print("3. 运行命令时添加参数:")
    print(f"   python main.py --type {type_} ... --bot-id YOUR_BOT_ID")
    print("\n详细指南请参阅: README.md")


def interactive_mode():
    """
    交互式模式
    """
    print("=" * 60)
    print("人生传记自动生成系统 - 交互模式")
    print("=" * 60)
    
    # 选择类型
    print("\n请选择传记类型:")
    print("  1. 爸爸")
    print("  2. 妈妈")
    print("  3. 爸妈")
    
    choice = input("\n请输入选项 (1/2/3): ").strip()
    
    if choice == '1':
        type_ = '爸爸'
        name = input("请输入爸爸的姓名: ").strip()
        age = int(input("请输入爸爸的年龄: ").strip())
        father_name, father_age = name, age
        mother_name, mother_age = "", 0
    elif choice == '2':
        type_ = '妈妈'
        name = input("请输入妈妈的姓名: ").strip()
        age = int(input("请输入妈妈的年龄: ").strip())
        mother_name, mother_age = name, age
        father_name, father_age = "", 0
    else:
        type_ = '爸妈'
        father_name = input("请输入爸爸的姓名: ").strip()
        father_age = int(input("请输入爸爸的年龄: ").strip())
        mother_name = input("请输入妈妈的姓名: ").strip()
        mother_age = int(input("请输入妈妈的年龄: ").strip())
    
    # 访谈文本
    interview_path = input("\n请输入访谈文本文件路径: ").strip()
    
    if not Path(interview_path).exists():
        print(f"错误: 文件不存在: {interview_path}")
        return
    
    with open(interview_path, 'r', encoding='utf-8') as f:
        interview_text = f.read()
    
    print(f"\n已读取访谈文本: {len(interview_text)} 字")
    
    # Coze 配置
    bot_id = input("\n请输入 Bot ID (留空则使用演示模式): ").strip()
    
    if not bot_id:
        demo_generate(
            type_=type_,
            father_name=father_name,
            father_age=father_age,
            mother_name=mother_name,
            mother_age=mother_age,
            interview_text=interview_text,
            output_dir="./output"
        )
    else:
        generator = LifeStoryGenerator(bot_id=bot_id)
        
        book = generator.generate(
            type_=type_,
            interview_text=interview_text,
            father_name=father_name,
            father_age=father_age,
            mother_name=mother_name,
            mother_age=mother_age
        )
        
        print(f"\n✅ 生成完成! 总字数: {book.total_words:,}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # 无参数时进入交互模式
        interactive_mode()
    else:
        main()

