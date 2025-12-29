"""
图像生成服务
支持多种模型和Mock模式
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
    ImageModel,
    ImageGenerationConfig,
    get_default_config,
)
from coze_client import CozeClient, CozeAPIError
from models import Shot, GenerationStatus, GenerationTask

logger = logging.getLogger(__name__)


@dataclass
class ImageResult:
    """图像生成结果"""
    shot_id: str
    image_url: str
    image_path: str
    status: GenerationStatus
    prompt: str
    model: str
    cost: float = 0.0
    generation_time: float = 0.0
    error_message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "shot_id": self.shot_id,
            "image_url": self.image_url,
            "image_path": self.image_path,
            "status": self.status.value,
            "prompt": self.prompt,
            "model": self.model,
            "cost": self.cost,
            "generation_time": self.generation_time,
            "error_message": self.error_message,
        }


class ImageGenerator:
    """
    图像生成器
    
    支持多种生成模式：
    - Mock: 返回占位图，用于流程测试
    - Preview: 低分辨率快速生成
    - Production: 高质量生成
    
    使用示例:
        generator = ImageGenerator(mode="mock")
        
        # 生成单张图片
        result = generator.generate(
            shot_id="1-01",
            prompt="1966年中国农村冬季..."
        )
        
        # 批量生成
        results = generator.generate_batch(shots)
    """
    
    def __init__(
        self,
        mode: str = "mock",
        config: ImageGenerationConfig = None,
        client: CozeClient = None,
        output_dir: str = "./output/images"
    ):
        """
        初始化图像生成器
        
        Args:
            mode: 生成模式 (mock/preview/production)
            config: 图像生成配置
            client: Coze客户端
            output_dir: 输出目录
        """
        self.mode = GenerationMode(mode)
        self.config = config or get_default_config(mode).image_config
        self.client = client or CozeClient()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 参考图像（用于角色一致性）
        self.reference_images: Dict[str, str] = {}
        
        # 生成统计
        self.stats = {
            "total_requests": 0,
            "successful": 0,
            "failed": 0,
            "total_cost": 0.0,
            "total_time": 0.0,
        }
        
        logger.info(f"ImageGenerator initialized in {mode} mode")
    
    def set_reference_image(self, character_id: str, image_path: str):
        """
        设置角色参考图像
        
        Args:
            character_id: 角色ID
            image_path: 图像路径或URL
        """
        self.reference_images[character_id] = image_path
        logger.info(f"Set reference image for character {character_id}")
    
    def generate(
        self,
        shot_id: str,
        prompt: str,
        reference_image: str = None,
        character_ids: List[str] = None,
        save_to_disk: bool = True
    ) -> ImageResult:
        """
        生成单张图像
        
        Args:
            shot_id: 镜头ID
            prompt: 图像提示词
            reference_image: 参考图像（覆盖默认）
            character_ids: 相关角色ID列表
            save_to_disk: 是否保存到磁盘
            
        Returns:
            ImageResult对象
        """
        self.stats["total_requests"] += 1
        start_time = time.time()
        
        # 获取参考图像
        ref_image = reference_image
        if not ref_image and character_ids:
            for char_id in character_ids:
                if char_id in self.reference_images:
                    ref_image = self.reference_images[char_id]
                    break
        
        try:
            if self.mode == GenerationMode.MOCK:
                result = self._generate_mock(shot_id, prompt)
            else:
                result = self._generate_real(shot_id, prompt, ref_image)
            
            # 保存到磁盘
            if save_to_disk and result.status == GenerationStatus.COMPLETED:
                self._save_result(result)
            
            self.stats["successful"] += 1
            self.stats["total_cost"] += result.cost
            
        except Exception as e:
            logger.error(f"Image generation failed for {shot_id}: {e}")
            result = ImageResult(
                shot_id=shot_id,
                image_url="",
                image_path="",
                status=GenerationStatus.FAILED,
                prompt=prompt,
                model=self.config.model.value,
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
    ) -> List[ImageResult]:
        """
        批量生成图像
        
        Args:
            shots: 镜头列表
            progress_callback: 进度回调函数
            
        Returns:
            ImageResult列表
        """
        results = []
        total = len(shots)
        
        logger.info(f"Starting batch generation for {total} shots")
        
        for i, shot in enumerate(shots):
            result = self.generate(
                shot_id=shot.shot_id,
                prompt=shot.image_prompt,
                character_ids=shot.characters
            )
            results.append(result)
            
            # 更新镜头状态
            shot.image_url = result.image_url
            shot.image_path = result.image_path
            shot.image_status = result.status
            
            # 进度回调
            if progress_callback:
                progress_callback(i + 1, total, result)
            
            # 批次间隔
            if self.mode != GenerationMode.MOCK and i < total - 1:
                time.sleep(1)
        
        logger.info(f"Batch generation completed: {self.stats['successful']}/{total} successful")
        
        return results
    
    def _generate_mock(self, shot_id: str, prompt: str) -> ImageResult:
        """生成Mock图像"""
        # 生成唯一的占位图URL
        prompt_hash = hashlib.md5(prompt.encode()).hexdigest()[:8]
        
        # 使用placeholder服务或本地生成
        mock_url = self._create_mock_image_url(shot_id, prompt_hash)
        
        # 模拟生成延迟
        time.sleep(0.1)
        
        return ImageResult(
            shot_id=shot_id,
            image_url=mock_url,
            image_path=str(self.output_dir / f"{shot_id}_mock.png"),
            status=GenerationStatus.COMPLETED,
            prompt=prompt,
            model="mock",
            cost=0.0,
        )
    
    def _create_mock_image_url(self, shot_id: str, prompt_hash: str) -> str:
        """创建Mock图像URL"""
        # 使用不同颜色区分章节
        chapter_colors = {
            "1": "4A90A4",  # 蓝灰
            "2": "7B9E89",  # 绿灰
            "3": "A4A4A4",  # 灰色
            "4": "C4A77D",  # 金色
            "5": "A47B7B",  # 暖红
            "6": "7B7BA4",  # 紫灰
            "7": "7BA47B",  # 绿色
            "8": "A4907B",  # 棕色
        }
        
        chapter_id = shot_id.split("-")[0]
        color = chapter_colors.get(chapter_id, "666666")
        
        # 使用placeholder.com服务
        return f"https://via.placeholder.com/{self.config.width}x{self.config.height}/{color}/ffffff?text=Shot+{shot_id}"
    
    def _generate_real(self, shot_id: str, prompt: str, reference_image: str = None) -> ImageResult:
        """调用真实API生成图像"""
        try:
            # 增强prompt
            enhanced_prompt = self._enhance_prompt(prompt)
            
            # 调用Coze工作流
            result = self.client.generate_image(
                prompt=enhanced_prompt,
                reference_image=reference_image,
                style="cinematic",
                aspect_ratio="16:9"
            )
            
            # 解析结果
            image_url = result.get("image_url", "")
            
            return ImageResult(
                shot_id=shot_id,
                image_url=image_url,
                image_path="",  # 后续下载
                status=GenerationStatus.COMPLETED if image_url else GenerationStatus.FAILED,
                prompt=enhanced_prompt,
                model=self.config.model.value,
                cost=self._calculate_cost(),
            )
            
        except CozeAPIError as e:
            logger.error(f"Coze API error: {e}")
            raise
    
    def _enhance_prompt(self, prompt: str) -> str:
        """增强提示词"""
        # 添加风格关键词
        style_suffix = ", cinematic lighting, documentary style, professional photography, 4K, high detail"
        
        # 添加负面提示词（如果支持）
        # negative_prompt = "text, watermark, logo, blurry, distorted"
        
        if not prompt.endswith(style_suffix):
            prompt = prompt.rstrip(",. ") + style_suffix
        
        return prompt
    
    def _calculate_cost(self) -> float:
        """计算成本"""
        from config import COST_ESTIMATES
        return COST_ESTIMATES["image"].get(self.config.model, 0.05)
    
    def _save_result(self, result: ImageResult):
        """保存结果到磁盘"""
        if self.mode == GenerationMode.MOCK:
            # Mock模式：创建元数据文件
            metadata = {
                "shot_id": result.shot_id,
                "image_url": result.image_url,
                "prompt": result.prompt,
                "model": result.model,
                "generated_at": datetime.now().isoformat(),
            }
            metadata_path = self.output_dir / f"{result.shot_id}_metadata.json"
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
        else:
            # 真实模式：下载图像
            self._download_image(result.image_url, result.image_path)
    
    def _download_image(self, url: str, path: str):
        """下载图像"""
        import requests
        try:
            response = requests.get(url, timeout=60)
            response.raise_for_status()
            with open(path, 'wb') as f:
                f.write(response.content)
            logger.info(f"Image saved to {path}")
        except Exception as e:
            logger.error(f"Failed to download image: {e}")
    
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
        }


class MockImageGenerator(ImageGenerator):
    """
    纯Mock图像生成器
    用于完全离线测试
    """
    
    def __init__(self, output_dir: str = "./output/images"):
        super().__init__(mode="mock", output_dir=output_dir)
    
    def generate(self, shot_id: str, prompt: str, **kwargs) -> ImageResult:
        """生成Mock图像"""
        return self._generate_mock(shot_id, prompt)


if __name__ == "__main__":
    # 测试代码
    from models import Shot
    
    # 创建测试镜头
    test_shots = [
        Shot(
            shot_id="1-01",
            chapter_id=1,
            chapter_name="童年时光",
            duration=5,
            image_prompt="1966年中国山东农村冬季全景，大雪覆盖的村庄，低矮的土坯房错落分布",
            video_prompt="航拍镜头缓缓下降",
            narration="那一年的冬天，雪下得很大。"
        ),
        Shot(
            shot_id="1-02",
            chapter_id=1,
            chapter_name="童年时光",
            duration=5,
            image_prompt="1960年代中国农村土坯房室内，昏暗的煤油灯光，火炕上躺着婴儿",
            video_prompt="室内固定镜头",
            narration="在村子里，一个男孩来到了这个世界。"
        ),
    ]
    
    # 测试Mock生成
    print("=" * 50)
    print("测试Mock图像生成")
    print("=" * 50)
    
    generator = ImageGenerator(mode="mock")
    
    def progress_callback(current, total, result):
        print(f"Progress: {current}/{total} - {result.shot_id} - {result.status.value}")
    
    results = generator.generate_batch(test_shots, progress_callback)
    
    print("\n统计信息:")
    print(json.dumps(generator.get_stats(), indent=2, ensure_ascii=False))
    
    print("\n生成结果:")
    for r in results:
        print(f"  {r.shot_id}: {r.image_url[:60]}...")

