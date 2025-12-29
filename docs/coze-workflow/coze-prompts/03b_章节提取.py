# 节点03b：章节提取
# 将Markdown格式的章节大纲提取为JSON数组，供批处理节点使用
# 输入：chapter_outline (Markdown)
# 输出：chapters (JSON数组)

import re

async def main(args: Args) -> Output:
    params = args.params
    outline_text = params.get('chapter_outline', '')
    
    chapters = []
    
    # 匹配：## 第X章 标题
    chapter_pattern = r'## 第(\d+)章\s+(.+?)(?=\n)'
    chapter_matches = list(re.finditer(chapter_pattern, outline_text))
    
    for i, match in enumerate(chapter_matches):
        chapter_id = int(match.group(1))
        title = match.group(2).strip()
        
        # 获取本章内容范围
        start = match.start()
        end = chapter_matches[i + 1].start() if i + 1 < len(chapter_matches) else len(outline_text)
        chapter_content = outline_text[start:end].strip()
        
        # 提取字段的辅助函数
        def extract(pattern, default=""):
            m = re.search(pattern, chapter_content)
            return m.group(1).strip() if m else default
        
        # 提取各字段
        subtitle = extract(r'\*\*副标题\*\*[：:]\s*(.+)')
        time_period = extract(r'\*\*时间\*\*[：:]\s*(.+)')
        keywords = extract(r'\*\*关键词\*\*[：:]\s*(.+)')
        
        # 提取章节摘要
        summary_match = re.search(r'### 章节摘要\n(.+?)(?=\n###|\n---|\Z)', chapter_content, re.DOTALL)
        summary = summary_match.group(1).strip() if summary_match else ""
        
        # 提取访谈素材
        interview_match = re.search(r'### 访谈素材摘录\n(.+?)(?=\n---|\Z)', chapter_content, re.DOTALL)
        interview_excerpts = interview_match.group(1).strip() if interview_match else ""
        
        chapters.append({
            "chapter_id": chapter_id,
            "title": title,
            "subtitle": subtitle,
            "time_period": time_period,
            "keywords": keywords,
            "summary": summary,
            "interview_excerpts": interview_excerpts
        })
    
    ret: Output = {
        "chapters": chapters,
        "total_chapters": len(chapters)
    }
    return ret
