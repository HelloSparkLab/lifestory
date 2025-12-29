#!/usr/bin/env python3
"""
电子书 HTML 模板 v2.0
更精美的设计，支持打印、目录跳转、阅读进度等功能
"""

from typing import Dict, List
from datetime import datetime


def generate_ebook_html_v2(
    book_title: str,
    subtitle: str,
    protagonist_name: str,
    chapters: List[Dict],
    preface: str = "",
    epilogue: str = "",
    author_note: str = ""
) -> str:
    """
    生成精美的电子书 HTML v2.0
    
    特性：
    - 精美的封面设计
    - 可折叠的目录
    - 阅读进度追踪
    - 打印优化
    - 夜间模式
    - 字体大小调节
    """
    
    # 计算统计信息
    total_words = sum(
        len(sec.get("content", ""))
        for ch in chapters
        for sec in ch.get("sections", [])
    )
    total_sections = sum(len(ch.get("sections", [])) for ch in chapters)
    
    # 生成目录HTML
    toc_html = _generate_toc_v2(chapters, preface, epilogue)
    
    # 生成正文HTML
    content_html = _generate_content_v2(chapters)
    
    # 生成序言HTML
    preface_html = f'''
    <article class="chapter preface" id="preface" data-chapter="0">
        <div class="chapter-header">
            <span class="chapter-label">序言</span>
            <h1>写在前面的话</h1>
        </div>
        <div class="chapter-body">
            {_format_content_v2(preface)}
        </div>
    </article>
    ''' if preface else ""
    
    # 生成后记HTML
    epilogue_html = f'''
    <article class="chapter epilogue" id="epilogue" data-chapter="999">
        <div class="chapter-header">
            <span class="chapter-label">后记</span>
            <h1>回首往事</h1>
        </div>
        <div class="chapter-body">
            {_format_content_v2(epilogue)}
        </div>
    </article>
    ''' if epilogue else ""
    
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{book_title} | {protagonist_name}的人生回忆录</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;400;500;600;700&family=ZCOOL+XiaoWei&display=swap" rel="stylesheet">
    <style>
        /* ========================================
           CSS 变量和主题
           ======================================== */
        :root {{
            /* 深色主题（默认） */
            --bg-base: #0a0c10;
            --bg-elevated: #13161c;
            --bg-card: #1c2028;
            --bg-hover: #252a35;
            
            --text-primary: #e8eaed;
            --text-secondary: #9aa0a6;
            --text-muted: #5f6368;
            
            --accent-gold: #d4a84b;
            --accent-gold-light: #e8c36b;
            --accent-gold-dark: #b08830;
            
            --border-color: #2d333b;
            --border-light: #383f4a;
            
            --shadow-sm: 0 2px 4px rgba(0,0,0,0.3);
            --shadow-md: 0 4px 12px rgba(0,0,0,0.4);
            --shadow-lg: 0 8px 24px rgba(0,0,0,0.5);
            
            /* 字体 */
            --font-display: 'ZCOOL XiaoWei', 'Noto Serif SC', serif;
            --font-body: 'Noto Serif SC', 'SimSun', serif;
            --font-size-base: 18px;
            --line-height-base: 2;
        }}
        
        [data-theme="light"] {{
            --bg-base: #faf8f5;
            --bg-elevated: #ffffff;
            --bg-card: #f5f3f0;
            --bg-hover: #ebe8e4;
            
            --text-primary: #2c2c2c;
            --text-secondary: #666666;
            --text-muted: #999999;
            
            --accent-gold: #8b6914;
            --accent-gold-light: #a67c1a;
            --accent-gold-dark: #6b4e0f;
            
            --border-color: #e0dcd5;
            --border-light: #ebe8e4;
            
            --shadow-sm: 0 2px 4px rgba(0,0,0,0.08);
            --shadow-md: 0 4px 12px rgba(0,0,0,0.1);
            --shadow-lg: 0 8px 24px rgba(0,0,0,0.15);
        }}
        
        /* ========================================
           基础样式
           ======================================== */
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        html {{
            scroll-behavior: smooth;
            font-size: var(--font-size-base);
        }}
        
        body {{
            font-family: var(--font-body);
            background: var(--bg-base);
            color: var(--text-primary);
            line-height: var(--line-height-base);
            min-height: 100vh;
            transition: background-color 0.3s, color 0.3s;
        }}
        
        /* ========================================
           封面
           ======================================== */
        .cover {{
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            position: relative;
            overflow: hidden;
            padding: 40px 20px;
        }}
        
        .cover-background {{
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: 
                radial-gradient(ellipse at 20% 80%, rgba(212, 168, 75, 0.08) 0%, transparent 50%),
                radial-gradient(ellipse at 80% 20%, rgba(212, 168, 75, 0.05) 0%, transparent 50%),
                linear-gradient(180deg, var(--bg-base) 0%, var(--bg-elevated) 100%);
        }}
        
        .cover-pattern {{
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background-image: url("data:image/svg+xml,%3Csvg width='80' height='80' viewBox='0 0 80 80' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M40 0L80 40L40 80L0 40z' fill='%23d4a84b' fill-opacity='0.015'/%3E%3C/svg%3E");
            opacity: 0.5;
        }}
        
        .cover-content {{
            position: relative;
            z-index: 1;
            max-width: 600px;
        }}
        
        .book-badge {{
            display: inline-block;
            padding: 8px 20px;
            background: rgba(212, 168, 75, 0.1);
            border: 1px solid var(--accent-gold);
            border-radius: 20px;
            color: var(--accent-gold);
            font-size: 0.85rem;
            letter-spacing: 0.2em;
            margin-bottom: 40px;
        }}
        
        .book-title {{
            font-family: var(--font-display);
            font-size: 4rem;
            font-weight: 400;
            color: var(--accent-gold);
            letter-spacing: 0.1em;
            margin-bottom: 20px;
            text-shadow: 0 2px 20px rgba(212, 168, 75, 0.3);
        }}
        
        .book-subtitle {{
            font-size: 1.3rem;
            color: var(--text-secondary);
            font-weight: 300;
            margin-bottom: 50px;
            letter-spacing: 0.05em;
        }}
        
        .author-card {{
            display: inline-flex;
            align-items: center;
            gap: 16px;
            padding: 16px 32px;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 60px;
            margin-bottom: 50px;
        }}
        
        .author-avatar {{
            width: 48px;
            height: 48px;
            background: linear-gradient(135deg, var(--accent-gold) 0%, var(--accent-gold-dark) 100%);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
            color: var(--bg-base);
        }}
        
        .author-name {{
            font-size: 1.2rem;
            color: var(--text-primary);
        }}
        
        .book-stats {{
            display: flex;
            justify-content: center;
            gap: 60px;
        }}
        
        .stat {{
            text-align: center;
        }}
        
        .stat-value {{
            font-family: var(--font-display);
            font-size: 2.5rem;
            color: var(--accent-gold);
            line-height: 1.2;
        }}
        
        .stat-label {{
            font-size: 0.85rem;
            color: var(--text-muted);
            letter-spacing: 0.1em;
        }}
        
        .scroll-indicator {{
            position: absolute;
            bottom: 40px;
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            flex-direction: column;
            align-items: center;
            color: var(--text-muted);
            font-size: 0.85rem;
            animation: bounce 2s infinite;
        }}
        
        .scroll-indicator svg {{
            width: 24px;
            height: 24px;
            margin-top: 8px;
            stroke: currentColor;
        }}
        
        @keyframes bounce {{
            0%, 20%, 50%, 80%, 100% {{ transform: translateX(-50%) translateY(0); }}
            40% {{ transform: translateX(-50%) translateY(-8px); }}
            60% {{ transform: translateX(-50%) translateY(-4px); }}
        }}
        
        /* ========================================
           工具栏
           ======================================== */
        .toolbar {{
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            height: 60px;
            background: rgba(10, 12, 16, 0.95);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid var(--border-color);
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0 24px;
            z-index: 1000;
            transform: translateY(-100%);
            transition: transform 0.3s ease;
        }}
        
        .toolbar.visible {{
            transform: translateY(0);
        }}
        
        .toolbar-title {{
            font-size: 1rem;
            color: var(--accent-gold);
            font-weight: 500;
        }}
        
        .toolbar-actions {{
            display: flex;
            gap: 8px;
        }}
        
        .toolbar-btn {{
            padding: 8px 16px;
            background: transparent;
            border: 1px solid var(--border-color);
            border-radius: 6px;
            color: var(--text-secondary);
            cursor: pointer;
            font-size: 0.9rem;
            transition: all 0.2s;
        }}
        
        .toolbar-btn:hover {{
            background: var(--bg-hover);
            color: var(--text-primary);
            border-color: var(--accent-gold);
        }}
        
        .toolbar-btn.active {{
            background: var(--accent-gold);
            color: var(--bg-base);
            border-color: var(--accent-gold);
        }}
        
        /* ========================================
           阅读进度
           ======================================== */
        .progress-bar {{
            position: fixed;
            top: 60px;
            left: 0;
            right: 0;
            height: 3px;
            background: var(--border-color);
            z-index: 999;
            opacity: 0;
            transition: opacity 0.3s;
        }}
        
        .progress-bar.visible {{
            opacity: 1;
        }}
        
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, var(--accent-gold-dark), var(--accent-gold));
            width: 0%;
            transition: width 0.1s;
        }}
        
        /* ========================================
           目录
           ======================================== */
        .toc {{
            max-width: 800px;
            margin: 0 auto;
            padding: 80px 24px 100px;
        }}
        
        .toc-header {{
            text-align: center;
            margin-bottom: 60px;
        }}
        
        .toc-title {{
            font-family: var(--font-display);
            font-size: 2.5rem;
            color: var(--accent-gold);
            margin-bottom: 16px;
        }}
        
        .toc-subtitle {{
            color: var(--text-muted);
            font-size: 1rem;
        }}
        
        .toc-list {{
            list-style: none;
        }}
        
        .toc-item {{
            margin-bottom: 24px;
        }}
        
        .toc-chapter-link {{
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 20px 24px;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            color: var(--text-primary);
            text-decoration: none;
            transition: all 0.3s;
        }}
        
        .toc-chapter-link:hover {{
            background: var(--bg-hover);
            border-color: var(--accent-gold);
            transform: translateX(8px);
        }}
        
        .toc-chapter-num {{
            width: 48px;
            height: 48px;
            background: linear-gradient(135deg, var(--accent-gold) 0%, var(--accent-gold-dark) 100%);
            border-radius: 12px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.2rem;
            font-weight: 600;
            color: var(--bg-base);
            flex-shrink: 0;
        }}
        
        .toc-chapter-info {{
            flex: 1;
        }}
        
        .toc-chapter-title {{
            font-size: 1.1rem;
            font-weight: 500;
            margin-bottom: 4px;
        }}
        
        .toc-chapter-meta {{
            font-size: 0.85rem;
            color: var(--text-muted);
        }}
        
        .toc-sections {{
            list-style: none;
            margin-top: 12px;
            padding-left: 72px;
            display: none;
        }}
        
        .toc-item.expanded .toc-sections {{
            display: block;
        }}
        
        .toc-section-link {{
            display: block;
            padding: 10px 16px;
            color: var(--text-secondary);
            text-decoration: none;
            border-left: 2px solid var(--border-color);
            transition: all 0.2s;
            font-size: 0.95rem;
        }}
        
        .toc-section-link:hover {{
            color: var(--accent-gold);
            border-left-color: var(--accent-gold);
            padding-left: 24px;
        }}
        
        /* ========================================
           章节样式
           ======================================== */
        .chapter {{
            max-width: 720px;
            margin: 0 auto;
            padding: 80px 24px 120px;
        }}
        
        .chapter-header {{
            text-align: center;
            margin-bottom: 60px;
            padding: 48px 32px;
            background: var(--bg-card);
            border: 1px solid var(--border-color);
            border-radius: 16px;
        }}
        
        .chapter-label {{
            display: inline-block;
            padding: 6px 16px;
            background: rgba(212, 168, 75, 0.1);
            border: 1px solid var(--accent-gold);
            border-radius: 20px;
            color: var(--accent-gold);
            font-size: 0.85rem;
            letter-spacing: 0.15em;
            margin-bottom: 20px;
        }}
        
        .chapter-header h1 {{
            font-family: var(--font-display);
            font-size: 2.2rem;
            color: var(--text-primary);
            font-weight: 400;
            margin-bottom: 12px;
        }}
        
        .chapter-header .time-period {{
            color: var(--text-muted);
            font-size: 0.95rem;
        }}
        
        /* ========================================
           子节样式
           ======================================== */
        .section {{
            margin-bottom: 80px;
        }}
        
        .section-title {{
            font-size: 1.5rem;
            color: var(--accent-gold);
            margin-bottom: 32px;
            padding-bottom: 16px;
            border-bottom: 1px solid var(--border-color);
            font-weight: 500;
        }}
        
        .section-content {{
            text-align: justify;
        }}
        
        .section-content p {{
            text-indent: 2em;
            margin-bottom: 1.5em;
        }}
        
        .section-content .dialogue {{
            text-indent: 0;
            padding-left: 2em;
            border-left: 3px solid var(--accent-gold);
            margin: 2em 0;
            font-style: italic;
            color: var(--text-secondary);
        }}
        
        .section-content .scene-break {{
            text-align: center;
            margin: 3em 0;
            color: var(--accent-gold);
            letter-spacing: 1em;
            font-size: 1.2rem;
        }}
        
        .section-footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px dashed var(--border-color);
            text-align: right;
            color: var(--text-muted);
            font-size: 0.85rem;
        }}
        
        /* ========================================
           页脚
           ======================================== */
        footer {{
            text-align: center;
            padding: 80px 24px;
            background: var(--bg-elevated);
            border-top: 1px solid var(--border-color);
        }}
        
        .footer-logo {{
            font-size: 2rem;
            margin-bottom: 16px;
        }}
        
        .footer-title {{
            font-family: var(--font-display);
            font-size: 1.5rem;
            color: var(--accent-gold);
            margin-bottom: 8px;
        }}
        
        .footer-meta {{
            color: var(--text-muted);
            font-size: 0.9rem;
        }}
        
        /* ========================================
           返回顶部
           ======================================== */
        .back-to-top {{
            position: fixed;
            bottom: 32px;
            right: 32px;
            width: 48px;
            height: 48px;
            background: var(--accent-gold);
            color: var(--bg-base);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            text-decoration: none;
            font-size: 1.5rem;
            box-shadow: var(--shadow-lg);
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s;
            z-index: 998;
        }}
        
        .back-to-top.visible {{
            opacity: 1;
            visibility: visible;
        }}
        
        .back-to-top:hover {{
            transform: translateY(-4px);
            box-shadow: 0 12px 32px rgba(212, 168, 75, 0.4);
        }}
        
        /* ========================================
           响应式
           ======================================== */
        @media (max-width: 768px) {{
            .book-title {{
                font-size: 2.5rem;
            }}
            
            .book-stats {{
                flex-direction: column;
                gap: 24px;
            }}
            
            .author-card {{
                padding: 12px 24px;
            }}
            
            .chapter {{
                padding: 60px 16px 80px;
            }}
            
            .chapter-header {{
                padding: 32px 20px;
            }}
            
            .chapter-header h1 {{
                font-size: 1.8rem;
            }}
            
            .toc-chapter-link {{
                padding: 16px;
            }}
            
            .toc-sections {{
                padding-left: 16px;
            }}
        }}
        
        /* ========================================
           打印样式
           ======================================== */
        @media print {{
            .toolbar,
            .progress-bar,
            .back-to-top,
            .scroll-indicator {{
                display: none !important;
            }}
            
            .cover {{
                page-break-after: always;
            }}
            
            .chapter {{
                page-break-before: always;
            }}
            
            body {{
                background: white;
                color: black;
            }}
            
            .chapter-header {{
                background: #f5f5f5;
                border-color: #ddd;
            }}
        }}
        
        /* ========================================
           字体大小调节
           ======================================== */
        body.font-small {{
            --font-size-base: 16px;
            --line-height-base: 1.8;
        }}
        
        body.font-large {{
            --font-size-base: 20px;
            --line-height-base: 2.2;
        }}
    </style>
</head>
<body>
    <!-- 工具栏 -->
    <nav class="toolbar" id="toolbar">
        <span class="toolbar-title">{book_title}</span>
        <div class="toolbar-actions">
            <button class="toolbar-btn" onclick="toggleToc()">目录</button>
            <button class="toolbar-btn" onclick="toggleFontSize()">字号</button>
            <button class="toolbar-btn" onclick="toggleTheme()">主题</button>
            <button class="toolbar-btn" onclick="window.print()">打印</button>
        </div>
    </nav>
    
    <!-- 阅读进度 -->
    <div class="progress-bar" id="progressBar">
        <div class="progress-fill" id="progressFill"></div>
    </div>

    <!-- 封面 -->
    <header class="cover" id="cover">
        <div class="cover-background"></div>
        <div class="cover-pattern"></div>
        <div class="cover-content">
            <span class="book-badge">人生回忆录</span>
            <h1 class="book-title">{book_title}</h1>
            <p class="book-subtitle">{subtitle}</p>
            <div class="author-card">
                <div class="author-avatar">于</div>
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
        <div class="scroll-indicator">
            <span>向下滚动开始阅读</span>
            <svg viewBox="0 0 24 24" fill="none" stroke-width="2" stroke-linecap="round">
                <path d="M12 5v14M5 12l7 7 7-7"/>
            </svg>
        </div>
    </header>

    <!-- 目录 -->
    <section class="toc" id="toc">
        <div class="toc-header">
            <h2 class="toc-title">目录</h2>
            <p class="toc-subtitle">点击章节展开详细目录</p>
        </div>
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
        <div class="footer-logo">📖</div>
        <p class="footer-title">{protagonist_name}的人生回忆录</p>
        <p class="footer-meta">AI 智能生成 · {datetime.now().strftime('%Y年%m月')}</p>
    </footer>

    <!-- 返回顶部 -->
    <a href="#cover" class="back-to-top" id="backToTop" title="返回顶部">↑</a>

    <script>
        // 工具栏显示
        const toolbar = document.getElementById('toolbar');
        const progressBar = document.getElementById('progressBar');
        const progressFill = document.getElementById('progressFill');
        const backToTop = document.getElementById('backToTop');
        
        window.addEventListener('scroll', () => {{
            const scrollY = window.pageYOffset;
            const docHeight = document.body.scrollHeight - window.innerHeight;
            const progress = (scrollY / docHeight) * 100;
            
            // 工具栏
            if (scrollY > 300) {{
                toolbar.classList.add('visible');
                progressBar.classList.add('visible');
            }} else {{
                toolbar.classList.remove('visible');
                progressBar.classList.remove('visible');
            }}
            
            // 进度条
            progressFill.style.width = progress + '%';
            
            // 返回顶部
            if (scrollY > 500) {{
                backToTop.classList.add('visible');
            }} else {{
                backToTop.classList.remove('visible');
            }}
        }});
        
        // 目录展开/折叠
        document.querySelectorAll('.toc-chapter-link').forEach(link => {{
            link.addEventListener('click', (e) => {{
                const item = link.closest('.toc-item');
                if (item.querySelector('.toc-sections')) {{
                    e.preventDefault();
                    item.classList.toggle('expanded');
                }}
            }});
        }});
        
        // 切换目录
        function toggleToc() {{
            const toc = document.getElementById('toc');
            toc.scrollIntoView({{ behavior: 'smooth' }});
        }}
        
        // 切换字体大小
        let fontSizeState = 0;
        function toggleFontSize() {{
            document.body.classList.remove('font-small', 'font-large');
            fontSizeState = (fontSizeState + 1) % 3;
            if (fontSizeState === 1) document.body.classList.add('font-large');
            if (fontSizeState === 2) document.body.classList.add('font-small');
        }}
        
        // 切换主题
        function toggleTheme() {{
            const html = document.documentElement;
            const currentTheme = html.getAttribute('data-theme');
            html.setAttribute('data-theme', currentTheme === 'light' ? 'dark' : 'light');
        }}
    </script>
</body>
</html>'''
    
    return html


def _generate_toc_v2(chapters: List[Dict], preface: str, epilogue: str) -> str:
    """生成目录 HTML v2"""
    items = []
    
    if preface:
        items.append('''
        <li class="toc-item">
            <a href="#preface" class="toc-chapter-link">
                <span class="toc-chapter-num">序</span>
                <span class="toc-chapter-info">
                    <span class="toc-chapter-title">序言</span>
                </span>
            </a>
        </li>
        ''')
    
    for i, chapter in enumerate(chapters, 1):
        sections_html = ""
        sections = chapter.get("sections", [])
        if sections:
            section_items = []
            for j, section in enumerate(sections, 1):
                section_items.append(f'''
                <li>
                    <a href="#section-{i}-{j}" class="toc-section-link">
                        {j}. {section.get("title", "")}
                    </a>
                </li>
                ''')
            sections_html = f'<ul class="toc-sections">{"".join(section_items)}</ul>'
        
        items.append(f'''
        <li class="toc-item">
            <a href="#chapter-{i}" class="toc-chapter-link">
                <span class="toc-chapter-num">{i}</span>
                <span class="toc-chapter-info">
                    <span class="toc-chapter-title">{chapter.get("title", "")}</span>
                    <span class="toc-chapter-meta">{chapter.get("time_period", "")} · {len(sections)}节</span>
                </span>
            </a>
            {sections_html}
        </li>
        ''')
    
    if epilogue:
        items.append('''
        <li class="toc-item">
            <a href="#epilogue" class="toc-chapter-link">
                <span class="toc-chapter-num">后</span>
                <span class="toc-chapter-info">
                    <span class="toc-chapter-title">后记</span>
                </span>
            </a>
        </li>
        ''')
    
    return f'<ul class="toc-list">{"".join(items)}</ul>'


def _generate_content_v2(chapters: List[Dict]) -> str:
    """生成正文内容 HTML v2"""
    html_parts = []
    
    for i, chapter in enumerate(chapters, 1):
        chapter_id = f"chapter-{i}"
        
        html_parts.append(f'''
        <article class="chapter" id="{chapter_id}" data-chapter="{i}">
            <div class="chapter-header">
                <span class="chapter-label">第 {i} 章</span>
                <h1>{chapter.get("title", "")}</h1>
                <span class="time-period">{chapter.get("time_period", "")}</span>
            </div>
        ''')
        
        for j, section in enumerate(chapter.get("sections", []), 1):
            section_id = f"section-{i}-{j}"
            content = _format_content_v2(section.get("content", ""))
            word_count = len(section.get("content", ""))
            
            html_parts.append(f'''
            <section class="section" id="{section_id}">
                <h2 class="section-title">{j}. {section.get("title", "")}</h2>
                <div class="section-content">
                    {content}
                </div>
                <div class="section-footer">
                    本节约 {word_count:,} 字
                </div>
            </section>
            ''')
        
        html_parts.append('</article>')
    
    return '\n'.join(html_parts)


def _format_content_v2(text: str) -> str:
    """格式化内容为 HTML v2"""
    if not text:
        return ""
    
    paragraphs = text.strip().split('\n\n')
    html_parts = []
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        if para in ['* * *', '---', '***', '···']:
            html_parts.append('<div class="scene-break">· · ·</div>')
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
                {"title": "雪夜降生", "content": "测试内容..." * 200},
                {"title": "于家庄", "content": "测试内容..." * 200},
            ]
        }
    ]
    
    html = generate_ebook_html_v2(
        book_title="父亲的山河岁月",
        subtitle="一个普通人的不平凡人生",
        protagonist_name="于永乐",
        chapters=test_chapters,
        preface="这是序言内容...",
        epilogue="这是后记内容..."
    )
    
    with open("output/test_ebook_v2.html", "w", encoding="utf-8") as f:
        f.write(html)
    
    print("✅ 测试电子书 v2 已生成: output/test_ebook_v2.html")

