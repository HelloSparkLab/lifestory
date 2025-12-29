# 节点01b：视频章节提取
# 将Markdown格式的视频大纲提取为JSON数组，供批处理节点使用
# 输入：video_outline (Markdown)
# 输出：chapters (JSON数组)

import re

async def main(args: Args) -> Output:
    params = args.params
    outline_text = params.get('video_outline', '')
    
    chapters = []
    
    # 匹配：## 第X章 标题
    chapter_pattern = r'## 第(\w+)章\s+(.+?)(?=\n)'
    chapter_matches = list(re.finditer(chapter_pattern, outline_text))
    
    # 中文数字转换
    cn_nums = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8}
    
    for i, match in enumerate(chapter_matches):
        chapter_cn = match.group(1)
        chapter_id = cn_nums.get(chapter_cn, int(chapter_cn) if chapter_cn.isdigit() else i + 1)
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
        duration = extract(r'\*\*时长\*\*[：:]\s*(\d+秒|\d+s)')
        shot_count = extract(r'\*\*镜头数\*\*[：:]\s*(\d+个|\d+)')
        core_images = extract(r'\*\*核心画面\*\*[：:]\s*(.+)')
        emotion = extract(r'\*\*情绪\*\*[：:]\s*(.+)')
        narration_direction = extract(r'\*\*旁白方向\*\*[：:]\s*(.+)')
        
        # 提取访谈素材
        interview_match = re.search(r'### 访谈素材\n(.+?)(?=\n---|\n##|\Z)', chapter_content, re.DOTALL)
        interview_excerpts = interview_match.group(1).strip() if interview_match else ""
        
        chapters.append({
            "chapter_id": chapter_id,
            "title": title,
            "duration": duration,
            "shot_count": shot_count,
            "core_images": core_images,
            "emotion": emotion,
            "narration_direction": narration_direction,
            "interview_excerpts": interview_excerpts
        })
    
    ret: Output = {
        "chapters": chapters,
        "total_chapters": len(chapters)
    }
    return ret

