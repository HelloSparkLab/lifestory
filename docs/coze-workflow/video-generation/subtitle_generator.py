"""
字幕生成服务
支持SRT/ASS格式字幕生成、时间轴同步
"""

import json
import logging
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from models import Shot, Storyboard

logger = logging.getLogger(__name__)


# ============ 字幕格式 ============

class SubtitleFormat:
    SRT = "srt"
    ASS = "ass"
    VTT = "vtt"
    JSON = "json"


@dataclass
class SubtitleCue:
    """单条字幕"""
    index: int
    start_time: float  # 秒
    end_time: float    # 秒
    text: str
    shot_id: str = ""
    
    # 样式（ASS格式使用）
    style: str = "Default"
    position: str = "bottom"  # bottom / top / center
    
    def to_srt(self) -> str:
        """转换为SRT格式"""
        start = self._format_time_srt(self.start_time)
        end = self._format_time_srt(self.end_time)
        return f"{self.index}\n{start} --> {end}\n{self.text}\n"
    
    def to_vtt(self) -> str:
        """转换为VTT格式"""
        start = self._format_time_vtt(self.start_time)
        end = self._format_time_vtt(self.end_time)
        return f"{start} --> {end}\n{self.text}\n"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "index": self.index,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "text": self.text,
            "shot_id": self.shot_id,
            "style": self.style,
            "position": self.position,
        }
    
    def _format_time_srt(self, seconds: float) -> str:
        """格式化为SRT时间格式 00:00:00,000"""
        td = timedelta(seconds=seconds)
        hours, remainder = divmod(td.seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        millis = int(td.microseconds / 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
    
    def _format_time_vtt(self, seconds: float) -> str:
        """格式化为VTT时间格式 00:00:00.000"""
        td = timedelta(seconds=seconds)
        hours, remainder = divmod(td.seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        millis = int(td.microseconds / 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


@dataclass
class SubtitleStyle:
    """ASS字幕样式"""
    name: str = "Default"
    font_name: str = "Microsoft YaHei"
    font_size: int = 48
    primary_color: str = "&H00FFFFFF"  # 白色
    outline_color: str = "&H00000000"  # 黑色描边
    back_color: str = "&H80000000"     # 半透明黑色背景
    bold: bool = False
    italic: bool = False
    outline: int = 2
    shadow: int = 1
    alignment: int = 2  # 底部居中
    margin_l: int = 20
    margin_r: int = 20
    margin_v: int = 30
    
    def to_ass_style(self) -> str:
        """转换为ASS样式行"""
        return (
            f"Style: {self.name},{self.font_name},{self.font_size},"
            f"{self.primary_color},{self.primary_color},{self.outline_color},{self.back_color},"
            f"{int(self.bold)},{int(self.italic)},0,0,100,100,0,0,1,"
            f"{self.outline},{self.shadow},{self.alignment},"
            f"{self.margin_l},{self.margin_r},{self.margin_v},1"
        )


@dataclass
class Subtitle:
    """完整字幕文件"""
    title: str
    cues: List[SubtitleCue] = field(default_factory=list)
    styles: List[SubtitleStyle] = field(default_factory=list)
    
    # 视频信息
    video_width: int = 1920
    video_height: int = 1080
    
    def __post_init__(self):
        if not self.styles:
            self.styles = [SubtitleStyle()]
    
    @property
    def duration(self) -> float:
        """总时长"""
        if not self.cues:
            return 0.0
        return max(cue.end_time for cue in self.cues)
    
    def to_srt(self) -> str:
        """导出为SRT格式"""
        lines = []
        for cue in self.cues:
            lines.append(cue.to_srt())
        return "\n".join(lines)
    
    def to_vtt(self) -> str:
        """导出为VTT格式"""
        lines = ["WEBVTT", "", f"NOTE {self.title}", ""]
        for cue in self.cues:
            lines.append(cue.to_vtt())
        return "\n".join(lines)
    
    def to_ass(self) -> str:
        """导出为ASS格式"""
        # 文件头
        header = f"""[Script Info]
Title: {self.title}
ScriptType: v4.00+
PlayResX: {self.video_width}
PlayResY: {self.video_height}
Timer: 100.0000

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
"""
        # 样式
        for style in self.styles:
            header += style.to_ass_style() + "\n"
        
        # 事件
        header += """
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        # 字幕行
        for cue in self.cues:
            start = self._format_time_ass(cue.start_time)
            end = self._format_time_ass(cue.end_time)
            header += f"Dialogue: 0,{start},{end},{cue.style},,0,0,0,,{cue.text}\n"
        
        return header
    
    def to_json(self) -> str:
        """导出为JSON格式"""
        return json.dumps({
            "title": self.title,
            "duration": self.duration,
            "video_width": self.video_width,
            "video_height": self.video_height,
            "cues": [cue.to_dict() for cue in self.cues],
        }, ensure_ascii=False, indent=2)
    
    def _format_time_ass(self, seconds: float) -> str:
        """格式化为ASS时间格式 0:00:00.00"""
        td = timedelta(seconds=seconds)
        hours, remainder = divmod(td.seconds, 3600)
        minutes, secs = divmod(remainder, 60)
        centis = int(td.microseconds / 10000)
        return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"
    
    def save(self, path: str, format: str = SubtitleFormat.SRT):
        """保存字幕文件"""
        content = ""
        if format == SubtitleFormat.SRT:
            content = self.to_srt()
        elif format == SubtitleFormat.VTT:
            content = self.to_vtt()
        elif format == SubtitleFormat.ASS:
            content = self.to_ass()
        elif format == SubtitleFormat.JSON:
            content = self.to_json()
        
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        logger.info(f"Subtitle saved to {path}")


class SubtitleGenerator:
    """
    字幕生成器
    
    功能：
    - 从分镜脚本生成字幕
    - 支持多种字幕格式（SRT/ASS/VTT）
    - 自动计算时间轴
    - 字幕样式定制
    
    使用示例:
        generator = SubtitleGenerator()
        
        subtitle = generator.generate_from_storyboard(storyboard)
        subtitle.save("output.srt", format="srt")
    """
    
    def __init__(
        self,
        output_dir: str = "./output/subtitles",
        default_style: SubtitleStyle = None
    ):
        """
        初始化字幕生成器
        
        Args:
            output_dir: 输出目录
            default_style: 默认字幕样式
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.default_style = default_style or SubtitleStyle()
        
        logger.info("SubtitleGenerator initialized")
    
    def generate_from_storyboard(
        self,
        storyboard: Storyboard,
        include_chapter_titles: bool = True,
        split_long_narrations: bool = True,
        max_chars_per_line: int = 20
    ) -> Subtitle:
        """
        从分镜脚本生成字幕
        
        Args:
            storyboard: 分镜脚本
            include_chapter_titles: 是否包含章节标题
            split_long_narrations: 是否拆分长旁白
            max_chars_per_line: 每行最大字符数
            
        Returns:
            Subtitle对象
        """
        subtitle = Subtitle(
            title=storyboard.title,
            styles=[self.default_style]
        )
        
        current_time = 0.0
        cue_index = 1
        current_chapter = 0
        
        for shot in storyboard.shots:
            # 章节标题
            if include_chapter_titles and shot.chapter_id != current_chapter:
                current_chapter = shot.chapter_id
                # 章节标题显示2秒
                title_cue = SubtitleCue(
                    index=cue_index,
                    start_time=current_time,
                    end_time=current_time + 2.0,
                    text=f"【{shot.chapter_name}】",
                    shot_id=shot.shot_id,
                    style="Title" if len(subtitle.styles) > 1 else "Default",
                    position="center"
                )
                subtitle.cues.append(title_cue)
                cue_index += 1
            
            # 旁白字幕
            if shot.narration:
                narration = shot.narration.strip()
                
                if split_long_narrations and len(narration) > max_chars_per_line * 2:
                    # 拆分长旁白
                    segments = self._split_narration(narration, max_chars_per_line)
                    segment_duration = shot.duration / len(segments)
                    
                    for i, segment in enumerate(segments):
                        cue = SubtitleCue(
                            index=cue_index,
                            start_time=current_time + i * segment_duration,
                            end_time=current_time + (i + 1) * segment_duration,
                            text=segment,
                            shot_id=shot.shot_id,
                        )
                        subtitle.cues.append(cue)
                        cue_index += 1
                else:
                    # 整段显示
                    # 字幕延迟0.3秒开始，提前0.2秒结束
                    cue = SubtitleCue(
                        index=cue_index,
                        start_time=current_time + 0.3,
                        end_time=current_time + shot.duration - 0.2,
                        text=self._format_subtitle_text(narration, max_chars_per_line),
                        shot_id=shot.shot_id,
                    )
                    subtitle.cues.append(cue)
                    cue_index += 1
            
            current_time += shot.duration
        
        return subtitle
    
    def generate_from_shots(
        self,
        shots: List[Shot],
        title: str = "Subtitle"
    ) -> Subtitle:
        """
        从镜头列表生成字幕
        
        Args:
            shots: 镜头列表
            title: 字幕标题
            
        Returns:
            Subtitle对象
        """
        subtitle = Subtitle(title=title, styles=[self.default_style])
        
        current_time = 0.0
        cue_index = 1
        
        for shot in shots:
            if shot.narration:
                cue = SubtitleCue(
                    index=cue_index,
                    start_time=current_time + 0.3,
                    end_time=current_time + shot.duration - 0.2,
                    text=shot.narration,
                    shot_id=shot.shot_id,
                )
                subtitle.cues.append(cue)
                cue_index += 1
            
            current_time += shot.duration
        
        return subtitle
    
    def generate_with_audio_sync(
        self,
        shots: List[Shot],
        title: str = "Subtitle"
    ) -> Subtitle:
        """
        根据音频时长生成同步字幕
        
        需要镜头已有 audio_duration 属性
        
        Args:
            shots: 镜头列表（包含音频时长）
            title: 字幕标题
            
        Returns:
            Subtitle对象
        """
        subtitle = Subtitle(title=title, styles=[self.default_style])
        
        current_time = 0.0
        cue_index = 1
        
        for shot in shots:
            if shot.narration:
                # 使用音频时长（如果有）
                audio_duration = getattr(shot, 'audio_duration', None)
                if audio_duration and audio_duration > 0:
                    duration = audio_duration
                else:
                    duration = shot.duration - 0.5
                
                cue = SubtitleCue(
                    index=cue_index,
                    start_time=current_time + 0.2,
                    end_time=current_time + 0.2 + duration,
                    text=shot.narration,
                    shot_id=shot.shot_id,
                )
                subtitle.cues.append(cue)
                cue_index += 1
            
            current_time += shot.duration
        
        return subtitle
    
    def _split_narration(self, text: str, max_chars: int) -> List[str]:
        """
        拆分长旁白
        
        按标点符号和最大字符数拆分
        """
        # 按标点拆分
        import re
        segments = re.split(r'([，。！？；：、])', text)
        
        result = []
        current = ""
        
        for i, seg in enumerate(segments):
            if i % 2 == 1:  # 标点符号
                current += seg
            else:
                if len(current) + len(seg) > max_chars * 2:
                    if current:
                        result.append(current.strip())
                    current = seg
                else:
                    current += seg
        
        if current:
            result.append(current.strip())
        
        # 如果还是太长，强制拆分
        final_result = []
        for seg in result:
            if len(seg) > max_chars * 2:
                # 按字符数拆分
                for i in range(0, len(seg), max_chars * 2):
                    final_result.append(seg[i:i + max_chars * 2])
            else:
                final_result.append(seg)
        
        return final_result
    
    def _format_subtitle_text(self, text: str, max_chars: int) -> str:
        """
        格式化字幕文本（添加换行）
        """
        if len(text) <= max_chars:
            return text
        
        # 在中间位置换行
        mid = len(text) // 2
        # 找最近的标点或空格
        best_break = mid
        for i in range(mid - 5, mid + 5):
            if i < len(text) and text[i] in "，。、！？；：":
                best_break = i + 1
                break
        
        if best_break < len(text):
            return text[:best_break] + "\n" + text[best_break:]
        return text
    
    def save_subtitle(
        self,
        subtitle: Subtitle,
        filename: str,
        formats: List[str] = None
    ) -> Dict[str, str]:
        """
        保存字幕到多种格式
        
        Args:
            subtitle: 字幕对象
            filename: 文件名（不含扩展名）
            formats: 格式列表
            
        Returns:
            保存的文件路径字典
        """
        if formats is None:
            formats = [SubtitleFormat.SRT]
        
        saved_files = {}
        
        for fmt in formats:
            ext = fmt
            path = self.output_dir / f"{filename}.{ext}"
            subtitle.save(str(path), fmt)
            saved_files[fmt] = str(path)
        
        return saved_files


# ============ 剪映字幕格式 ============

class JianyingSubtitleExporter:
    """
    剪映字幕导出器
    
    生成可导入剪映的字幕JSON格式
    """
    
    def __init__(self):
        pass
    
    def export(self, subtitle: Subtitle) -> Dict[str, Any]:
        """
        导出为剪映可用的格式
        
        Args:
            subtitle: 字幕对象
            
        Returns:
            剪映字幕配置
        """
        # 剪映使用微秒作为时间单位
        texts = []
        
        for cue in subtitle.cues:
            text_item = {
                "id": f"text_{cue.index}",
                "content": cue.text,
                "start": int(cue.start_time * 1000000),  # 微秒
                "duration": int((cue.end_time - cue.start_time) * 1000000),
                "type": "subtitle",
                "font": {
                    "name": "Microsoft YaHei",
                    "size": 8.0,
                    "bold": False,
                    "italic": False,
                },
                "style": {
                    "color": [1.0, 1.0, 1.0],  # 白色
                    "stroke_color": [0.0, 0.0, 0.0],  # 黑色描边
                    "stroke_width": 0.1,
                },
                "position": {
                    "x": 0.5,  # 居中
                    "y": 0.9,  # 底部
                }
            }
            texts.append(text_item)
        
        return {
            "version": "1.0",
            "title": subtitle.title,
            "texts": texts,
            "duration": int(subtitle.duration * 1000000),
        }
    
    def save(self, subtitle: Subtitle, path: str):
        """保存为剪映格式"""
        data = self.export(subtitle)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Jianying subtitle saved to {path}")


if __name__ == "__main__":
    # 测试代码
    from models import Shot, Storyboard
    
    print("=" * 50)
    print("测试字幕生成器")
    print("=" * 50)
    
    # 创建测试分镜
    test_shots = [
        Shot(
            shot_id="1-01",
            chapter_id=1,
            chapter_name="童年时光",
            duration=5,
            image_prompt="test",
            video_prompt="test",
            narration="一九六六年的冬天，山东大地下了一场大雪。"
        ),
        Shot(
            shot_id="1-02",
            chapter_id=1,
            chapter_name="童年时光",
            duration=5,
            image_prompt="test",
            video_prompt="test",
            narration="在章丘于家庄，一个男孩来到了这个世界。"
        ),
        Shot(
            shot_id="2-01",
            chapter_id=2,
            chapter_name="求学路",
            duration=10,
            image_prompt="test",
            video_prompt="test",
            narration="那时候上学，要走七八里山路。冬天的早晨，天还没亮就得出发。"
        ),
    ]
    
    storyboard = Storyboard(
        id="test_001",
        title="我们的来时路",
        shots=test_shots
    )
    
    # 生成字幕
    generator = SubtitleGenerator(output_dir="./output/test_subtitles")
    subtitle = generator.generate_from_storyboard(storyboard)
    
    print(f"\n生成字幕: {len(subtitle.cues)} 条")
    print(f"总时长: {subtitle.duration:.1f}秒")
    
    # 显示SRT格式
    print("\nSRT格式预览:")
    print("-" * 30)
    print(subtitle.to_srt()[:500])
    
    # 保存多种格式
    saved = generator.save_subtitle(
        subtitle,
        "test_subtitle",
        formats=[SubtitleFormat.SRT, SubtitleFormat.ASS, SubtitleFormat.JSON]
    )
    
    print("\n保存的文件:")
    for fmt, path in saved.items():
        print(f"  {fmt}: {path}")
    
    # 测试剪映导出
    print("\n" + "=" * 50)
    print("测试剪映字幕导出")
    print("=" * 50)
    
    jianying_exporter = JianyingSubtitleExporter()
    jianying_data = jianying_exporter.export(subtitle)
    
    print(f"导出 {len(jianying_data['texts'])} 条字幕")
    print(f"总时长: {jianying_data['duration'] / 1000000:.1f}秒")

