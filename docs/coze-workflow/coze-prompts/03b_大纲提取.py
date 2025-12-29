# 节点03b：大纲提取
# 从Markdown格式的complete_outline中提取书籍信息和章节内容
# 输入：complete_outline (Markdown字符串)
# 输出：book_info + chapters

import re

async def main(args: Args) -> Output:
    params = args.params
    outline_text = params.get('complete_outline', '')
    
    # ========== 提取 book_info ==========
    
    def extract_field(pattern, text, default=""):
        """通用字段提取函数"""
        match = re.search(pattern, text, re.MULTILINE)
        return match.group(1).strip() if match else default
    
    # 提取书籍标题：# 《书名》 或 # 书名（排除章节标题）
    title_match = re.search(r'^#\s+(?!第[一二三四五六七八九十\d]+章)(.+?)(?:\n|$)', outline_text, re.MULTILINE)
    book_title = title_match.group(1).strip() if title_match else ""
    book_title = re.sub(r'^《|》$', '', book_title)  # 清理书名号
    
    # 提取其他字段
    book_subtitle = extract_field(r'^>\s*(.+?)$', outline_text)
    protagonist = extract_field(r'\*\*主人公\*\*[：:]\s*(.+?)(?=\n|$)', outline_text)
    timespan = extract_field(r'\*\*时间跨度\*\*[：:]\s*(.+?)(?=\n|$)', outline_text)
    
    # ========== 提取 chapters ==========
    
    chapters = []
    
    # 中文数字转换表
    CN_NUMS = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
               '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
    
    def cn_to_num(cn):
        """中文数字转阿拉伯数字"""
        if cn in CN_NUMS:
            return CN_NUMS[cn]
        if cn.isdigit():
            return int(cn)
        return None
    
    # 匹配章节：# 第X章 标题 或 ## 第X章：标题
    chapter_pattern = r'^#{1,2}\s*第([一二三四五六七八九十\d]+)章[：:\s]+(.+?)(?=\n|$)'
    chapter_matches = list(re.finditer(chapter_pattern, outline_text, re.MULTILINE))
    
    for i, match in enumerate(chapter_matches):
        chapter_cn = match.group(1)
        chapter_id = cn_to_num(chapter_cn) or (i + 1)
        
        # 获取本章完整内容
        start = match.start()
        end = chapter_matches[i + 1].start() if i + 1 < len(chapter_matches) else len(outline_text)
        chapter_content = outline_text[start:end].strip()
        
        chapters.append({
            "chapter_id": chapter_id,
            "content": chapter_content
        })
    
    # 按章节号排序
    chapters.sort(key=lambda x: x['chapter_id'])
    
    return {
        "book_info": {
            "title": book_title,
            "subtitle": book_subtitle,
            "protagonist": protagonist,
            "timespan": timespan,
            "total_chapters": len(chapters)
        },
        "chapters": chapters
    }
