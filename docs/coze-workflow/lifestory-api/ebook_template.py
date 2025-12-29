#!/usr/bin/env python3
"""
电子书 HTML 模板生成器
生成精美的电子书风格 HTML
"""

from typing import Dict, List
from datetime import datetime


def generate_ebook_html(
    book_title: str,
    subtitle: str,
    protagonist_name: str,
    chapters: List[Dict],
    preface: str = "",
    epilogue: str = ""
) -> str:
    """
    生成完整的电子书 HTML
    
    Args:
        book_title: 书名
        subtitle: 副标题
        protagonist_name: 主人公姓名
        chapters: 章节列表，每章包含 title 和 sections
        preface: 序言
        epilogue: 后记
    
    Returns:
        完整的 HTML 字符串
    """
    
    # 生成目录
    toc_html = generate_toc(chapters, preface, epilogue)
    
    # 生成正文
    content_html = generate_content(chapters)
    
    # 生成序言
    preface_html = f'''
    <section class="chapter preface" id="preface">
        <h1 class="chapter-title">序言</h1>
        <div class="chapter-content">
            {format_content(preface)}
        </div>
    </section>
    ''' if preface else ""
    
    # 生成后记
    epilogue_html = f'''
    <section class="chapter epilogue" id="epilogue">
        <h1 class="chapter-title">后记</h1>
        <div class="chapter-content">
            {format_content(epilogue)}
        </div>
    </section>
    ''' if epilogue else ""
    
    # 计算统计
    total_words = sum(
        len(sec.get("content", ""))
        for ch in chapters
        for sec in ch.get("sections", [])
    )
    total_sections = sum(len(ch.get("sections", [])) for ch in chapters)
    
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{book_title} - {protagonist_name}的人生回忆录</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-primary: #0d1117;
            --bg-secondary: #161b22;
            --bg-card: #21262d;
            --text-primary: #e6edf3;
            --text-secondary: #8b949e;
            --accent: #c9a227;
            --accent-light: #d4af37;
            --border: #30363d;
            --chapter-bg: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        }}
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        html {{
            scroll-behavior: smooth;
        }}
        
        body {{
            font-family: 'Noto Serif SC', 'SimSun', serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            line-height: 2;
            font-size: 18px;
        }}
        
        /* 封面 */
        .cover {{
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            background: var(--chapter-bg);
            padding: 60px 20px;
            position: relative;
            overflow: hidden;
        }}
        
        .cover::before {{
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23c9a227' fill-opacity='0.03'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
        }}
        
        .cover-content {{
            position: relative;
            z-index: 1;
        }}
        
        .book-title {{
            font-size: 4em;
            font-weight: 700;
            color: var(--accent);
            text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
            margin-bottom: 20px;
            letter-spacing: 0.15em;
        }}
        
        .book-subtitle {{
            font-size: 1.5em;
            color: var(--text-secondary);
            font-style: italic;
            margin-bottom: 40px;
        }}
        
        .author-box {{
            padding: 20px 50px;
            background: rgba(201, 162, 39, 0.1);
            border: 1px solid var(--accent);
            border-radius: 8px;
            margin-bottom: 40px;
        }}
        
        .author-name {{
            font-size: 1.8em;
            color: var(--accent);
            font-weight: 600;
        }}
        
        .book-stats {{
            display: flex;
            gap: 40px;
            margin-top: 40px;
        }}
        
        .stat {{
            text-align: center;
        }}
        
        .stat-value {{
            font-size: 2.5em;
            color: var(--accent);
            font-weight: 700;
        }}
        
        .stat-label {{
            color: var(--text-secondary);
            font-size: 0.9em;
        }}
        
        .scroll-hint {{
            position: absolute;
            bottom: 40px;
            left: 50%;
            transform: translateX(-50%);
            color: var(--text-secondary);
            animation: bounce 2s infinite;
        }}
        
        @keyframes bounce {{
            0%, 20%, 50%, 80%, 100% {{ transform: translateX(-50%) translateY(0); }}
            40% {{ transform: translateX(-50%) translateY(-10px); }}
            60% {{ transform: translateX(-50%) translateY(-5px); }}
        }}
        
        /* 导航 */
        .nav {{
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            background: rgba(13, 17, 23, 0.95);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid var(--border);
            z-index: 1000;
            padding: 15px 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transform: translateY(-100%);
            transition: transform 0.3s ease;
        }}
        
        .nav.visible {{
            transform: translateY(0);
        }}
        
        .nav-title {{
            color: var(--accent);
            font-weight: 600;
        }}
        
        .nav-buttons {{
            display: flex;
            gap: 10px;
        }}
        
        .nav-btn {{
            padding: 8px 16px;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 6px;
            color: var(--text-primary);
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
        }}
        
        .nav-btn:hover {{
            background: var(--accent);
            color: var(--bg-primary);
        }}
        
        /* 目录 */
        .toc {{
            max-width: 800px;
            margin: 0 auto;
            padding: 80px 20px;
        }}
        
        .toc h1 {{
            font-size: 2.5em;
            color: var(--accent);
            text-align: center;
            margin-bottom: 40px;
        }}
        
        .toc-list {{
            list-style: none;
        }}
        
        .toc-chapter {{
            margin-bottom: 30px;
        }}
        
        .toc-chapter-link {{
            display: block;
            padding: 15px 20px;
            background: var(--bg-card);
            border-radius: 8px;
            color: var(--text-primary);
            text-decoration: none;
            font-size: 1.2em;
            font-weight: 600;
            transition: all 0.3s ease;
            border-left: 4px solid var(--accent);
        }}
        
        .toc-chapter-link:hover {{
            background: var(--accent);
            color: var(--bg-primary);
        }}
        
        .toc-sections {{
            list-style: none;
            margin-top: 10px;
            padding-left: 30px;
        }}
        
        .toc-section-link {{
            display: block;
            padding: 8px 15px;
            color: var(--text-secondary);
            text-decoration: none;
            border-left: 2px solid var(--border);
            transition: all 0.3s ease;
        }}
        
        .toc-section-link:hover {{
            color: var(--accent);
            border-left-color: var(--accent);
        }}
        
        /* 章节 */
        .chapter {{
            max-width: 800px;
            margin: 0 auto;
            padding: 80px 20px 120px;
        }}
        
        .chapter-header {{
            text-align: center;
            margin-bottom: 60px;
            padding: 40px;
            background: var(--chapter-bg);
            border-radius: 16px;
            border: 1px solid var(--border);
        }}
        
        .chapter-number {{
            font-size: 1em;
            color: var(--accent);
            letter-spacing: 0.3em;
            margin-bottom: 10px;
        }}
        
        .chapter-title {{
            font-size: 2.5em;
            color: var(--text-primary);
            font-weight: 700;
            margin-bottom: 15px;
        }}
        
        .chapter-meta {{
            color: var(--text-secondary);
            font-size: 0.95em;
        }}
        
        /* 子节 */
        .section {{
            margin-bottom: 80px;
            padding-top: 40px;
        }}
        
        .section-title {{
            font-size: 1.8em;
            color: var(--accent);
            margin-bottom: 30px;
            padding-bottom: 15px;
            border-bottom: 2px solid var(--border);
        }}
        
        .section-content {{
            text-indent: 2em;
        }}
        
        .section-content p {{
            margin-bottom: 1.5em;
        }}
        
        .section-content .dialogue {{
            text-indent: 0;
            padding-left: 2em;
            border-left: 3px solid var(--accent);
            margin: 1.5em 0;
            font-style: italic;
        }}
        
        .section-content .scene-break {{
            text-align: center;
            margin: 2em 0;
            color: var(--accent);
            font-size: 1.2em;
        }}
        
        .section-meta {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid var(--border);
            color: var(--text-secondary);
            font-size: 0.9em;
            text-align: right;
        }}
        
        /* 后记样式 */
        .preface .chapter-content,
        .epilogue .chapter-content {{
            text-indent: 2em;
        }}
        
        .preface .chapter-content p,
        .epilogue .chapter-content p {{
            margin-bottom: 1.5em;
        }}
        
        /* 页脚 */
        footer {{
            text-align: center;
            padding: 60px 20px;
            background: var(--bg-secondary);
            border-top: 1px solid var(--border);
            color: var(--text-secondary);
        }}
        
        footer .logo {{
            font-size: 1.5em;
            color: var(--accent);
            margin-bottom: 20px;
        }}
        
        /* 返回顶部 */
        .back-to-top {{
            position: fixed;
            bottom: 30px;
            right: 30px;
            width: 50px;
            height: 50px;
            background: var(--accent);
            color: var(--bg-primary);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            text-decoration: none;
            font-size: 1.5em;
            opacity: 0;
            transition: opacity 0.3s ease;
            z-index: 999;
        }}
        
        .back-to-top.visible {{
            opacity: 1;
        }}
        
        /* 响应式 */
        @media (max-width: 768px) {{
            .book-title {{
                font-size: 2.5em;
            }}
            
            .book-stats {{
                flex-direction: column;
                gap: 20px;
            }}
            
            .chapter-title {{
                font-size: 1.8em;
            }}
            
            body {{
                font-size: 16px;
            }}
        }}
        
        /* 打印样式 */
        @media print {{
            .nav, .back-to-top, .scroll-hint {{
                display: none;
            }}
            
            .cover {{
                page-break-after: always;
            }}
            
            .chapter {{
                page-break-before: always;
            }}
        }}
    </style>
</head>
<body>
    <!-- 导航 -->
    <nav class="nav" id="navbar">
        <span class="nav-title">{book_title}</span>
        <div class="nav-buttons">
            <a href="#toc" class="nav-btn">目录</a>
            <a href="#" class="nav-btn" onclick="window.print()">打印</a>
        </div>
    </nav>

    <!-- 封面 -->
    <header class="cover" id="cover">
        <div class="cover-content">
            <h1 class="book-title">{book_title}</h1>
            <p class="book-subtitle">{subtitle}</p>
            <div class="author-box">
                <span class="author-name">{protagonist_name}</span>
            </div>
            <div class="book-stats">
                <div class="stat">
                    <div class="stat-value">{len(chapters)}</div>
                    <div class="stat-label">章节</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{total_sections}</div>
                    <div class="stat-label">小节</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{total_words // 10000}万+</div>
                    <div class="stat-label">字数</div>
                </div>
            </div>
        </div>
        <div class="scroll-hint">↓ 向下滚动开始阅读</div>
    </header>

    <!-- 目录 -->
    <section class="toc" id="toc">
        <h1>目录</h1>
        {toc_html}
    </section>

    <!-- 序言 -->
    {preface_html}

    <!-- 正文 -->
    {content_html}

    <!-- 后记 -->
    {epilogue_html}

    <!-- 页脚 -->
    <footer>
        <div class="logo">📖 人生传记</div>
        <p>{protagonist_name}的人生回忆录</p>
        <p style="margin-top: 10px; font-size: 0.85em;">
            AI 智能生成 · {datetime.now().strftime('%Y年%m月')}
        </p>
    </footer>

    <!-- 返回顶部 -->
    <a href="#cover" class="back-to-top" id="backToTop">↑</a>

    <script>
        // 导航显示/隐藏
        let lastScroll = 0;
        const navbar = document.getElementById('navbar');
        const backToTop = document.getElementById('backToTop');
        
        window.addEventListener('scroll', () => {{
            const currentScroll = window.pageYOffset;
            
            // 导航栏
            if (currentScroll > 300) {{
                navbar.classList.add('visible');
            }} else {{
                navbar.classList.remove('visible');
            }}
            
            // 返回顶部按钮
            if (currentScroll > 500) {{
                backToTop.classList.add('visible');
            }} else {{
                backToTop.classList.remove('visible');
            }}
            
            lastScroll = currentScroll;
        }});
    </script>
</body>
</html>'''
    
    return html


def generate_toc(chapters: List[Dict], preface: str, epilogue: str) -> str:
    """生成目录 HTML"""
    html_parts = ['<ul class="toc-list">']
    
    if preface:
        html_parts.append('''
        <li class="toc-chapter">
            <a href="#preface" class="toc-chapter-link">序言</a>
        </li>
        ''')
    
    for i, chapter in enumerate(chapters, 1):
        chapter_id = f"chapter-{i}"
        html_parts.append(f'''
        <li class="toc-chapter">
            <a href="#{chapter_id}" class="toc-chapter-link">
                第{i}章 · {chapter.get("title", "")}
            </a>
            <ul class="toc-sections">
        ''')
        
        for j, section in enumerate(chapter.get("sections", []), 1):
            section_id = f"section-{i}-{j}"
            html_parts.append(f'''
                <li>
                    <a href="#{section_id}" class="toc-section-link">
                        {j}. {section.get("title", "")}
                    </a>
                </li>
            ''')
        
        html_parts.append('</ul></li>')
    
    if epilogue:
        html_parts.append('''
        <li class="toc-chapter">
            <a href="#epilogue" class="toc-chapter-link">后记</a>
        </li>
        ''')
    
    html_parts.append('</ul>')
    return '\n'.join(html_parts)


def generate_content(chapters: List[Dict]) -> str:
    """生成正文内容 HTML"""
    html_parts = []
    
    for i, chapter in enumerate(chapters, 1):
        chapter_id = f"chapter-{i}"
        
        # 章节头
        html_parts.append(f'''
        <section class="chapter" id="{chapter_id}">
            <div class="chapter-header">
                <div class="chapter-number">第 {i} 章</div>
                <h1 class="chapter-title">{chapter.get("title", "")}</h1>
                <div class="chapter-meta">{chapter.get("time_period", "")}</div>
            </div>
        ''')
        
        # 各子节
        for j, section in enumerate(chapter.get("sections", []), 1):
            section_id = f"section-{i}-{j}"
            content = format_content(section.get("content", ""))
            word_count = len(section.get("content", ""))
            
            html_parts.append(f'''
            <div class="section" id="{section_id}">
                <h2 class="section-title">{j}. {section.get("title", "")}</h2>
                <div class="section-content">
                    {content}
                </div>
                <div class="section-meta">
                    本节约 {word_count:,} 字
                </div>
            </div>
            ''')
        
        html_parts.append('</section>')
    
    return '\n'.join(html_parts)


def format_content(text: str) -> str:
    """格式化内容为 HTML"""
    if not text:
        return ""
    
    # 处理段落
    paragraphs = text.strip().split('\n\n')
    html_parts = []
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        # 场景分隔
        if para in ['* * *', '---', '***']:
            html_parts.append('<div class="scene-break">· · ·</div>')
        # 对话（以引号开头）
        elif para.startswith('"') or para.startswith('"') or para.startswith('「'):
            html_parts.append(f'<p class="dialogue">{para}</p>')
        else:
            html_parts.append(f'<p>{para}</p>')
    
    return '\n'.join(html_parts)


if __name__ == "__main__":
    # 测试
    test_chapters = [
        {
            "title": "雪夜出生的鹤炜",
            "time_period": "1966-1973年",
            "sections": [
                {"title": "雪夜降生", "content": "测试内容..." * 100},
                {"title": "于家庄", "content": "测试内容..." * 100},
            ]
        }
    ]
    
    html = generate_ebook_html(
        book_title="父亲的山河岁月",
        subtitle="一个普通人的不平凡人生",
        protagonist_name="于永乐",
        chapters=test_chapters,
        preface="这是序言内容...",
        epilogue="这是后记内容..."
    )
    
    with open("test_ebook.html", "w", encoding="utf-8") as f:
        f.write(html)
    
    print("✅ 测试电子书已生成: test_ebook.html")

