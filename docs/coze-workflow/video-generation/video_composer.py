"""
视频合成器
整合图像、视频片段、音频、字幕，生成最终视频
支持剪映/CapCut草稿导出
"""

import json
import logging
import uuid
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import shutil

from models import Shot, Storyboard, GenerationStatus
from subtitle_generator import Subtitle, SubtitleCue

logger = logging.getLogger(__name__)


# ============ 剪映草稿格式 ============

@dataclass
class JianyingDraft:
    """
    剪映草稿格式
    
    剪映草稿结构:
    draft_folder/
    ├── draft_content.json  # 主配置文件
    ├── draft_meta_info.json  # 元信息
    └── Resources/  # 资源文件夹
        ├── images/
        ├── videos/
        └── audios/
    """
    
    name: str
    resolution_width: int = 1920
    resolution_height: int = 1080
    fps: int = 30
    duration: int = 0  # 微秒
    
    # 轨道
    video_tracks: List[Dict] = field(default_factory=list)
    audio_tracks: List[Dict] = field(default_factory=list)
    text_tracks: List[Dict] = field(default_factory=list)
    
    # 素材
    materials: List[Dict] = field(default_factory=list)
    
    def __post_init__(self):
        self.id = str(uuid.uuid4())
        self.created_time = int(datetime.now().timestamp() * 1000000)
    
    def add_video_clip(
        self,
        source_path: str,
        start_time: int,  # 微秒
        duration: int,    # 微秒
        track_index: int = 0
    ) -> str:
        """添加视频片段"""
        clip_id = str(uuid.uuid4())
        
        # 添加素材
        material = {
            "id": clip_id,
            "type": "video",
            "path": source_path,
            "duration": duration,
        }
        self.materials.append(material)
        
        # 添加到轨道
        while len(self.video_tracks) <= track_index:
            self.video_tracks.append({"segments": []})
        
        segment = {
            "id": str(uuid.uuid4()),
            "material_id": clip_id,
            "target_timerange": {
                "start": start_time,
                "duration": duration
            },
            "source_timerange": {
                "start": 0,
                "duration": duration
            }
        }
        self.video_tracks[track_index]["segments"].append(segment)
        
        return clip_id
    
    def add_image_clip(
        self,
        source_path: str,
        start_time: int,
        duration: int,
        track_index: int = 0
    ) -> str:
        """添加图片片段"""
        clip_id = str(uuid.uuid4())
        
        material = {
            "id": clip_id,
            "type": "photo",
            "path": source_path,
            "duration": duration,
        }
        self.materials.append(material)
        
        while len(self.video_tracks) <= track_index:
            self.video_tracks.append({"segments": []})
        
        segment = {
            "id": str(uuid.uuid4()),
            "material_id": clip_id,
            "target_timerange": {
                "start": start_time,
                "duration": duration
            }
        }
        self.video_tracks[track_index]["segments"].append(segment)
        
        return clip_id
    
    def add_audio_clip(
        self,
        source_path: str,
        start_time: int,
        duration: int,
        volume: float = 1.0,
        track_index: int = 0
    ) -> str:
        """添加音频片段"""
        clip_id = str(uuid.uuid4())
        
        material = {
            "id": clip_id,
            "type": "audio",
            "path": source_path,
            "duration": duration,
        }
        self.materials.append(material)
        
        while len(self.audio_tracks) <= track_index:
            self.audio_tracks.append({"segments": []})
        
        segment = {
            "id": str(uuid.uuid4()),
            "material_id": clip_id,
            "target_timerange": {
                "start": start_time,
                "duration": duration
            },
            "volume": volume
        }
        self.audio_tracks[track_index]["segments"].append(segment)
        
        return clip_id
    
    def add_text(
        self,
        text: str,
        start_time: int,
        duration: int,
        font_size: int = 48,
        position_y: float = 0.9,
        track_index: int = 0
    ) -> str:
        """添加文字/字幕"""
        text_id = str(uuid.uuid4())
        
        while len(self.text_tracks) <= track_index:
            self.text_tracks.append({"segments": []})
        
        segment = {
            "id": text_id,
            "content": text,
            "target_timerange": {
                "start": start_time,
                "duration": duration
            },
            "font": {
                "name": "Microsoft YaHei",
                "size": font_size,
            },
            "position": {
                "x": 0.5,
                "y": position_y
            },
            "style": {
                "color": [1.0, 1.0, 1.0],
                "stroke_color": [0.0, 0.0, 0.0],
                "stroke_width": 0.1,
            }
        }
        self.text_tracks[track_index]["segments"].append(segment)
        
        return text_id
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "created_time": self.created_time,
            "canvas_config": {
                "width": self.resolution_width,
                "height": self.resolution_height,
                "ratio": f"{self.resolution_width}:{self.resolution_height}"
            },
            "fps": self.fps,
            "duration": self.duration,
            "tracks": {
                "video": self.video_tracks,
                "audio": self.audio_tracks,
                "text": self.text_tracks
            },
            "materials": self.materials
        }
    
    def to_json(self) -> str:
        """转换为JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class VideoComposer:
    """
    视频合成器
    
    功能：
    - 生成剪映/CapCut可导入的草稿
    - 生成FFmpeg合成脚本
    - 管理素材和时间轴
    
    使用示例:
        composer = VideoComposer()
        
        # 从分镜脚本创建草稿
        draft = composer.create_draft_from_storyboard(
            storyboard=storyboard,
            images=image_results,
            videos=video_results,
            audios=audio_results,
            subtitle=subtitle
        )
        
        # 导出
        composer.export_jianying_draft(draft, "output_folder")
    """
    
    def __init__(self, output_dir: str = "./output/compose"):
        """
        初始化视频合成器
        
        Args:
            output_dir: 输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("VideoComposer initialized")
    
    def create_draft_from_storyboard(
        self,
        storyboard: Storyboard,
        images: List[Dict] = None,
        videos: List[Dict] = None,
        audios: List[Dict] = None,
        subtitle: Subtitle = None,
        use_videos: bool = True,
        background_music: str = None
    ) -> JianyingDraft:
        """
        从分镜脚本创建剪映草稿
        
        Args:
            storyboard: 分镜脚本
            images: 图像结果列表
            videos: 视频结果列表
            audios: 音频结果列表
            subtitle: 字幕对象
            use_videos: 是否使用视频片段（否则用图片）
            background_music: 背景音乐路径
            
        Returns:
            JianyingDraft对象
        """
        draft = JianyingDraft(name=storyboard.title)
        
        # 构建索引
        image_map = {r["shot_id"]: r for r in (images or [])}
        video_map = {r["shot_id"]: r for r in (videos or [])}
        audio_map = {r["shot_id"]: r for r in (audios or [])}
        
        current_time = 0  # 微秒
        
        for shot in storyboard.shots:
            duration_us = shot.duration * 1000000  # 转换为微秒
            
            # 添加视频/图片
            if use_videos and shot.shot_id in video_map:
                video = video_map[shot.shot_id]
                source = video.get("video_path") or video.get("video_url", "")
                draft.add_video_clip(source, current_time, duration_us)
            elif shot.shot_id in image_map:
                image = image_map[shot.shot_id]
                source = image.get("image_path") or image.get("image_url", "")
                draft.add_image_clip(source, current_time, duration_us)
            
            # 添加旁白音频
            if shot.shot_id in audio_map:
                audio = audio_map[shot.shot_id]
                source = audio.get("audio_path") or audio.get("audio_url", "")
                audio_duration = int(audio.get("duration", shot.duration) * 1000000)
                draft.add_audio_clip(source, current_time, audio_duration, track_index=0)
            
            current_time += duration_us
        
        # 添加字幕
        if subtitle:
            for cue in subtitle.cues:
                start_us = int(cue.start_time * 1000000)
                duration_us = int((cue.end_time - cue.start_time) * 1000000)
                draft.add_text(cue.text, start_us, duration_us)
        
        # 添加背景音乐
        if background_music:
            draft.add_audio_clip(
                background_music,
                0,
                current_time,
                volume=0.3,  # 背景音乐音量较低
                track_index=1
            )
        
        draft.duration = current_time
        
        return draft
    
    def export_jianying_draft(
        self,
        draft: JianyingDraft,
        output_folder: str,
        copy_resources: bool = False
    ) -> str:
        """
        导出剪映草稿
        
        Args:
            draft: 草稿对象
            output_folder: 输出文件夹名
            copy_resources: 是否复制资源文件
            
        Returns:
            草稿文件夹路径
        """
        draft_path = self.output_dir / output_folder
        draft_path.mkdir(parents=True, exist_ok=True)
        
        # 创建资源文件夹
        resources_path = draft_path / "Resources"
        resources_path.mkdir(exist_ok=True)
        
        # 保存主配置
        content_path = draft_path / "draft_content.json"
        with open(content_path, 'w', encoding='utf-8') as f:
            f.write(draft.to_json())
        
        # 保存元信息
        meta = {
            "draft_id": draft.id,
            "draft_name": draft.name,
            "created_time": draft.created_time,
            "duration": draft.duration,
            "resolution": {
                "width": draft.resolution_width,
                "height": draft.resolution_height
            }
        }
        meta_path = draft_path / "draft_meta_info.json"
        with open(meta_path, 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
        
        # 复制资源文件（可选）
        if copy_resources:
            self._copy_resources(draft, resources_path)
        
        logger.info(f"Jianying draft exported to {draft_path}")
        
        return str(draft_path)
    
    def generate_ffmpeg_script(
        self,
        storyboard: Storyboard,
        images: List[Dict] = None,
        videos: List[Dict] = None,
        audios: List[Dict] = None,
        subtitle_file: str = None,
        output_file: str = "final_video.mp4"
    ) -> str:
        """
        生成FFmpeg合成脚本
        
        Args:
            storyboard: 分镜脚本
            images: 图像结果
            videos: 视频结果
            audios: 音频结果
            subtitle_file: 字幕文件路径
            output_file: 输出文件名
            
        Returns:
            FFmpeg脚本内容
        """
        script_lines = ["#!/bin/bash", "", "# 视频合成脚本", "# 自动生成于 " + datetime.now().isoformat(), ""]
        
        # 构建索引
        image_map = {r["shot_id"]: r for r in (images or [])}
        video_map = {r["shot_id"]: r for r in (videos or [])}
        audio_map = {r["shot_id"]: r for r in (audios or [])}
        
        # 创建临时文件列表
        video_list = []
        audio_list = []
        
        for i, shot in enumerate(storyboard.shots):
            shot_id = shot.shot_id
            
            # 视频/图片输入
            if shot_id in video_map:
                video_list.append(video_map[shot_id].get("video_path", ""))
            elif shot_id in image_map:
                img_path = image_map[shot_id].get("image_path", "")
                # 图片转视频
                video_list.append(f"# 图片转视频: {img_path} -> {shot.duration}秒")
            
            # 音频输入
            if shot_id in audio_map:
                audio_list.append(audio_map[shot_id].get("audio_path", ""))
        
        # 生成FFmpeg命令
        script_lines.append("# 步骤1: 创建视频片段列表")
        script_lines.append("cat > video_list.txt << EOF")
        for v in video_list:
            script_lines.append(f"file '{v}'")
        script_lines.append("EOF")
        script_lines.append("")
        
        script_lines.append("# 步骤2: 合并视频片段")
        script_lines.append("ffmpeg -f concat -safe 0 -i video_list.txt -c copy temp_video.mp4")
        script_lines.append("")
        
        script_lines.append("# 步骤3: 合并音频")
        script_lines.append("# ffmpeg -i audio1.mp3 -i audio2.mp3 ... -filter_complex concat=n=N:v=0:a=1 temp_audio.mp3")
        script_lines.append("")
        
        script_lines.append("# 步骤4: 合成最终视频")
        cmd = f"ffmpeg -i temp_video.mp4 -i temp_audio.mp3"
        if subtitle_file:
            cmd += f" -vf subtitles={subtitle_file}"
        cmd += f" -c:v libx264 -c:a aac {output_file}"
        script_lines.append(cmd)
        script_lines.append("")
        
        script_lines.append("# 清理临时文件")
        script_lines.append("rm -f video_list.txt temp_video.mp4 temp_audio.mp3")
        script_lines.append("")
        
        script_lines.append(f'echo "视频合成完成: {output_file}"')
        
        script_content = "\n".join(script_lines)
        
        # 保存脚本
        script_path = self.output_dir / "compose_video.sh"
        with open(script_path, 'w') as f:
            f.write(script_content)
        
        logger.info(f"FFmpeg script saved to {script_path}")
        
        return script_content
    
    def generate_composition_config(
        self,
        storyboard: Storyboard,
        images: List[Dict] = None,
        videos: List[Dict] = None,
        audios: List[Dict] = None,
        subtitle: Subtitle = None
    ) -> Dict[str, Any]:
        """
        生成合成配置JSON
        
        可用于API调用或其他视频合成工具
        
        Args:
            storyboard: 分镜脚本
            images: 图像结果
            videos: 视频结果
            audios: 音频结果
            subtitle: 字幕对象
            
        Returns:
            合成配置字典
        """
        # 构建索引
        image_map = {r["shot_id"]: r for r in (images or [])}
        video_map = {r["shot_id"]: r for r in (videos or [])}
        audio_map = {r["shot_id"]: r for r in (audios or [])}
        
        clips = []
        current_time = 0.0
        
        for shot in storyboard.shots:
            clip = {
                "shot_id": shot.shot_id,
                "chapter_id": shot.chapter_id,
                "chapter_name": shot.chapter_name,
                "start_time": current_time,
                "duration": shot.duration,
                "end_time": current_time + shot.duration,
            }
            
            # 视频/图片
            if shot.shot_id in video_map:
                clip["video"] = video_map[shot.shot_id]
            if shot.shot_id in image_map:
                clip["image"] = image_map[shot.shot_id]
            
            # 音频
            if shot.shot_id in audio_map:
                clip["audio"] = audio_map[shot.shot_id]
            
            # 旁白
            clip["narration"] = shot.narration
            
            clips.append(clip)
            current_time += shot.duration
        
        # 字幕
        subtitles = []
        if subtitle:
            for cue in subtitle.cues:
                subtitles.append(cue.to_dict())
        
        config = {
            "title": storyboard.title,
            "subtitle": storyboard.subtitle,
            "total_duration": current_time,
            "resolution": {
                "width": 1920,
                "height": 1080
            },
            "fps": 30,
            "clips": clips,
            "subtitles": subtitles,
            "created_at": datetime.now().isoformat(),
        }
        
        # 保存配置
        config_path = self.output_dir / "composition_config.json"
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Composition config saved to {config_path}")
        
        return config
    
    def _copy_resources(self, draft: JianyingDraft, resources_path: Path):
        """复制资源文件到草稿目录"""
        for material in draft.materials:
            src_path = material.get("path", "")
            if src_path and Path(src_path).exists():
                # 根据类型放入不同子目录
                mat_type = material.get("type", "other")
                type_dir = resources_path / f"{mat_type}s"
                type_dir.mkdir(exist_ok=True)
                
                dst_path = type_dir / Path(src_path).name
                shutil.copy(src_path, dst_path)
                
                # 更新路径为相对路径
                material["path"] = str(dst_path.relative_to(resources_path.parent))


class OnlineVideoComposer:
    """
    在线视频合成服务
    
    支持调用云端视频合成API（如剪映云、Coze工作流等）
    """
    
    def __init__(self, client=None):
        self.client = client
        logger.info("OnlineVideoComposer initialized")
    
    def compose_via_coze(
        self,
        composition_config: Dict[str, Any],
        workflow_id: str = None
    ) -> Dict[str, Any]:
        """
        通过Coze工作流合成视频
        
        Args:
            composition_config: 合成配置
            workflow_id: 视频合成工作流ID
            
        Returns:
            合成结果
        """
        if not self.client:
            logger.warning("Coze client not configured")
            return {"status": "mock", "message": "需要配置Coze客户端"}
        
        # 调用Coze工作流
        result = self.client.run_workflow(
            workflow_id=workflow_id,
            parameters={"composition_config": json.dumps(composition_config)}
        )
        
        return result
    
    def compose_via_jianying_api(
        self,
        draft: JianyingDraft
    ) -> Dict[str, Any]:
        """
        通过剪映API合成视频（如果可用）
        
        注意：剪映目前没有公开的云端合成API，
        这里预留接口以备将来使用
        """
        logger.warning("剪映云端API暂不可用，请使用本地剪映导入草稿")
        return {
            "status": "not_available",
            "message": "请导出草稿后在剪映APP中打开并导出视频",
            "draft_name": draft.name
        }


if __name__ == "__main__":
    # 测试代码
    from models import Shot, Storyboard
    from subtitle_generator import SubtitleGenerator
    
    print("=" * 50)
    print("测试视频合成器")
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
            narration="一九六六年的冬天，雪下得很大。"
        ),
        Shot(
            shot_id="1-02",
            chapter_id=1,
            chapter_name="童年时光",
            duration=5,
            image_prompt="test",
            video_prompt="test",
            narration="在村子里，一个男孩来到了这个世界。"
        ),
    ]
    
    storyboard = Storyboard(
        id="test_001",
        title="我们的来时路",
        shots=test_shots
    )
    
    # 模拟生成结果
    images = [
        {"shot_id": "1-01", "image_path": "/path/to/1-01.png", "image_url": "http://..."},
        {"shot_id": "1-02", "image_path": "/path/to/1-02.png", "image_url": "http://..."},
    ]
    
    audios = [
        {"shot_id": "1-01", "audio_path": "/path/to/1-01.mp3", "duration": 4.5},
        {"shot_id": "1-02", "audio_path": "/path/to/1-02.mp3", "duration": 4.8},
    ]
    
    # 生成字幕
    subtitle_gen = SubtitleGenerator(output_dir="./output/test_compose")
    subtitle = subtitle_gen.generate_from_storyboard(storyboard)
    
    # 创建合成器
    composer = VideoComposer(output_dir="./output/test_compose")
    
    # 创建剪映草稿
    draft = composer.create_draft_from_storyboard(
        storyboard=storyboard,
        images=images,
        audios=audios,
        subtitle=subtitle,
        use_videos=False
    )
    
    print(f"\n创建草稿: {draft.name}")
    print(f"  时长: {draft.duration / 1000000:.1f}秒")
    print(f"  视频轨道: {len(draft.video_tracks)}")
    print(f"  音频轨道: {len(draft.audio_tracks)}")
    print(f"  文字轨道: {len(draft.text_tracks)}")
    
    # 导出
    draft_path = composer.export_jianying_draft(draft, "test_draft")
    print(f"\n草稿导出到: {draft_path}")
    
    # 生成合成配置
    config = composer.generate_composition_config(
        storyboard=storyboard,
        images=images,
        audios=audios,
        subtitle=subtitle
    )
    
    print(f"\n合成配置已生成，包含 {len(config['clips'])} 个片段")
    
    # 生成FFmpeg脚本
    ffmpeg_script = composer.generate_ffmpeg_script(
        storyboard=storyboard,
        images=images,
        audios=audios
    )
    
    print("\nFFmpeg脚本已生成")

