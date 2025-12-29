"""
音频生成服务
支持TTS语音合成、背景音乐处理
"""

import os
import time
import json
import logging
import hashlib
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from config import GenerationMode, get_default_config
from coze_client import CozeClient, CozeAPIError
from models import Shot, GenerationStatus

logger = logging.getLogger(__name__)


# ============ TTS配置 ============

class TTSVoice:
    """TTS音色配置"""
    # 火山引擎/字节跳动 TTS 音色
    VOLCANO_VOICES = {
        # 中文男声
        "zh_male_narrator": {"id": "zh_male_narrator", "name": "男声旁白", "lang": "zh-CN"},
        "zh_male_warm": {"id": "zh_male_warm", "name": "温暖男声", "lang": "zh-CN"},
        "zh_male_mature": {"id": "zh_male_mature", "name": "成熟男声", "lang": "zh-CN"},
        
        # 中文女声
        "zh_female_narrator": {"id": "zh_female_narrator", "name": "女声旁白", "lang": "zh-CN"},
        "zh_female_warm": {"id": "zh_female_warm", "name": "温暖女声", "lang": "zh-CN"},
        "zh_female_gentle": {"id": "zh_female_gentle", "name": "温柔女声", "lang": "zh-CN"},
    }
    
    # Coze内置TTS（如果可用）
    COZE_VOICES = {
        "default_male": {"id": "default_male", "name": "默认男声"},
        "default_female": {"id": "default_female", "name": "默认女声"},
    }


@dataclass
class TTSConfig:
    """TTS配置"""
    voice_id: str = "zh_female_narrator"
    speed: float = 1.0  # 语速 0.5-2.0
    pitch: float = 1.0  # 音调 0.5-2.0
    volume: float = 1.0  # 音量 0.0-1.0
    sample_rate: int = 24000  # 采样率
    format: str = "mp3"  # 输出格式


@dataclass
class AudioResult:
    """音频生成结果"""
    shot_id: str
    audio_url: str
    audio_path: str
    status: GenerationStatus
    text: str
    duration: float  # 音频时长（秒）
    voice_id: str
    cost: float = 0.0
    error_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "shot_id": self.shot_id,
            "audio_url": self.audio_url,
            "audio_path": self.audio_path,
            "status": self.status.value,
            "text": self.text,
            "duration": self.duration,
            "voice_id": self.voice_id,
            "cost": self.cost,
            "error_message": self.error_message,
        }


class AudioGenerator:
    """
    音频生成器
    
    支持功能：
    - TTS语音合成（旁白生成）
    - 音频时长计算
    - 背景音乐处理
    - Mock模式测试
    
    使用示例:
        generator = AudioGenerator(mode="mock")
        
        # 生成单个旁白
        result = generator.generate_narration(
            shot_id="1-01",
            text="一九六六年的冬天，雪下得很大。",
            voice_id="zh_female_narrator"
        )
        
        # 批量生成
        results = generator.generate_batch(shots)
    """
    
    def __init__(
        self,
        mode: str = "mock",
        tts_config: TTSConfig = None,
        client: CozeClient = None,
        output_dir: str = "./output/audio"
    ):
        """
        初始化音频生成器
        
        Args:
            mode: 生成模式 (mock/preview/production)
            tts_config: TTS配置
            client: Coze客户端
            output_dir: 输出目录
        """
        self.mode = GenerationMode(mode)
        self.tts_config = tts_config or TTSConfig()
        self.client = client or CozeClient()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 统计
        self.stats = {
            "total_requests": 0,
            "successful": 0,
            "failed": 0,
            "total_duration": 0.0,
            "total_cost": 0.0,
        }
        
        logger.info(f"AudioGenerator initialized in {mode} mode")
    
    def generate_narration(
        self,
        shot_id: str,
        text: str,
        voice_id: str = None,
        save_to_disk: bool = True
    ) -> AudioResult:
        """
        生成旁白音频
        
        Args:
            shot_id: 镜头ID
            text: 旁白文本
            voice_id: 音色ID
            save_to_disk: 是否保存到磁盘
            
        Returns:
            AudioResult对象
        """
        self.stats["total_requests"] += 1
        voice = voice_id or self.tts_config.voice_id
        
        try:
            if self.mode == GenerationMode.MOCK:
                result = self._generate_mock(shot_id, text, voice)
            else:
                result = self._generate_real(shot_id, text, voice)
            
            if save_to_disk and result.status == GenerationStatus.COMPLETED:
                self._save_result(result)
            
            self.stats["successful"] += 1
            self.stats["total_duration"] += result.duration
            self.stats["total_cost"] += result.cost
            
        except Exception as e:
            logger.error(f"Audio generation failed for {shot_id}: {e}")
            result = AudioResult(
                shot_id=shot_id,
                audio_url="",
                audio_path="",
                status=GenerationStatus.FAILED,
                text=text,
                duration=0.0,
                voice_id=voice,
                error_message=str(e)
            )
            self.stats["failed"] += 1
        
        return result
    
    def generate_batch(
        self,
        shots: List[Shot],
        voice_id: str = None,
        progress_callback=None
    ) -> List[AudioResult]:
        """
        批量生成旁白音频
        
        Args:
            shots: 镜头列表
            voice_id: 音色ID（统一使用）
            progress_callback: 进度回调
            
        Returns:
            AudioResult列表
        """
        results = []
        total = len(shots)
        
        logger.info(f"Starting batch audio generation for {total} shots")
        
        for i, shot in enumerate(shots):
            result = self.generate_narration(
                shot_id=shot.shot_id,
                text=shot.narration,
                voice_id=voice_id
            )
            results.append(result)
            
            # 更新镜头
            shot.audio_url = result.audio_url
            shot.audio_path = result.audio_path
            shot.audio_duration = result.duration
            
            if progress_callback:
                progress_callback(i + 1, total, result)
            
            # 间隔
            if self.mode != GenerationMode.MOCK and i < total - 1:
                time.sleep(0.5)
        
        logger.info(f"Batch audio generation completed: {self.stats['successful']}/{total}")
        
        return results
    
    def _generate_mock(self, shot_id: str, text: str, voice_id: str) -> AudioResult:
        """生成Mock音频"""
        # 估算音频时长：中文约 3-4 字/秒
        char_count = len(text.replace(" ", "").replace("\n", ""))
        estimated_duration = char_count / 3.5
        
        # 模拟延迟
        time.sleep(0.1)
        
        mock_url = f"mock://audio/{shot_id}_{voice_id}.mp3"
        
        return AudioResult(
            shot_id=shot_id,
            audio_url=mock_url,
            audio_path=str(self.output_dir / f"{shot_id}.mp3"),
            status=GenerationStatus.COMPLETED,
            text=text,
            duration=round(estimated_duration, 2),
            voice_id=voice_id,
            cost=0.0,
        )
    
    def _generate_real(self, shot_id: str, text: str, voice_id: str) -> AudioResult:
        """调用真实TTS API"""
        try:
            # 调用Coze TTS工作流（需要在Coze中配置）
            result = self.client.run_workflow(
                workflow_id="tts_workflow_id",  # 需要配置
                parameters={
                    "text": text,
                    "voice_id": voice_id,
                    "speed": self.tts_config.speed,
                    "format": self.tts_config.format,
                }
            )
            
            audio_url = result.get("audio_url", "")
            duration = result.get("duration", 0)
            
            return AudioResult(
                shot_id=shot_id,
                audio_url=audio_url,
                audio_path="",
                status=GenerationStatus.COMPLETED if audio_url else GenerationStatus.FAILED,
                text=text,
                duration=duration,
                voice_id=voice_id,
                cost=self._calculate_cost(len(text)),
            )
            
        except CozeAPIError as e:
            logger.error(f"TTS API error: {e}")
            raise
    
    def _calculate_cost(self, char_count: int) -> float:
        """计算TTS成本（按字符计费）"""
        # 火山引擎TTS约 ¥0.002/字符
        return char_count * 0.002 / 7  # 转换为美元
    
    def _save_result(self, result: AudioResult):
        """保存结果"""
        if self.mode == GenerationMode.MOCK:
            # Mock模式：保存元数据
            metadata = {
                "shot_id": result.shot_id,
                "text": result.text,
                "duration": result.duration,
                "voice_id": result.voice_id,
                "generated_at": datetime.now().isoformat(),
            }
            metadata_path = self.output_dir / f"{result.shot_id}_metadata.json"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
        else:
            # 真实模式：下载音频
            self._download_audio(result.audio_url, result.audio_path)
    
    def _download_audio(self, url: str, path: str):
        """下载音频文件"""
        import requests
        try:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            with open(path, 'wb') as f:
                f.write(response.content)
            logger.info(f"Audio saved to {path}")
        except Exception as e:
            logger.error(f"Failed to download audio: {e}")
    
    def estimate_duration(self, text: str) -> float:
        """
        估算文本朗读时长
        
        Args:
            text: 文本内容
            
        Returns:
            预估时长（秒）
        """
        # 中文约 3-4 字/秒，考虑语速调整
        char_count = len(text.replace(" ", "").replace("\n", ""))
        base_duration = char_count / 3.5
        return round(base_duration / self.tts_config.speed, 2)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self.stats,
            "mode": self.mode.value,
            "voice_id": self.tts_config.voice_id,
            "success_rate": (
                self.stats["successful"] / self.stats["total_requests"] * 100
                if self.stats["total_requests"] > 0 else 0
            ),
        }


class BackgroundMusicManager:
    """
    背景音乐管理器
    """
    
    # 预设背景音乐类型
    MUSIC_STYLES = {
        "nostalgic": {"name": "怀旧温情", "bpm": 70, "mood": "warm"},
        "hopeful": {"name": "希望光明", "bpm": 90, "mood": "bright"},
        "sad": {"name": "忧伤深沉", "bpm": 60, "mood": "melancholic"},
        "peaceful": {"name": "平静安详", "bpm": 65, "mood": "calm"},
        "documentary": {"name": "纪录片风格", "bpm": 80, "mood": "neutral"},
    }
    
    def __init__(self, music_dir: str = "./assets/music"):
        self.music_dir = Path(music_dir)
        self.music_dir.mkdir(parents=True, exist_ok=True)
    
    def get_music_for_chapter(self, chapter_id: int) -> Dict[str, Any]:
        """
        根据章节获取推荐的背景音乐风格
        
        Args:
            chapter_id: 章节ID
            
        Returns:
            音乐配置
        """
        # 根据章节内容推荐音乐风格
        chapter_music = {
            1: "nostalgic",    # 童年 - 怀旧
            2: "hopeful",      # 求学 - 希望
            3: "hopeful",      # 工作 - 希望
            4: "nostalgic",    # 恋爱 - 怀旧温情
            5: "peaceful",     # 成家 - 平静
            6: "sad",          # 困难 - 忧伤
            7: "hopeful",      # 奋斗 - 希望
            8: "peaceful",     # 回望 - 平静
        }
        
        style_key = chapter_music.get(chapter_id, "documentary")
        return {
            "chapter_id": chapter_id,
            "style": style_key,
            **self.MUSIC_STYLES[style_key]
        }
    
    def generate_music_timeline(self, shots: List[Shot]) -> List[Dict[str, Any]]:
        """
        生成背景音乐时间轴
        
        Args:
            shots: 镜头列表
            
        Returns:
            音乐时间轴配置
        """
        timeline = []
        current_time = 0.0
        current_chapter = 0
        
        for shot in shots:
            if shot.chapter_id != current_chapter:
                # 新章节，切换音乐
                music_config = self.get_music_for_chapter(shot.chapter_id)
                timeline.append({
                    "start_time": current_time,
                    "chapter_id": shot.chapter_id,
                    "music_style": music_config["style"],
                    "music_name": music_config["name"],
                    "fade_in": True if current_chapter == 0 else False,
                    "crossfade": True if current_chapter > 0 else False,
                })
                current_chapter = shot.chapter_id
            
            current_time += shot.duration
        
        # 添加结束淡出
        if timeline:
            timeline[-1]["fade_out_at"] = current_time - 3  # 最后3秒淡出
        
        return timeline


# 扩展Shot模型以支持音频
def extend_shot_with_audio(shot: Shot):
    """为Shot添加音频相关属性"""
    if not hasattr(shot, 'audio_url'):
        shot.audio_url = ""
    if not hasattr(shot, 'audio_path'):
        shot.audio_path = ""
    if not hasattr(shot, 'audio_duration'):
        shot.audio_duration = 0.0
    return shot


if __name__ == "__main__":
    # 测试代码
    from models import Shot
    
    print("=" * 50)
    print("测试音频生成器")
    print("=" * 50)
    
    # 创建测试镜头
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
            narration="在章丘于家庄，一个男孩来到了这个世界。他叫于永乐。"
        ),
        Shot(
            shot_id="1-03",
            chapter_id=1,
            chapter_name="童年时光",
            duration=10,
            image_prompt="test",
            video_prompt="test",
            narration="几乎同一时间，在隔壁县的王家屯，木匠家里也添了一个女儿。她叫王红云。二十年后，他们的命运将交织在一起。"
        ),
    ]
    
    # 扩展Shot
    for shot in test_shots:
        extend_shot_with_audio(shot)
    
    # 测试Mock生成
    generator = AudioGenerator(mode="mock")
    
    def progress_callback(current, total, result):
        print(f"  [{current}/{total}] {result.shot_id}: {result.duration:.1f}s")
    
    results = generator.generate_batch(test_shots, progress_callback=progress_callback)
    
    print(f"\n统计信息:")
    stats = generator.get_stats()
    print(f"  成功率: {stats['success_rate']:.0f}%")
    print(f"  总时长: {stats['total_duration']:.1f}秒")
    
    # 测试背景音乐管理
    print("\n" + "=" * 50)
    print("测试背景音乐管理")
    print("=" * 50)
    
    music_manager = BackgroundMusicManager()
    timeline = music_manager.generate_music_timeline(test_shots)
    
    print("音乐时间轴:")
    for item in timeline:
        print(f"  {item['start_time']:.1f}s - 第{item['chapter_id']}章: {item['music_name']}")

