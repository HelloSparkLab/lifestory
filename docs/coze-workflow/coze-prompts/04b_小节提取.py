# 节点04b：小节提取（统一版）
# 支持两种输入格式：
#   格式A: ### 1-01 标题 + - **字段**：值
#   格式B: ## 子节N：标题 + ### 摘要：内容
#
# 输入：section_outlines 或 output_list (Markdown数组)
#       chapters (可选，用于格式B)
#       book_info (可选，书籍信息)
# 输出：
#   book_info: 书籍信息
#   chapters: 对象结构 { "ch_1": { sections: [...] }, "ch_2": {...} }
#   sections 是数组格式

import re

async def main(args: Args) -> Output:
    params = args.params
    
    # 获取输入
    section_outlines = params.get('section_outlines') or params.get('output_list', [])
    input_chapters = params.get('chapters', [])
    book_info = params.get('book_info', {})
    
    # 格式A的字段提取模式
    FIELD_PATTERNS = {
        'type': r'\*\*类型\*\*[：:]\s*(.+)',
        'time_period': r'\*\*时间\*\*[：:]\s*(.+)',
        'word_count': r'\*\*字数\*\*[：:]\s*(.+)',
        'outline': r'\*\*大纲\*\*[：:]\s*(.+?)(?=\n-\s*\*\*|\Z)',
        'key_characters': r'\*\*关键人物\*\*[：:]\s*(.+)',
        'key_events': r'\*\*关键事件\*\*[：:]\s*(.+)',
        'emotional_tone': r'\*\*情感基调\*\*[：:]\s*(.+)',
        'interview_excerpt': r'\*\*访谈原文\*\*[：:]\s*["\"]?(.+?)["\"]?\s*$',
        'writing_focus': r'\*\*写作重点\*\*[：:]\s*(.+)',
        'transition_hint': r'\*\*过渡提示\*\*[：:]\s*(.+)'
    }
    
    def extract_field(pattern, text, flags=0):
        """从文本中提取字段"""
        match = re.search(pattern, text, flags)
        return match.group(1).strip() if match else ""
    
    def clean_text(text):
        """清理代码块包裹"""
        text = text.strip()
        text = re.sub(r'^[`\s]*```\w*\s*\n?', '', text)
        text = re.sub(r'\n?\s*```[`\s]*$', '', text)
        return text.strip()
    
    def detect_format(text):
        """检测输入格式: A=详细格式, B=简化格式"""
        if re.search(r'###\s*\d+-\d+\s+', text):
            return 'A'
        elif re.search(r'##\s*子节\d*[：:]', text):
            return 'B'
        return 'B'
    
    # 按章节分组的结果（对象结构）
    chapters_result = {}
    total_sections = 0
    
    for chapter_idx, outline_text in enumerate(section_outlines):
        if not outline_text:
            continue
        
        text = clean_text(outline_text)
        fmt = detect_format(text)
        
        # 获取章节信息
        chapter_info = input_chapters[chapter_idx] if chapter_idx < len(input_chapters) else {}
        chapter_id = chapter_info.get('chapter_id', chapter_idx + 1)
        chapter_key = f"ch_{chapter_id}"  # 章节key: ch_1, ch_2, ...
        
        # 当前章节的子节（数组格式）
        sections_list = []
        
        if fmt == 'A':
            # ========== 格式A: ### 1-01 标题 ==========
            section_pattern = r'###\s*(\d+)-(\d+)\s+(.+?)(?=\n)'
            section_matches = list(re.finditer(section_pattern, text))
            
            for i, match in enumerate(section_matches):
                ch_id = int(match.group(1))
                section_num = int(match.group(2))
                section_key = f"s_{ch_id}_{section_num:02d}"
                title = match.group(3).strip()
                
                start = match.start()
                end = section_matches[i + 1].start() if i + 1 < len(section_matches) else len(text)
                section_content = text[start:end].strip()
                
                section = {
                    "section_key": section_key,
                    "section_id": f"{ch_id}-{section_num:02d}",
                    "section_num": section_num,
                    "title": title
                }
                
                for field_name, pattern in FIELD_PATTERNS.items():
                    section[field_name] = extract_field(pattern, section_content, re.MULTILINE)
                
                sections_list.append(section)
        
        else:
            # ========== 格式B: ## 子节N：标题 ==========
            # 移除章节标题行
            text = re.sub(r'^#\s*第[一二三四五六七八九十\d]+章[^\n]*\n', '', text)
            
            # 按 ## 子节 分割
            split_pattern = r'\n(?=##\s*子节)'
            raw_sections = re.split(split_pattern, text)
            
            section_num = 0
            for raw in raw_sections:
                raw = raw.strip()
                if not raw:
                    continue
                
                # 提取标题
                title_match = re.match(r'^##\s*子节\d*[：:]\s*(.+?)(?:\n|$)', raw)
                if not title_match:
                    continue
                
                title = title_match.group(1).strip()
                title = re.sub(r'\*\*', '', title)
                
                if not title or '摘要' in title:
                    continue
                
                # 提取摘要
                summary = ""
                summary_match = re.search(r'###?\s*(?:子节)?摘要[：:]\s*\n?([\s\S]+?)(?=\n##|\Z)', raw)
                if summary_match:
                    summary = summary_match.group(1).strip()
                    summary = re.sub(r'\n{3,}', '\n\n', summary)
                
                section_num += 1
                section_key = f"s_{chapter_id}_{section_num:02d}"
                
                sections_list.append({
                    "section_key": section_key,
                    "section_id": f"{chapter_id}-{section_num:02d}",
                    "section_num": section_num,
                    "title": title,
                    "summary": summary,
                    "full_content": raw
                })
        
        # 添加当前章节到结果
        if sections_list:
            # 提取章节标题
            chapter_title = ""
            if chapter_info.get('content'):
                first_line = chapter_info['content'].split('\n')[0]
                chapter_title = re.sub(r'^#+\s*', '', first_line).strip()
            else:
                chapter_title = f"第{chapter_id}章"
            
            chapters_result[chapter_key] = {
                "chapter_id": chapter_id,
                "chapter_title": chapter_title,
                "section_count": len(sections_list),
                "sections": sections_list  # 数组格式
            }
            total_sections += len(sections_list)
    
    return {
        "book_info": book_info,
        "chapters": chapters_result,
        "total_chapters": len(chapters_result),
        "total_sections": total_sections
    }
