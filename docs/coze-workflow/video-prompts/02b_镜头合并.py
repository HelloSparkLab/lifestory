# 节点02b：镜头合并
# 将批处理输出的多个章节分镜头合并为一个扁平的JSON数组
# 输入：shot_scripts (Markdown数组，批处理输出)
# 输出：all_shots (JSON数组)

import re

async def main(args: Args) -> Output:
    params = args.params
    shot_scripts = params.get('shot_scripts', [])
    
    all_shots = []
    total_duration = 0
    
    for script_text in shot_scripts:
        if not script_text:
            continue
        
        # 匹配：### 镜头 X-XX
        shot_pattern = r'### 镜头\s+(\d+-\d+)'
        shot_matches = list(re.finditer(shot_pattern, script_text))
        
        for i, match in enumerate(shot_matches):
            shot_id = match.group(1)
            chapter_id = int(shot_id.split('-')[0])
            
            # 获取本镜头内容范围
            start = match.start()
            end = shot_matches[i + 1].start() if i + 1 < len(shot_matches) else len(script_text)
            shot_content = script_text[start:end].strip()
            
            # 提取字段的辅助函数
            def extract(pattern, default=""):
                m = re.search(pattern, shot_content, re.DOTALL)
                return m.group(1).strip() if m else default
            
            def extract_simple(pattern, default=""):
                m = re.search(pattern, shot_content)
                return m.group(1).strip() if m else default
            
            # 提取时长
            duration_str = extract_simple(r'\*\*时长\*\*[：:]\s*(\d+)[秒s]')
            duration = int(duration_str) if duration_str else 5
            total_duration += duration
            
            # 提取镜头类型
            shot_type = extract_simple(r'\*\*镜头类型\*\*[：:]\s*(.+)')
            
            # 提取各描述块
            image_prompt = extract(r'#### 图像描述[^#]*\n(.+?)(?=\n####|\n---|\n###|\Z)')
            video_prompt = extract(r'#### 视频描述[^#]*\n(.+?)(?=\n####|\n---|\n###|\Z)')
            narration = extract(r'#### 旁白文本\n(.+?)(?=\n####|\n---|\n###|\Z)')
            subtitle = extract(r'#### 字幕文本\n(.+?)(?=\n####|\n---|\n###|\Z)')
            
            shot = {
                "shot_id": shot_id,
                "chapter_id": chapter_id,
                "duration": duration,
                "shot_type": shot_type,
                "image_prompt": image_prompt,
                "video_prompt": video_prompt,
                "narration": narration,
                "subtitle": subtitle
            }
            
            all_shots.append(shot)
    
    # 按shot_id排序
    all_shots.sort(key=lambda x: (x['chapter_id'], int(x['shot_id'].split('-')[1])))
    
    ret: Output = {
        "all_shots": all_shots,
        "total_shots": len(all_shots),
        "total_duration": total_duration
    }
    return ret

