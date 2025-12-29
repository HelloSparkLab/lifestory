"""
视频生成服务
支持图生视频和Mock模式
"""

import os
import time
import json
import logging
import hashlib
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config import (
    GenerationMode,
    VideoModel,
    VideoGenerationConfig,
    get_default_config,
)
from coze_client import CozeClient, CozeAPIError
from models import Shot, GenerationStatus, GenerationTask

logger = logging.getLogger(__name__)


@dataclass
class VideoResult:
    """视频生成结果"""
    shot_id: str
    video_url: str
    video_path: str
    status: GenerationStatus
    image_url: str  # 起始图像
    video_prompt: str
    model: str
    duration: int
    cost: float = 0.0
    generation_time: float = 0.0
    error_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "shot_id": self.shot_id,
            "video_url": self.video_url,
            "video_path": self.video_path,
            "status": self.status.value,
            "image_url": self.image_url,
            "video_prompt": self.video_prompt,
            "model": self.model,
            "duration": self.duration,
            "cost": self.cost,
            "generation_time": self.generation_time,
            "error_message": self.error_message,
        }


class VideoGenerator:
    """
    视频生成器
    
    支持多种生成模式：
    - Mock: 返回占位视频，用于流程测试
    - Preview: 低分辨率快速生成
    - Production: 高质量生成
    
    使用示例:
        generator = VideoGenerator(mode="mock")
        
        # 从图像生成视频
        result = generator.generate(
            shot_id="1-01",
            image_url="https://...",
            video_prompt="镜头缓缓推进..."
        )
        
        # 批量生成
        results = generator.generate_batch(shots)
    """
    
    def __init__(
        self,
        mode: str = "mock",
        config: VideoGenerationConfig = None,
        client: CozeClient = None,
        output_dir: str = "./output/videos"
    ):
        """
        初始化视频生成器
        
        Args:
            mode: 生成模式 (mock/preview/production)
            config: 视频生成配置
            client: Coze客户端
            output_dir: 输出目录
        """
        self.mode = GenerationMode(mode)
        self.config = config or get_default_config(mode).video_config
        self.client = client or CozeClient()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成统计
        self.stats = {
            "total_requests": 0,
            "successful": 0,
            "failed": 0,
            "total_cost": 0.0,
            "total_time": 0.0,
            "total_video_duration": 0,
        }
        
        logger.info(f"VideoGenerator initialized in {mode} mode")
    
    def generate(
        self,
        shot_id: str,
        image_url: str,
        video_prompt: str,
        duration: int = 5,
        save_to_disk: bool = True
    ) -> VideoResult:
        """
        从图像生成视频
        
        Args:
            shot_id: 镜头ID
            image_url: 起始图像URL
            video_prompt: 视频运动提示词
            duration: 视频时长（秒）
            save_to_disk: 是否保存到磁盘
            
        Returns:
            VideoResult对象
        """
        self.stats["total_requests"] += 1
        start_time = time.time()
        
        try:
            if self.mode == GenerationMode.MOCK:
                result = self._generate_mock(shot_id, image_url, video_prompt, duration)
            else:
                result = self._generate_real(shot_id, image_url, video_prompt, duration)
            
            # 保存到磁盘
            if save_to_disk and result.status == GenerationStatus.COMPLETED:
                self._save_result(result)
            
            self.stats["successful"] += 1
            self.stats["total_cost"] += result.cost
            self.stats["total_video_duration"] += duration
            
        except Exception as e:
            logger.error(f"Video generation failed for {shot_id}: {e}")
            result = VideoResult(
                shot_id=shot_id,
                video_url="",
                video_path="",
                status=GenerationStatus.FAILED,
                image_url=image_url,
                video_prompt=video_prompt,
                model=self.config.model.value,
                duration=duration,
                error_message=str(e)
            )
            self.stats["failed"] += 1
        
        result.generation_time = time.time() - start_time
        self.stats["total_time"] += result.generation_time
        
        return result
    
    def generate_batch(
        self,
        shots: List[Shot],
        progress_callback=None
    ) -> List[VideoResult]:
        """
        批量生成视频
        
        Args:
            shots: 镜头列表（需要已有image_url）
            progress_callback: 进度回调函数
            
        Returns:
            VideoResult列表
        """
        results = []
        total = len(shots)
        
        # 过滤掉没有图像的镜头
        valid_shots = [s for s in shots if s.image_url]
        if len(valid_shots) < total:
            logger.warning(f"Skipping {total - len(valid_shots)} shots without images")
        
        logger.info(f"Starting batch video generation for {len(valid_shots)} shots")
        
        for i, shot in enumerate(valid_shots):
            result = self.generate(
                shot_id=shot.shot_id,
                image_url=shot.image_url,
                video_prompt=shot.video_prompt,
                duration=shot.duration
            )
            results.append(result)
            
            # 更新镜头状态
            shot.video_url = result.video_url
            shot.video_path = result.video_path
            shot.video_status = result.status
            
            # 进度回调
            if progress_callback:
                progress_callback(i + 1, len(valid_shots), result)
            
            # 批次间隔（真实API需要更长间隔）
            if self.mode != GenerationMode.MOCK and i < len(valid_shots) - 1:
                time.sleep(2)
        
        logger.info(f"Batch video generation completed: {self.stats['successful']}/{len(valid_shots)} successful")
        
        return results
    
    def _generate_mock(
        self, 
        shot_id: str, 
        image_url: str, 
        video_prompt: str, 
        duration: int
    ) -> VideoResult:
        """生成Mock视频"""
        # 生成唯一的mock视频URL
        prompt_hash = hashlib.md5(video_prompt.encode()).hexdigest()[:8]
        
        # 使用示例视频URL（实际测试时可替换为本地占位视频）
        mock_url = self._create_mock_video_url(shot_id, duration)
        
        # 模拟生成延迟
        time.sleep(0.2)
        
        return VideoResult(
            shot_id=shot_id,
            video_url=mock_url,
            video_path=str(self.output_dir / f"{shot_id}_mock.mp4"),
            status=GenerationStatus.COMPLETED,
            image_url=image_url,
            video_prompt=video_prompt,
            model="mock",
            duration=duration,
            cost=0.0,
        )
    
    def _create_mock_video_url(self, shot_id: str, duration: int) -> str:
        """创建Mock视频URL"""
        # 返回一个描述性的mock URL
        # 实际项目中可以使用本地生成的占位视频
        return f"mock://video/{shot_id}_duration_{duration}s.mp4"
    
    def _generate_real(
        self,
        shot_id: str,
        image_url: str,
        video_prompt: str,
        duration: int
    ) -> VideoResult:
        """调用真实API生成视频"""
        try:
            # 增强prompt
            enhanced_prompt = self._enhance_prompt(video_prompt)
            
            # 调用Coze工作流
            result = self.client.generate_video(
                image_url=image_url,
                video_prompt=enhanced_prompt,
                duration=duration,
                motion_intensity=self.config.motion_intensity
            )
            
            # 解析结果
            video_url = result.get("video_url", "")
            
            return VideoResult(
                shot_id=shot_id,
                video_url=video_url,
                video_path="",  # 后续下载
                status=GenerationStatus.COMPLETED if video_url else GenerationStatus.FAILED,
                image_url=image_url,
                video_prompt=enhanced_prompt,
                model=self.config.model.value,
                duration=duration,
                cost=self._calculate_cost(duration),
            )
            
        except CozeAPIError as e:
            logger.error(f"Coze API error: {e}")
            raise
    
    def _enhance_prompt(self, prompt: str) -> str:
        """增强视频提示词"""
        # 添加运动控制关键词
        motion_suffix = ", smooth motion, cinematic camera movement, professional videography"
        
        if not prompt.endswith(motion_suffix):
            prompt = prompt.rstrip(",. ") + motion_suffix
        
        return prompt
    
    def _calculate_cost(self, duration: int) -> float:
        """计算成本"""
        from config import COST_ESTIMATES
        base_cost = COST_ESTIMATES["video"].get(self.config.model, 0.20)
        return base_cost * (duration / 5)  # 按5秒为单位计费
    
    def _save_result(self, result: VideoResult):
        """保存结果到磁盘"""
        if self.mode == GenerationMode.MOCK:
            # Mock模式：创建元数据文件
            metadata = {
                "shot_id": result.shot_id,
                "video_url": result.video_url,
                "image_url": result.image_url,
                "video_prompt": result.video_prompt,
                "duration": result.duration,
                "model": result.model,
                "generated_at": datetime.now().isoformat(),
            }
            metadata_path = self.output_dir / f"{result.shot_id}_metadata.json"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
        else:
            # 真实模式：下载视频
            self._download_video(result.video_url, result.video_path)
    
    def _download_video(self, url: str, path: str):
        """下载视频"""
        import requests
        try:
            response = requests.get(url, timeout=120, stream=True)
            response.raise_for_status()
            with open(path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            logger.info(f"Video saved to {path}")
        except Exception as e:
            logger.error(f"Failed to download video: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            **self.stats,
            "mode": self.mode.value,
            "model": self.config.model.value,
            "success_rate": (
                self.stats["successful"] / self.stats["total_requests"] * 100
                if self.stats["total_requests"] > 0 else 0
            ),
            "average_generation_time": (
                self.stats["total_time"] / self.stats["total_requests"]
                if self.stats["total_requests"] > 0 else 0
            ),
        }


class MockVideoGenerator(VideoGenerator):
    """
    纯Mock视频生成器
    用于完全离线测试
    """
    
    def __init__(self, output_dir: str = "./output/videos"):
        super().__init__(mode="mock", output_dir=output_dir)
    
    def generate(self, shot_id: str, image_url: str, video_prompt: str, **kwargs) -> VideoResult:
        """生成Mock视频"""
        duration = kwargs.get("duration", 5)
        return self._generate_mock(shot_id, image_url, video_prompt, duration)


class VideoSynthesizer:
    """
    视频合成器
    将多个视频片段合成为完整视频
    """
    
    def __init__(self, output_dir: str = "./output/final"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def synthesize(
        self,
        video_results: List[VideoResult],
        audio_path: str = None,
        output_filename: str = None
    ) -> str:
        """
        合成最终视频
        
        Args:
            video_results: 视频片段列表
            audio_path: 背景音频路径
            output_filename: 输出文件名
            
        Returns:
            输出视频路径
        """
        if not output_filename:
            output_filename = f"final_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
        
        output_path = self.output_dir / output_filename
        
        # 生成合成配置
        synthesis_config = {
            "output_path": str(output_path),
            "video_clips": [
                {
                    "shot_id": r.shot_id,
                    "video_path": r.video_path or r.video_url,
                    "duration": r.duration,
                }
                for r in video_results
                if r.status == GenerationStatus.COMPLETED
            ],
            "audio_path": audio_path,
            "total_duration": sum(r.duration for r in video_results),
            "created_at": datetime.now().isoformat(),
        }
        
        # 保存合成配置
        config_path = self.output_dir / f"{output_filename.replace('.mp4', '_config.json')}"
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(synthesis_config, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Video synthesis config saved to {config_path}")
        
        # TODO: 实际的视频合成逻辑
        # 可以使用 moviepy 或 ffmpeg
        
        return str(output_path)


if __name__ == "__main__":
    # 测试代码
    from models import Shot
    
    # 创建测试镜头（假设已有图像）
    test_shots = [
        Shot(
            shot_id="1-01",
            chapter_id=1,
            chapter_name="童年时光",
            duration=5,
            image_prompt="1966年中国山东农村冬季全景",
            video_prompt="航拍镜头缓缓下降，从天空俯瞰村庄",
            narration="那一年的冬天，雪下得很大。",
            image_url="https://via.placeholder.com/1920x1080/4A90A4/ffffff?text=Shot+1-01",
        ),
        Shot(
            shot_id="1-02",
            chapter_id=1,
            chapter_name="童年时光",
            duration=5,
            image_prompt="1960年代中国农村土坯房室内",
            video_prompt="室内固定镜头，煤油灯火焰轻轻摇曳",
            narration="在村子里，一个男孩来到了这个世界。",
            image_url="https://via.placeholder.com/1920x1080/4A90A4/ffffff?text=Shot+1-02",
        ),
    ]
    
    # 测试Mock生成
    print("=" * 50)
    print("测试Mock视频生成")
    print("=" * 50)
    
    generator = VideoGenerator(mode="mock")
    
    def progress_callback(current, total, result):
        print(f"Progress: {current}/{total} - {result.shot_id} - {result.status.value}")
    
    results = generator.generate_batch(test_shots, progress_callback)
    
    print("\n统计信息:")
    print(json.dumps(generator.get_stats(), indent=2, ensure_ascii=False))
    
    print("\n生成结果:")
    for r in results:
        print(f"  {r.shot_id}: {r.video_url}")
    
    # 测试视频合成
    print("\n" + "=" * 50)
    print("测试视频合成")
    print("=" * 50)
    
    synthesizer = VideoSynthesizer()
    output_path = synthesizer.synthesize(results)
    print(f"合成配置已保存，输出路径: {output_path}")

