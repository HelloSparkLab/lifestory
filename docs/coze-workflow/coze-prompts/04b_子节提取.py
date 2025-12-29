# 节点04b：子节提取（简化版）
# 从LLM生成的子节内容中提取标题和摘要
# 输入：chapters, output_list (每章的子节Markdown)
# 输出：sections (扁平数组)
#
# 期望输入格式（output_list中每个元素）：
# ```
# ## 子节1：1968年腊月的雪与猴娃出生
# ### 摘要：
# 1968年12月23日，山东章丘于家庄的雪下得正紧...
#
# ## 子节2：补丁摞补丁的家
# ### 摘要：
# 1969-1970年，家里五个孩子挤在西厢房土炕上...
# ```

import re

async def main(args: Args) -> Output:
    params = args.params
    output_list = params.get('output_list', [])
    chapters = params.get('chapters', [])
    
    sections = []
    global_section_id = 0
    
    def clean_text(text):
        """清理代码块包裹和多余空白"""
        text = text.strip()
        # 移除 ```md 或 ``` 包裹
        text = re.sub(r'^[`\s]*```\w*\s*\n?', '', text)
        text = re.sub(r'\n?\s*```[`\s]*$', '', text)
        return text.strip()
    
    def extract_title(block):
        """从块中提取标题"""
        patterns = [
            r'^##\s*子节\d*[：:]\s*(.+?)(?:\n|$)',      # ## 子节1：标题
            r'^###\s*子节\d*[：:]\s*(.+?)(?:\n|$)',     # ### 子节1：标题
            r'^##\s*子节名称[：:]\s*(.+?)(?:\n|$)',     # ## 子节名称：标题
            r'^###\s*子节名称[：:]\s*(.+?)(?:\n|$)',    # ### 子节名称：标题
            r'^##\s+([^\n]+?)(?:\n|$)',                  # ## 标题（后跟摘要）
        ]
        for pattern in patterns:
            match = re.match(pattern, block, re.MULTILINE)
            if match:
                title = match.group(1).strip()
                title = re.sub(r'\*\*', '', title)  # 清理 **
                if title and '摘要' not in title:
                    return title
        return None
    
    def extract_summary(block):
        """从块中提取摘要"""
        patterns = [
            r'###?\s*(?:子节)?摘要[：:]\s*\n?([\s\S]+?)(?=\n##|\Z)',  # ### 摘要：内容
            r'\*\*(?:子节)?摘要\*\*[：:]\s*([\s\S]+?)(?=\n##|\n\*\*|\Z)',  # **摘要**：内容
        ]
        for pattern in patterns:
            match = re.search(pattern, block)
            if match:
                summary = match.group(1).strip()
                # 清理多余换行
                summary = re.sub(r'\n{3,}', '\n\n', summary)
                return summary
        return ""
    
    for chapter_idx, chapter_content in enumerate(output_list):
        if not chapter_content:
            continue
        
        # 获取章节信息
        chapter_info = chapters[chapter_idx] if chapter_idx < len(chapters) else {}
        chapter_id = chapter_info.get('chapter_id', chapter_idx + 1)
        
        # 清理内容
        content = clean_text(chapter_content)
        
        # 移除章节标题行（如 ## 第四章 爱情婚姻）
        content = re.sub(r'^##?\s*第[一二三四五六七八九十\d]+章[^\n]*\n', '', content)
        
        # 按 ## 子节 或 ### 子节 分割
        split_pattern = r'\n(?=##\s*子节|###\s*子节)'
        raw_sections = re.split(split_pattern, content)
        
        for raw in raw_sections:
            raw = raw.strip()
            if not raw:
                continue
            
            # 提取标题
            title = extract_title(raw)
            if not title:
                continue
            
            # 提取摘要
            summary = extract_summary(raw)
            
            global_section_id += 1
            sections.append({
                "chapter_id": chapter_id,
                "section_id": global_section_id,
                "title": title,
                "summary": summary,
                "full_content": raw
            })
    
    return {
        "sections": sections,
        "total_sections": len(sections)
    }
