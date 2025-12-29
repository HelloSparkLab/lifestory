#!/usr/bin/env python3
"""
真实书本HTML模板
一页一页翻页效果，像真正的书一样
"""

import re
from typing import Dict, List


def generate_book_html(data: Dict) -> str:
    """生成书本样式HTML"""
    
    title = data.get("title", "人生传记")
    chapters = data.get("chapters", [])
    cost = data.get("cost", {})
    
    # 将内容分页（每页约800字）
    pages = []
    
    # 封面页
    pages.append({
        "type": "cover",
        "content": f"""
            <div class="cover-badge">人生回忆录</div>
            <h1 class="cover-title">{title}</h1>
            <p class="cover-subtitle">一个普通人的不平凡人生</p>
            <div class="cover-author">
                <div class="author-avatar">于</div>
                <span>于永乐 著</span>
            </div>
        """
    })
    
    # 版权页
    pages.append({
        "type": "copyright",
        "content": f"""
            <h2>版权信息</h2>
            <div class="copyright-info">
                <p><strong>书名：</strong>{title}</p>
                <p><strong>作者：</strong>于永乐</p>
                <p><strong>生成时间：</strong>{data.get('generated_at', '')}</p>
                <p><strong>AI生成统计：</strong></p>
                <ul>
                    <li>API调用次数：{cost.get('total_requests', 0)}</li>
                    <li>总Token数：{cost.get('total_input_tokens', 0) + cost.get('total_output_tokens', 0):,}</li>
                    <li>生成耗时：{cost.get('total_time_seconds', 0):.1f}秒</li>
                    <li>估算成本：¥{cost.get('estimated_cost_cny', 0):.4f}</li>
                </ul>
            </div>
        """
    })
    
    # 目录页
    toc_content = "<h2>目 录</h2><div class='toc-list'>"
    page_num = 4  # 从第4页开始（封面、版权、目录）
    
    for chapter in chapters:
        toc_content += f"<div class='toc-chapter'>"
        toc_content += f"<span>第{chapter['chapter_num']}章 {chapter['title']}</span>"
        toc_content += f"<span class='toc-page'>{page_num}</span>"
        toc_content += "</div>"
        
        for section in chapter.get("sections", []):
            toc_content += f"<div class='toc-section'>"
            toc_content += f"<span>{section['section_num']}. {section['title']}</span>"
            toc_content += f"<span class='toc-page'>{page_num}</span>"
            toc_content += "</div>"
            # 估算每节占用的页数
            word_count = section.get('word_count', 0)
            page_num += max(1, word_count // 800)
    
    toc_content += "</div>"
    pages.append({"type": "toc", "content": toc_content})
    
    # 正文页
    for chapter in chapters:
        # 章节标题页
        pages.append({
            "type": "chapter-title",
            "content": f"""
                <div class="chapter-number">第{chapter['chapter_num']}章</div>
                <h1 class="chapter-name">{chapter['title']}</h1>
                <p class="chapter-period">{chapter.get('time_period', '')}</p>
            """
        })
        
        # 每节内容分页
        for section in chapter.get("sections", []):
            content = section.get("content", "")
            section_title = section.get("title", "")
            
            # 处理Markdown
            content = process_markdown(content)
            
            # 分页（每页约800字）
            paragraphs = content.split("</p>")
            current_page = f"<h2 class='section-title'>{section['section_num']}. {section_title}</h2>"
            current_length = 0
            
            for para in paragraphs:
                if not para.strip():
                    continue
                
                para = para + "</p>"
                para_length = len(re.sub(r'<[^>]+>', '', para))
                
                if current_length + para_length > 800 and current_length > 0:
                    # 新页
                    pages.append({
                        "type": "content",
                        "content": current_page
                    })
                    current_page = ""
                    current_length = 0
                
                current_page += para
                current_length += para_length
            
            # 最后一页
            if current_page.strip():
                pages.append({
                    "type": "content",
                    "content": current_page
                })
    
    # 后记页
    pages.append({
        "type": "epilogue",
        "content": """
            <h2>后 记</h2>
            <p>写到这里，这本回忆录就告一段落了。</p>
            <p>从1966年腊月的那个雪夜，到2024年的今天，整整五十八年。</p>
            <p>感谢这个时代，感谢我的家人，感谢所有帮助过我的人。</p>
            <p class="signature">于永乐<br>于家庄·全书终</p>
        """
    })
    
    # 生成HTML
    return generate_full_html(title, pages)


def process_markdown(content: str) -> str:
    """处理Markdown转HTML"""
    # 移除开头的标题（如果有）
    content = re.sub(r'^#\s+[^\n]+\n', '', content)
    
    # 场景分隔符
    content = re.sub(r'\*\s*\*\s*\*', '<div class="scene-break">✦ ✦ ✦</div>', content)
    
    # 对话（引号开头的段落）
    content = re.sub(r'^([""「].*?[""」])$', r'<p class="dialogue">\1</p>', content, flags=re.MULTILINE)
    
    # 普通段落
    lines = content.split('\n')
    processed = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith('<'):
            processed.append(line)
        elif line.startswith('"') or line.startswith('"') or line.startswith('「'):
            processed.append(f'<p class="dialogue">{line}</p>')
        else:
            processed.append(f'<p>{line}</p>')
    
    return '\n'.join(processed)


def generate_full_html(title: str, pages: List[Dict]) -> str:
    """生成完整HTML"""
    
    pages_html = ""
    for i, page in enumerate(pages):
        page_class = f"page page-{page['type']}"
        pages_html += f'''
        <div class="{page_class}" data-page="{i}">
            <div class="page-inner">
                {page['content']}
            </div>
            <div class="page-number">{i + 1}</div>
        </div>
        '''
    
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&family=ZCOOL+XiaoWei&display=swap" rel="stylesheet">
    <style>
        :root {{
            --page-width: 600px;
            --page-height: 800px;
            --page-bg: #fdf8f0;
            --text-color: #2c2c2c;
            --accent: #8b4513;
            --shadow: rgba(0,0,0,0.3);
        }}
        
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: 'Noto Serif SC', serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #1a1a2e 100%);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 40px 20px;
            color: var(--text-color);
        }}
        
        .book-container {{
            position: relative;
            width: var(--page-width);
            height: var(--page-height);
            perspective: 2000px;
        }}
        
        .page {{
            position: absolute;
            width: 100%;
            height: 100%;
            background: var(--page-bg);
            border-radius: 0 8px 8px 0;
            box-shadow: 
                0 0 20px var(--shadow),
                inset -2px 0 30px rgba(0,0,0,0.1);
            padding: 50px 40px;
            transform-origin: left center;
            transition: transform 0.8s cubic-bezier(0.645, 0.045, 0.355, 1);
            backface-visibility: hidden;
            display: none;
            overflow: hidden;
        }}
        
        .page.active {{
            display: block;
            transform: rotateY(0deg);
        }}
        
        .page.flipped {{
            display: block;
            transform: rotateY(-180deg);
        }}
        
        .page-inner {{
            height: calc(100% - 30px);
            overflow: hidden;
        }}
        
        .page-number {{
            position: absolute;
            bottom: 20px;
            width: 100%;
            left: 0;
            text-align: center;
            font-size: 12px;
            color: #999;
        }}
        
        /* 封面样式 */
        .page-cover {{
            background: linear-gradient(180deg, #2c1810 0%, #4a2c1a 100%);
            color: #d4af37;
            text-align: center;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
        }}
        
        .page-cover .page-number {{
            display: none;
        }}
        
        .cover-badge {{
            border: 1px solid currentColor;
            padding: 8px 20px;
            font-size: 14px;
            letter-spacing: 0.3em;
            margin-bottom: 40px;
        }}
        
        .cover-title {{
            font-family: 'ZCOOL XiaoWei', serif;
            font-size: 48px;
            letter-spacing: 0.2em;
            margin-bottom: 20px;
        }}
        
        .cover-subtitle {{
            font-size: 16px;
            color: #b8860b;
            margin-bottom: 60px;
        }}
        
        .cover-author {{
            display: flex;
            align-items: center;
            gap: 15px;
        }}
        
        .author-avatar {{
            width: 50px;
            height: 50px;
            border-radius: 50%;
            background: #d4af37;
            color: #2c1810;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 24px;
        }}
        
        /* 版权页 */
        .page-copyright {{
            font-size: 14px;
            line-height: 2;
        }}
        
        .page-copyright h2 {{
            font-size: 20px;
            margin-bottom: 30px;
            color: var(--accent);
        }}
        
        .copyright-info ul {{
            list-style: none;
            padding-left: 20px;
        }}
        
        .copyright-info li {{
            margin: 5px 0;
        }}
        
        /* 目录页 */
        .page-toc h2 {{
            font-size: 24px;
            text-align: center;
            margin-bottom: 30px;
            color: var(--accent);
        }}
        
        .toc-list {{
            font-size: 14px;
            line-height: 2;
        }}
        
        .toc-chapter {{
            display: flex;
            justify-content: space-between;
            font-weight: 600;
            margin-top: 15px;
            color: var(--accent);
        }}
        
        .toc-section {{
            display: flex;
            justify-content: space-between;
            padding-left: 20px;
            color: #666;
        }}
        
        .toc-page {{
            color: #999;
        }}
        
        /* 章节标题页 */
        .page-chapter-title {{
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
        }}
        
        .chapter-number {{
            font-size: 14px;
            color: var(--accent);
            letter-spacing: 0.3em;
            margin-bottom: 20px;
        }}
        
        .chapter-name {{
            font-family: 'ZCOOL XiaoWei', serif;
            font-size: 36px;
            color: var(--accent);
            margin-bottom: 15px;
        }}
        
        .chapter-period {{
            font-size: 14px;
            color: #999;
        }}
        
        /* 正文页 */
        .page-content {{
            font-size: 16px;
            line-height: 1.9;
            text-align: justify;
        }}
        
        .page-content p {{
            text-indent: 2em;
            margin-bottom: 1em;
        }}
        
        .section-title {{
            font-size: 18px;
            color: var(--accent);
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 1px solid #e0d5c5;
        }}
        
        .dialogue {{
            color: #555;
            font-style: italic;
            padding-left: 1em;
            border-left: 2px solid var(--accent);
            margin: 1em 0;
            text-indent: 0;
        }}
        
        .scene-break {{
            text-align: center;
            color: var(--accent);
            margin: 2em 0;
            letter-spacing: 1em;
        }}
        
        /* 后记页 */
        .page-epilogue h2 {{
            font-size: 24px;
            text-align: center;
            margin-bottom: 30px;
            color: var(--accent);
        }}
        
        .page-epilogue p {{
            text-indent: 2em;
            margin-bottom: 1em;
            line-height: 2;
        }}
        
        .signature {{
            text-align: right;
            margin-top: 40px;
            font-style: italic;
            color: var(--accent);
        }}
        
        /* 导航 */
        .nav {{
            display: flex;
            gap: 20px;
            margin-top: 30px;
        }}
        
        .nav button {{
            padding: 12px 30px;
            font-size: 16px;
            font-family: inherit;
            background: rgba(255,255,255,0.1);
            color: #d4af37;
            border: 1px solid #d4af37;
            border-radius: 25px;
            cursor: pointer;
            transition: all 0.3s;
        }}
        
        .nav button:hover {{
            background: #d4af37;
            color: #1a1a2e;
        }}
        
        .nav button:disabled {{
            opacity: 0.3;
            cursor: not-allowed;
        }}
        
        .page-info {{
            margin-top: 15px;
            color: #888;
            font-size: 14px;
        }}
        
        /* 书页边缘效果 */
        .page::before {{
            content: '';
            position: absolute;
            left: 0;
            top: 0;
            bottom: 0;
            width: 30px;
            background: linear-gradient(to right, 
                rgba(0,0,0,0.15) 0%,
                rgba(0,0,0,0.05) 50%,
                transparent 100%);
        }}
        
        .page::after {{
            content: '';
            position: absolute;
            right: 0;
            top: 10px;
            bottom: 10px;
            width: 3px;
            background: linear-gradient(to right,
                transparent 0%,
                rgba(0,0,0,0.1) 100%);
        }}
    </style>
</head>
<body>
    <div class="book-container">
        {pages_html}
    </div>
    
    <div class="nav">
        <button id="prevBtn" onclick="prevPage()">◀ 上一页</button>
        <button id="nextBtn" onclick="nextPage()">下一页 ▶</button>
    </div>
    
    <div class="page-info">
        <span id="currentPage">1</span> / <span id="totalPages">{len(pages)}</span>
    </div>
    
    <script>
        const pages = document.querySelectorAll('.page');
        const totalPages = pages.length;
        let currentPage = 0;
        
        // 初始化
        function init() {{
            pages.forEach((page, i) => {{
                page.style.zIndex = totalPages - i;
                if (i === 0) {{
                    page.classList.add('active');
                }}
            }});
            updateNav();
        }}
        
        function nextPage() {{
            if (currentPage >= totalPages - 1) return;
            
            pages[currentPage].classList.remove('active');
            pages[currentPage].classList.add('flipped');
            
            currentPage++;
            
            pages[currentPage].classList.add('active');
            
            updateNav();
        }}
        
        function prevPage() {{
            if (currentPage <= 0) return;
            
            pages[currentPage].classList.remove('active');
            
            currentPage--;
            
            pages[currentPage].classList.remove('flipped');
            pages[currentPage].classList.add('active');
            
            updateNav();
        }}
        
        function updateNav() {{
            document.getElementById('prevBtn').disabled = currentPage <= 0;
            document.getElementById('nextBtn').disabled = currentPage >= totalPages - 1;
            document.getElementById('currentPage').textContent = currentPage + 1;
        }}
        
        // 键盘控制
        document.addEventListener('keydown', (e) => {{
            if (e.key === 'ArrowRight' || e.key === ' ') {{
                nextPage();
            }} else if (e.key === 'ArrowLeft') {{
                prevPage();
            }}
        }});
        
        init();
    </script>
</body>
</html>
'''


# 测试
if __name__ == "__main__":
    # 测试数据
    test_data = {
        "title": "爸爸的山河岁月",
        "generated_at": "2024-12-26",
        "cost": {
            "total_requests": 10,
            "total_input_tokens": 20000,
            "total_output_tokens": 38000,
            "total_time_seconds": 120,
            "estimated_cost_cny": 0.45
        },
        "chapters": [
            {
                "chapter_num": 1,
                "title": "雪夜出生的鹤炜",
                "time_period": "1966-1973年",
                "sections": [
                    {
                        "section_num": 1,
                        "title": "雪夜降生",
                        "content": "那是1966年腊月二十三的夜晚，农历小年夜。\n\n大雪漫天飞舞，把整个于家庄都盖成了白茫茫一片。\n\n* * *\n\n\"德山，别走了！\"张婶子喊道。\n\n我爹停下脚步，看着里屋。",
                        "word_count": 5000
                    }
                ]
            }
        ]
    }
    
    html = generate_book_html(test_data)
    
    with open("output/test_book.html", "w", encoding="utf-8") as f:
        f.write(html)
    
    print("✅ 测试书本HTML已生成: output/test_book.html")

