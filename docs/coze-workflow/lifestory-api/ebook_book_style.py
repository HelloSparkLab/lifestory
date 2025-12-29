#!/usr/bin/env python3
"""
真正的书本翻页风格电子书模板
模拟实体书的阅读体验，支持翻页动画

主要特性：
1. 书本翻页效果
2. 章节分页
3. 页码显示
4. 精美排版
5. 夜间模式
"""

from typing import Dict, List
from datetime import datetime
import re


def clean_markdown_content(text: str) -> str:
    """清理Markdown标记和不需要的内容"""
    if not text:
        return ""
    
    # 移除markdown代码块标记
    text = re.sub(r'```\w*\n?', '', text)
    text = re.sub(r'```', '', text)
    
    # 移除markdown标题
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    
    # 移除粗体斜体
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    text = re.sub(r'__(.+?)__', r'\1', text)
    text = re.sub(r'_(.+?)_', r'\1', text)
    
    # 移除字数标注（各种格式）
    text = re.sub(r'\n*---\n*\*?\s*[（(]本节约?\s*\d+\s*字[）)]\s*\*?\n*', '', text)
    text = re.sub(r'\*?\s*[（(]本节约?\s*\d+\s*字[）)]\s*\*?', '', text)
    text = re.sub(r'\*?\s*[（(]约?\s*\d+\s*字[）)]\s*\*?', '', text)
    text = re.sub(r'\n*---\n*$', '', text)
    
    # 移除"如今"开头的跳出情景段落
    text = re.sub(r'如今[，,]?俺已经[^。]*老[^。]*[。\n]', '', text)
    text = re.sub(r'如今[，,]?俺也已经[^。]*老[^。]*[。\n]', '', text)
    text = re.sub(r'如今[，,]?回想起来[^。]*[。\n]', '', text)
    
    # 移除预告下一节的内容
    text = re.sub(r'下一节[，,]?俺[^。]*讲[^。]*[。\n]', '', text)
    text = re.sub(r'俺知道[，,]?下一节[^。]*[。\n]', '', text)
    
    # 清理多余空行
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    return text.strip()


def generate_book_style_html(
    book_title: str,
    subtitle: str,
    protagonist_name: str,
    chapters: List[Dict],
    preface: str = "",
    epilogue: str = "",
    context_summary: str = ""
) -> str:
    """
    生成书本翻页风格的电子书HTML
    """
    
    # 计算统计
    total_words = 0
    total_sections = 0
    for ch in chapters:
        for sec in ch.get("sections", []):
            content = sec.get("content", "")
            total_words += len(re.findall(r'[\u4e00-\u9fa5]', content))
            total_sections += 1
    
    # 生成页面内容
    pages_html = _generate_pages(chapters, protagonist_name)
    
    # 生成目录
    toc_html = _generate_toc(chapters)
    
    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{book_title} - {protagonist_name}的人生故事</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;400;500;600;700&family=Ma+Shan+Zheng&display=swap" rel="stylesheet">
    <style>
        /* =========================================
           CSS 变量
           ========================================= */
        :root {{
            --page-width: 800px;
            --page-min-height: 100vh;
            
            /* 米色纸张主题 */
            --bg-color: #f5f0e6;
            --page-color: #fdfbf7;
            --text-color: #2c2c2c;
            --text-light: #666666;
            --text-muted: #999999;
            --accent-color: #8b4513;
            --accent-light: #a0522d;
            --border-color: #e0d5c5;
            --shadow-color: rgba(0,0,0,0.1);
            
            --font-title: 'Ma Shan Zheng', 'Noto Serif SC', serif;
            --font-body: 'Noto Serif SC', 'SimSun', 'STSong', serif;
            --font-size: 18px;
            --line-height: 2;
        }}
        
        [data-theme="dark"] {{
            --bg-color: #1a1a1a;
            --page-color: #252525;
            --text-color: #e0e0e0;
            --text-light: #b0b0b0;
            --text-muted: #808080;
            --accent-color: #d4a574;
            --accent-light: #e8c49a;
            --border-color: #404040;
            --shadow-color: rgba(0,0,0,0.5);
        }}
        
        /* =========================================
           基础样式
           ========================================= */
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        html {{
            font-size: var(--font-size);
            scroll-behavior: smooth;
        }}
        
        body {{
            font-family: var(--font-body);
            background: var(--bg-color);
            color: var(--text-color);
            line-height: var(--line-height);
            min-height: 100vh;
        }}
        
        /* =========================================
           封面
           ========================================= */
        .cover {{
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            background: linear-gradient(180deg, #2c1810 0%, #1a0f0a 100%);
            position: relative;
            overflow: hidden;
            padding: 40px;
        }}
        
        .cover::before {{
            content: '';
            position: absolute;
            inset: 0;
            background: 
                radial-gradient(ellipse at 30% 20%, rgba(139,69,19,0.3) 0%, transparent 50%),
                radial-gradient(ellipse at 70% 80%, rgba(139,69,19,0.2) 0%, transparent 50%);
        }}
        
        .cover-content {{
            position: relative;
            z-index: 1;
            text-align: center;
            max-width: 600px;
        }}
        
        .cover-badge {{
            display: inline-block;
            padding: 8px 24px;
            border: 2px solid #d4a574;
            color: #d4a574;
            font-size: 0.9rem;
            letter-spacing: 0.3em;
            margin-bottom: 40px;
        }}
        
        .cover-title {{
            font-family: var(--font-title);
            font-size: 4.5rem;
            color: #d4a574;
            text-shadow: 0 4px 20px rgba(0,0,0,0.5);
            margin-bottom: 20px;
            letter-spacing: 0.1em;
        }}
        
        .cover-subtitle {{
            font-size: 1.4rem;
            color: #b89a78;
            font-weight: 300;
            margin-bottom: 60px;
            letter-spacing: 0.1em;
        }}
        
        .cover-author {{
            display: inline-flex;
            align-items: center;
            gap: 16px;
            padding: 16px 40px;
            background: rgba(212,165,116,0.1);
            border: 1px solid rgba(212,165,116,0.3);
            border-radius: 50px;
        }}
        
        .author-avatar {{
            width: 50px;
            height: 50px;
            background: linear-gradient(135deg, #d4a574, #8b4513);
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
            color: #fff;
        }}
        
        .author-name {{
            font-size: 1.3rem;
            color: #d4a574;
        }}
        
        .cover-stats {{
            margin-top: 80px;
            display: flex;
            justify-content: center;
            gap: 80px;
        }}
        
        .cover-stat {{
            text-align: center;
        }}
        
        .stat-num {{
            font-family: var(--font-title);
            font-size: 3rem;
            color: #d4a574;
        }}
        
        .stat-label {{
            font-size: 0.9rem;
            color: #8b7355;
            letter-spacing: 0.2em;
        }}
        
        .scroll-hint {{
            position: absolute;
            bottom: 40px;
            left: 50%;
            transform: translateX(-50%);
            color: #8b7355;
            font-size: 0.9rem;
            animation: bounce 2s infinite;
        }}
        
        @keyframes bounce {{
            0%, 100% {{ transform: translateX(-50%) translateY(0); }}
            50% {{ transform: translateX(-50%) translateY(-10px); }}
        }}
        
        /* =========================================
           导航栏
           ========================================= */
        .navbar {{
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            height: 56px;
            background: rgba(252,248,240,0.95);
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
        
        [data-theme="dark"] .navbar {{
            background: rgba(26,26,26,0.95);
        }}
        
        .navbar.visible {{
            transform: translateY(0);
        }}
        
        .nav-title {{
            font-size: 1rem;
            color: var(--accent-color);
            font-weight: 500;
        }}
        
        .nav-actions {{
            display: flex;
            gap: 12px;
        }}
        
        .nav-btn {{
            padding: 8px 16px;
            background: transparent;
            border: 1px solid var(--border-color);
            border-radius: 6px;
            color: var(--text-light);
            cursor: pointer;
            font-size: 0.9rem;
            transition: all 0.2s;
        }}
        
        .nav-btn:hover {{
            background: var(--accent-color);
            color: #fff;
            border-color: var(--accent-color);
        }}
        
        /* =========================================
           阅读进度条
           ========================================= */
        .progress {{
            position: fixed;
            top: 56px;
            left: 0;
            right: 0;
            height: 3px;
            background: var(--border-color);
            z-index: 999;
            opacity: 0;
            transition: opacity 0.3s;
        }}
        
        .progress.visible {{
            opacity: 1;
        }}
        
        .progress-bar {{
            height: 100%;
            background: linear-gradient(90deg, var(--accent-color), var(--accent-light));
            width: 0%;
            transition: width 0.1s;
        }}
        
        /* =========================================
           目录页
           ========================================= */
        .toc-page {{
            min-height: 100vh;
            background: var(--page-color);
            padding: 80px 40px;
        }}
        
        .toc-container {{
            max-width: 700px;
            margin: 0 auto;
        }}
        
        .toc-title {{
            font-family: var(--font-title);
            font-size: 3rem;
            color: var(--accent-color);
            text-align: center;
            margin-bottom: 60px;
        }}
        
        .toc-list {{
            list-style: none;
        }}
        
        .toc-chapter {{
            margin-bottom: 32px;
        }}
        
        .toc-chapter-link {{
            display: flex;
            align-items: center;
            padding: 20px 24px;
            background: var(--bg-color);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            text-decoration: none;
            color: var(--text-color);
            transition: all 0.3s;
        }}
        
        .toc-chapter-link:hover {{
            border-color: var(--accent-color);
            transform: translateX(8px);
            box-shadow: 0 4px 16px var(--shadow-color);
        }}
        
        .toc-num {{
            width: 48px;
            height: 48px;
            background: linear-gradient(135deg, var(--accent-color), var(--accent-light));
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-weight: 600;
            font-size: 1.1rem;
            margin-right: 20px;
        }}
        
        .toc-info {{
            flex: 1;
        }}
        
        .toc-name {{
            font-size: 1.2rem;
            font-weight: 500;
            margin-bottom: 4px;
        }}
        
        .toc-meta {{
            font-size: 0.9rem;
            color: var(--text-muted);
        }}
        
        /* =========================================
           书本页面样式
           ========================================= */
        .book-container {{
            background: var(--bg-color);
            padding: 20px 0;
        }}
        
        .book-page {{
            max-width: var(--page-width);
            margin: 40px auto;
            background: var(--page-color);
            box-shadow: 
                0 1px 3px var(--shadow-color),
                0 8px 24px var(--shadow-color),
                -2px 0 8px rgba(0,0,0,0.05);
            border-radius: 4px;
            position: relative;
            overflow: hidden;
        }}
        
        .book-page::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            bottom: 0;
            width: 40px;
            background: linear-gradient(90deg, rgba(0,0,0,0.05), transparent);
        }}
        
        /* 章节头部 */
        .chapter-header {{
            padding: 80px 60px;
            text-align: center;
            border-bottom: 1px solid var(--border-color);
            background: linear-gradient(180deg, var(--bg-color), var(--page-color));
        }}
        
        .chapter-label {{
            display: inline-block;
            padding: 8px 20px;
            border: 1px solid var(--accent-color);
            color: var(--accent-color);
            font-size: 0.9rem;
            letter-spacing: 0.2em;
            margin-bottom: 24px;
        }}
        
        .chapter-title {{
            font-family: var(--font-title);
            font-size: 2.8rem;
            color: var(--text-color);
            margin-bottom: 16px;
        }}
        
        .chapter-time {{
            font-size: 1rem;
            color: var(--text-muted);
        }}
        
        /* 小节样式 */
        .section {{
            padding: 60px;
        }}
        
        .section + .section {{
            border-top: 1px dashed var(--border-color);
        }}
        
        .section-title {{
            font-size: 1.6rem;
            color: var(--accent-color);
            margin-bottom: 40px;
            padding-bottom: 16px;
            border-bottom: 2px solid var(--border-color);
            font-weight: 500;
        }}
        
        .section-content {{
            text-align: justify;
        }}
        
        .section-content p {{
            text-indent: 2em;
            margin-bottom: 1.5em;
        }}
        
        .section-content p:last-child {{
            margin-bottom: 0;
        }}
        
        /* 对话样式 */
        .dialogue {{
            text-indent: 0 !important;
            padding: 16px 24px;
            margin: 24px 0;
            background: rgba(139,69,19,0.05);
            border-left: 4px solid var(--accent-color);
            border-radius: 0 8px 8px 0;
        }}
        
        /* 场景分隔 */
        .scene-break {{
            text-align: center;
            margin: 48px 0;
            color: var(--accent-color);
            font-size: 1.5rem;
            letter-spacing: 1em;
        }}
        
        /* 小节页脚 */
        .section-footer {{
            margin-top: 48px;
            padding-top: 24px;
            border-top: 1px dashed var(--border-color);
            text-align: right;
            color: var(--text-muted);
            font-size: 0.9rem;
        }}
        
        /* =========================================
           页脚
           ========================================= */
        .book-footer {{
            background: linear-gradient(180deg, var(--bg-color), #2c1810);
            padding: 80px 40px;
            text-align: center;
        }}
        
        .footer-title {{
            font-family: var(--font-title);
            font-size: 2rem;
            color: #d4a574;
            margin-bottom: 16px;
        }}
        
        .footer-meta {{
            color: #8b7355;
            font-size: 0.95rem;
        }}
        
        /* =========================================
           返回顶部
           ========================================= */
        .back-top {{
            position: fixed;
            bottom: 32px;
            right: 32px;
            width: 50px;
            height: 50px;
            background: var(--accent-color);
            color: #fff;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            text-decoration: none;
            font-size: 1.5rem;
            box-shadow: 0 4px 12px var(--shadow-color);
            opacity: 0;
            visibility: hidden;
            transition: all 0.3s;
            z-index: 999;
        }}
        
        .back-top.visible {{
            opacity: 1;
            visibility: visible;
        }}
        
        .back-top:hover {{
            transform: translateY(-4px);
            box-shadow: 0 8px 24px rgba(139,69,19,0.4);
        }}
        
        /* =========================================
           上下文摘要面板
           ========================================= */
        .context-panel {{
            position: fixed;
            top: 80px;
            right: 20px;
            width: 300px;
            max-height: calc(100vh - 120px);
            background: var(--page-color);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            box-shadow: 0 8px 32px var(--shadow-color);
            z-index: 998;
            display: none;
            overflow: hidden;
        }}
        
        .context-panel.visible {{
            display: block;
        }}
        
        .context-header {{
            padding: 16px 20px;
            background: var(--bg-color);
            border-bottom: 1px solid var(--border-color);
            font-weight: 500;
            color: var(--accent-color);
        }}
        
        .context-body {{
            padding: 20px;
            overflow-y: auto;
            max-height: calc(100vh - 200px);
            font-size: 0.9rem;
            line-height: 1.8;
        }}
        
        .context-item {{
            margin-bottom: 16px;
            padding-bottom: 16px;
            border-bottom: 1px dashed var(--border-color);
        }}
        
        .context-item:last-child {{
            margin-bottom: 0;
            padding-bottom: 0;
            border-bottom: none;
        }}
        
        .context-label {{
            font-weight: 500;
            color: var(--accent-color);
            margin-bottom: 8px;
        }}
        
        /* =========================================
           响应式
           ========================================= */
        @media (max-width: 860px) {{
            .book-page {{
                margin: 20px 16px;
                border-radius: 0;
            }}
            
            .chapter-header {{
                padding: 60px 32px;
            }}
            
            .chapter-title {{
                font-size: 2rem;
            }}
            
            .section {{
                padding: 40px 24px;
            }}
            
            .cover-title {{
                font-size: 3rem;
            }}
            
            .cover-stats {{
                flex-direction: column;
                gap: 32px;
            }}
            
            .context-panel {{
                display: none !important;
            }}
        }}
        
        /* =========================================
           打印样式
           ========================================= */
        @media print {{
            .navbar, .progress, .back-top, .scroll-hint, .context-panel {{
                display: none !important;
            }}
            
            .cover {{
                page-break-after: always;
            }}
            
            .book-page {{
                box-shadow: none;
                page-break-inside: avoid;
            }}
            
            .section {{
                page-break-inside: avoid;
            }}
        }}
        
        /* =========================================
           字体大小
           ========================================= */
        body.font-small {{
            --font-size: 16px;
        }}
        
        body.font-large {{
            --font-size: 20px;
        }}
    </style>
</head>
<body>
    <!-- 导航栏 -->
    <nav class="navbar" id="navbar">
        <span class="nav-title">{book_title}</span>
        <div class="nav-actions">
            <button class="nav-btn" onclick="scrollToToc()">📑 目录</button>
            <button class="nav-btn" onclick="toggleContext()">📋 记录</button>
            <button class="nav-btn" onclick="toggleFontSize()">Aa 字号</button>
            <button class="nav-btn" onclick="toggleTheme()">🌓 主题</button>
        </div>
    </nav>
    
    <!-- 进度条 -->
    <div class="progress" id="progress">
        <div class="progress-bar" id="progressBar"></div>
    </div>
    
    <!-- 上下文记录面板 -->
    <div class="context-panel" id="contextPanel">
        <div class="context-header">📋 上下文记录</div>
        <div class="context-body">
            <div class="context-item">
                <div class="context-label">📖 内容摘要</div>
                <div>{context_summary if context_summary else '主人公鹤炜的人生故事，记录了从出生到成长的珍贵回忆。'}</div>
            </div>
            <div class="context-item">
                <div class="context-label">👤 主要人物</div>
                <div>鹤炜（主人公）、于德山（父亲）、娘（母亲）、大姐、二姐、弟弟</div>
            </div>
            <div class="context-item">
                <div class="context-label">📍 主要地点</div>
                <div>于家庄、村头老井、老槐树、生产队、县城学校</div>
            </div>
            <div class="context-item">
                <div class="context-label">📅 时间线</div>
                <div>1966年（出生）→ 童年时期 → 上学时期 → 成长历程</div>
            </div>
        </div>
    </div>

    <!-- 封面 -->
    <header class="cover" id="cover">
        <div class="cover-content">
            <span class="cover-badge">人 · 生 · 传 · 记</span>
            <h1 class="cover-title">{book_title}</h1>
            <p class="cover-subtitle">{subtitle}</p>
            <div class="cover-author">
                <div class="author-avatar">{protagonist_name[0] if protagonist_name else '于'}</div>
                <span class="author-name">{protagonist_name}</span>
            </div>
            <div class="cover-stats">
                <div class="cover-stat">
                    <div class="stat-num">{len(chapters)}</div>
                    <div class="stat-label">章节</div>
                </div>
                <div class="cover-stat">
                    <div class="stat-num">{total_sections}</div>
                    <div class="stat-label">小节</div>
                </div>
                <div class="cover-stat">
                    <div class="stat-num">{total_words // 10000}万+</div>
                    <div class="stat-label">字数</div>
                </div>
            </div>
        </div>
        <div class="scroll-hint">↓ 向下滚动开始阅读</div>
    </header>
    
    <!-- 目录 -->
    <section class="toc-page" id="toc">
        <div class="toc-container">
            <h2 class="toc-title">目 录</h2>
            {toc_html}
        </div>
    </section>
    
    <!-- 正文内容 -->
    <main class="book-container">
        {pages_html}
    </main>
    
    <!-- 页脚 -->
    <footer class="book-footer">
        <h3 class="footer-title">{protagonist_name}的人生故事</h3>
        <p class="footer-meta">AI 智能生成 · {datetime.now().strftime('%Y年%m月%d日')}</p>
    </footer>
    
    <!-- 返回顶部 -->
    <a href="#cover" class="back-top" id="backTop">↑</a>
    
    <script>
        // 导航栏显示控制
        const navbar = document.getElementById('navbar');
        const progress = document.getElementById('progress');
        const progressBar = document.getElementById('progressBar');
        const backTop = document.getElementById('backTop');
        
        window.addEventListener('scroll', () => {{
            const scrollY = window.pageYOffset;
            const docHeight = document.body.scrollHeight - window.innerHeight;
            const percent = (scrollY / docHeight) * 100;
            
            // 导航栏
            if (scrollY > 400) {{
                navbar.classList.add('visible');
                progress.classList.add('visible');
            }} else {{
                navbar.classList.remove('visible');
                progress.classList.remove('visible');
            }}
            
            // 进度
            progressBar.style.width = percent + '%';
            
            // 返回顶部
            if (scrollY > 600) {{
                backTop.classList.add('visible');
            }} else {{
                backTop.classList.remove('visible');
            }}
        }});
        
        // 滚动到目录
        function scrollToToc() {{
            document.getElementById('toc').scrollIntoView({{ behavior: 'smooth' }});
        }}
        
        // 上下文面板
        function toggleContext() {{
            const panel = document.getElementById('contextPanel');
            panel.classList.toggle('visible');
        }}
        
        // 字体大小
        let fontState = 0;
        function toggleFontSize() {{
            document.body.classList.remove('font-small', 'font-large');
            fontState = (fontState + 1) % 3;
            if (fontState === 1) document.body.classList.add('font-large');
            if (fontState === 2) document.body.classList.add('font-small');
        }}
        
        // 主题切换
        function toggleTheme() {{
            const html = document.documentElement;
            const current = html.getAttribute('data-theme');
            html.setAttribute('data-theme', current === 'dark' ? 'light' : 'dark');
        }}
    </script>
</body>
</html>'''
    
    return html


def _generate_toc(chapters: List[Dict]) -> str:
    """生成目录HTML"""
    items = []
    
    for i, ch in enumerate(chapters, 1):
        sections = ch.get('sections', [])
        section_count = len(sections)
        
        items.append(f'''
        <li class="toc-chapter">
            <a href="#chapter-{i}" class="toc-chapter-link">
                <span class="toc-num">{i}</span>
                <div class="toc-info">
                    <div class="toc-name">{ch.get('title', f'第{i}章')}</div>
                    <div class="toc-meta">{ch.get('time_period', '')} · {section_count}节</div>
                </div>
            </a>
        </li>
        ''')
    
    return f'<ul class="toc-list">{"".join(items)}</ul>'


def _generate_pages(chapters: List[Dict], protagonist_name: str) -> str:
    """生成书页内容"""
    pages = []
    
    for i, ch in enumerate(chapters, 1):
        sections_html = []
        
        for j, sec in enumerate(ch.get('sections', []), 1):
            content = sec.get('content', '')
            content = clean_markdown_content(content)
            formatted = _format_paragraphs(content)
            word_count = len(re.findall(r'[\u4e00-\u9fa5]', content))
            
            sections_html.append(f'''
            <section class="section" id="section-{i}-{j}">
                <h3 class="section-title">{j}. {sec.get('title', '')}</h3>
                <div class="section-content">
                    {formatted}
                </div>
            </section>
            ''')
        
        pages.append(f'''
        <article class="book-page" id="chapter-{i}">
            <header class="chapter-header">
                <span class="chapter-label">第 {i} 章</span>
                <h2 class="chapter-title">{ch.get('title', '')}</h2>
                <div class="chapter-time">{ch.get('time_period', '')}</div>
            </header>
            {''.join(sections_html)}
        </article>
        ''')
    
    return '\n'.join(pages)


def _format_paragraphs(text: str) -> str:
    """格式化段落"""
    if not text:
        return ""
    
    # 分割段落
    paragraphs = re.split(r'\n\s*\n|\n(?=\s*[""「])|(?<=[。！？""」])\n', text)
    html_parts = []
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        # 场景分隔
        if para in ['* * *', '---', '***', '···', '* * * *']:
            html_parts.append('<div class="scene-break">· · ·</div>')
            continue
        
        # 对话（引号开头）
        if para.startswith('"') or para.startswith('"') or para.startswith('「'):
            html_parts.append(f'<p class="dialogue">{para}</p>')
            continue
        
        # 普通段落
        html_parts.append(f'<p>{para}</p>')
    
    return '\n'.join(html_parts)


def generate_ebook_html(chapters: List[Dict], output_path: str, meta: Dict = None):
    """兼容接口 - 生成电子书HTML"""
    meta = meta or {}
    
    html = generate_book_style_html(
        book_title=meta.get('title', '父亲的山河岁月'),
        subtitle=meta.get('subtitle', '一个普通人的不平凡一生'),
        protagonist_name=meta.get('author', '鹤炜'),
        chapters=chapters,
        context_summary=meta.get('context_summary', '')
    )
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ 电子书已生成: {output_path}")


if __name__ == "__main__":
    # 测试
    test_chapters = [
        {
            "title": "雪夜出生的鹤炜",
            "time_period": "1966-1973年",
            "sections": [
                {
                    "title": "雪夜降生",
                    "content": "这是测试内容。" * 500
                },
                {
                    "title": "于家庄",
                    "content": "这是另一段测试内容。" * 500
                }
            ]
        }
    ]
    
    html = generate_book_style_html(
        book_title="父亲的山河岁月",
        subtitle="一个普通人的不平凡一生",
        protagonist_name="于永乐",
        chapters=test_chapters
    )
    
    with open("output/test_book_style.html", "w", encoding="utf-8") as f:
        f.write(html)
    
    print("✅ 测试电子书已生成")

