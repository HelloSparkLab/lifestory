#!/usr/bin/env python3
"""
人生传记生成系统 - 一键启动脚本
====================================

功能：
1. 生成人生传记内容（使用Coze API）
2. 转换为精美电子书HTML
3. 启动预览服务器

使用方法：
    python3 start.py              # 使用已有数据重新生成HTML
    python3 start.py --generate   # 重新生成内容（调用API）
    python3 start.py --preview    # 仅启动预览服务器
"""

import argparse
import json
import os
import sys
import subprocess
import webbrowser
from pathlib import Path
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading


# 项目路径
PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


class Colors:
    """终端颜色"""
    RESET = '\033[0m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'


def print_banner():
    """打印启动横幅"""
    banner = f"""
{Colors.CYAN}╔══════════════════════════════════════════════════════════════╗
║                                                                  ║
║   📖  人生传记生成系统 v3.0                                      ║
║                                                                  ║
║   ✨ AI驱动的自传写作工具                                        ║
║   🎨 精美电子书样式                                              ║
║   📊 完整的上下文管理                                            ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════╝{Colors.RESET}
"""
    print(banner)


def find_latest_data():
    """查找最新的数据文件"""
    data_files = list(OUTPUT_DIR.glob("*_data_*.json"))
    if not data_files:
        return None
    return max(data_files, key=lambda p: p.stat().st_mtime)


def get_data_stats(data_file):
    """获取数据统计信息"""
    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    chapters = data.get("chapters", [])
    total_sections = sum(len(ch.get("sections", [])) for ch in chapters)
    total_words = sum(
        sec.get("word_count", 0)
        for ch in chapters
        for sec in ch.get("sections", [])
    )
    
    return {
        "chapters": len(chapters),
        "sections": total_sections,
        "words": total_words
    }


def generate_html(data_file):
    """生成HTML电子书"""
    from ebook_book_style import generate_book_style_html
    
    print(f"{Colors.BLUE}📖 读取数据: {data_file.name}{Colors.RESET}")
    
    with open(data_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    chapters = data.get("chapters", [])
    context = data.get("context", {})
    
    stats = get_data_stats(data_file)
    print(f"   章节: {stats['chapters']} | 小节: {stats['sections']} | 字数: {stats['words']:,}")
    
    # 生成HTML
    html = generate_book_style_html(
        book_title="父亲的山河岁月",
        subtitle="一个普通人的不平凡一生",
        protagonist_name="鹤炜",
        chapters=chapters,
        context_summary=context.get("rolling_summary", "")
    )
    
    # 保存
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"biography_{timestamp}.html"
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"{Colors.GREEN}✅ 电子书已生成: {output_path.name}{Colors.RESET}")
    
    return output_path


def start_server(port=8080):
    """启动HTTP服务器"""
    os.chdir(OUTPUT_DIR)
    
    handler = SimpleHTTPRequestHandler
    httpd = HTTPServer(("", port), handler)
    
    print(f"\n{Colors.GREEN}🌐 预览服务器已启动{Colors.RESET}")
    print(f"   地址: http://localhost:{port}")
    print(f"{Colors.YELLOW}   按 Ctrl+C 停止服务器{Colors.RESET}\n")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}👋 服务器已停止{Colors.RESET}")
        httpd.shutdown()


def run_generation():
    """运行内容生成"""
    print(f"{Colors.YELLOW}⚡ 启动内容生成...{Colors.RESET}")
    
    # 运行 optimized_generator.py
    result = subprocess.run(
        [sys.executable, "optimized_generator.py"],
        cwd=PROJECT_DIR
    )
    
    if result.returncode != 0:
        print(f"{Colors.RED}❌ 生成失败{Colors.RESET}")
        return None
    
    return find_latest_data()


def main():
    parser = argparse.ArgumentParser(description="人生传记生成系统")
    parser.add_argument("--generate", "-g", action="store_true", 
                       help="重新生成内容（调用Coze API）")
    parser.add_argument("--preview", "-p", action="store_true",
                       help="仅启动预览服务器")
    parser.add_argument("--port", type=int, default=8080,
                       help="服务器端口（默认8080）")
    parser.add_argument("--no-browser", action="store_true",
                       help="不自动打开浏览器")
    
    args = parser.parse_args()
    
    print_banner()
    
    # 1. 确定数据文件
    if args.generate:
        data_file = run_generation()
        if not data_file:
            sys.exit(1)
    else:
        data_file = find_latest_data()
        if not data_file:
            print(f"{Colors.YELLOW}⚠️ 未找到数据文件，启动生成...{Colors.RESET}")
            data_file = run_generation()
            if not data_file:
                sys.exit(1)
    
    # 2. 生成HTML
    if not args.preview:
        html_path = generate_html(data_file)
    else:
        # 查找最新的HTML
        html_files = list(OUTPUT_DIR.glob("*.html"))
        if html_files:
            html_path = max(html_files, key=lambda p: p.stat().st_mtime)
            print(f"{Colors.BLUE}📖 使用现有HTML: {html_path.name}{Colors.RESET}")
        else:
            print(f"{Colors.RED}❌ 未找到HTML文件{Colors.RESET}")
            sys.exit(1)
    
    # 3. 启动服务器
    print(f"\n{Colors.PURPLE}{'='*60}{Colors.RESET}")
    
    # 在新线程中打开浏览器
    if not args.no_browser:
        def open_browser():
            import time
            time.sleep(1)
            webbrowser.open(f"http://localhost:{args.port}/{html_path.name}")
        
        threading.Thread(target=open_browser, daemon=True).start()
    
    start_server(args.port)


if __name__ == "__main__":
    main()

