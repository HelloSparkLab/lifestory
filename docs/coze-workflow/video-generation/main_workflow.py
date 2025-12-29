"""
视频生成主工作流
整合所有组件，提供完整的视频生成流程

包含：
- 分镜脚本生成
- 图像生成
- 视频生成
- 音频生成（TTS旁白）
- 字幕生成
- 视频合成（剪映草稿导出）
"""

import json
import logging
import time
from typing import Optional, Dict, Any, List, Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from config import (
    GenerationMode,
    WorkflowConfig,
    get_default_config,
    estimate_cost,
)
from coze_client import CozeClient
from models import (
    Storyboard,
    Shot,
    GenerationStatus,
    WorkflowResult,
    GenerationTask,
)
from character_manager import CharacterManager
from storyboard_generator import StoryboardGenerator
from image_generator import ImageGenerator, ImageResult
from video_generator import VideoGenerator, VideoResult, VideoSynthesizer
from audio_generator import AudioGenerator, AudioResult, extend_shot_with_audio
from subtitle_generator import SubtitleGenerator, Subtitle, SubtitleFormat
from video_composer import VideoComposer, JianyingDraft

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class WorkflowProgress:
    """工作流进度"""
    # 阶段: initialized, storyboard, images, audio, videos, subtitles, synthesis, completed
    phase: str = "initialized"
    phase_progress: float = 0.0
    total_progress: float = 0.0
    current_task: str = ""
    message: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "phase_progress": self.phase_progress,
            "total_progress": self.total_progress,
            "current_task": self.current_task,
            "message": self.message,
        }


class VideoWorkflow:
    """
    视频生成主工作流
    
    整合分镜脚本生成、图像生成、视频生成、视频合成的完整流程
    
    使用示例:
        workflow = VideoWorkflow(mode="mock")
        
        # 设置参考图像
        workflow.set_reference_image("father", "path/to/photo.jpg")
        
        # 运行完整流程
        result = workflow.run(
            interview_text="访谈内容...",
            protagonist_info={
                "type": "爸妈",
                "father_name": "于永乐",
                "father_age": 58,
            }
        )
        
        # 获取进度
        print(workflow.get_progress())
    """
    
    def __init__(
        self,
        mode: str = "mock",
        config: WorkflowConfig = None,
        output_dir: str = "./output"
    ):
        """
        初始化工作流
        
        Args:
            mode: 生成模式 (mock/preview/production)
            config: 工作流配置
            output_dir: 输出目录
        """
        self.mode = GenerationMode(mode)
        self.config = config or get_default_config(mode)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 初始化组件
        self.client = CozeClient()
        self.character_manager = CharacterManager(
            storage_dir=str(self.output_dir / "characters")
        )
        self.storyboard_generator = StoryboardGenerator(
            mode=mode,
            client=self.client,
            character_manager=self.character_manager,
            output_dir=str(self.output_dir / "storyboards")
        )
        self.image_generator = ImageGenerator(
            mode=mode,
            client=self.client,
            output_dir=str(self.output_dir / "images")
        )
        self.video_generator = VideoGenerator(
            mode=mode,
            client=self.client,
            output_dir=str(self.output_dir / "videos")
        )
        self.audio_generator = AudioGenerator(
            mode=mode,
            client=self.client,
            output_dir=str(self.output_dir / "audio")
        )
        self.subtitle_generator = SubtitleGenerator(
            output_dir=str(self.output_dir / "subtitles")
        )
        self.video_composer = VideoComposer(
            output_dir=str(self.output_dir / "compose")
        )
        self.video_synthesizer = VideoSynthesizer(
            output_dir=str(self.output_dir / "final")
        )
        
        # 进度和结果
        self.progress = WorkflowProgress()
        self.result: Optional[WorkflowResult] = None
        
        # 生成结果存储
        self.image_results: List[ImageResult] = []
        self.audio_results: List[AudioResult] = []
        self.video_results: List[VideoResult] = []
        self.subtitle: Optional[Subtitle] = None
        
        # 回调函数
        self.progress_callback: Optional[Callable[[WorkflowProgress], None]] = None
        
        logger.info(f"VideoWorkflow initialized in {mode} mode")
    
    def set_reference_image(self, character_id: str, image_path: str):
        """
        设置角色参考图像
        
        Args:
            character_id: 角色ID (如 "father", "mother")
            image_path: 图像路径或URL
        """
        self.image_generator.set_reference_image(character_id, image_path)
        logger.info(f"Set reference image for {character_id}")
    
    def set_progress_callback(self, callback: Callable[[WorkflowProgress], None]):
        """设置进度回调函数"""
        self.progress_callback = callback
    
    def run(
        self,
        interview_text: str,
        protagonist_info: Dict[str, Any],
        skip_images: bool = False,
        skip_audio: bool = False,
        skip_videos: bool = False,
        skip_subtitles: bool = False,
        skip_synthesis: bool = False,
        storyboard: Storyboard = None,
        voice_id: str = None,
        export_jianying: bool = True
    ) -> WorkflowResult:
        """
        运行完整的视频生成工作流
        
        Args:
            interview_text: 访谈文本
            protagonist_info: 主角信息
            skip_images: 跳过图像生成
            skip_audio: 跳过音频生成
            skip_videos: 跳过视频生成
            skip_subtitles: 跳过字幕生成
            skip_synthesis: 跳过视频合成
            storyboard: 预定义的分镜脚本（跳过生成）
            voice_id: TTS音色ID
            export_jianying: 是否导出剪映草稿
            
        Returns:
            WorkflowResult对象
        """
        workflow_id = f"wf_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.result = WorkflowResult(workflow_id=workflow_id)
        
        logger.info(f"Starting workflow {workflow_id}")
        self._update_progress("initialized", 0, "工作流初始化")
        
        try:
            # 阶段1: 生成分镜脚本
            if storyboard:
                self.result.storyboard = storyboard
                logger.info("Using provided storyboard")
            else:
                self._update_progress("storyboard", 0, "生成分镜脚本...")
                self.result.storyboard = self.storyboard_generator.generate(
                    interview_text=interview_text,
                    protagonist_info=protagonist_info
                )
                self._update_progress("storyboard", 100, "分镜脚本生成完成")
            
            # 增强prompt
            self.result.storyboard = self.storyboard_generator.enhance_prompts_with_characters(
                self.result.storyboard
            )
            
            # 扩展Shot以支持音频
            for shot in self.result.storyboard.shots:
                extend_shot_with_audio(shot)
            
            # 设置统计
            self.result.total_images = len(self.result.storyboard.shots)
            self.result.total_videos = len(self.result.storyboard.shots)
            
            # 阶段2: 生成图像
            if not skip_images:
                self._update_progress("images", 0, "开始生成图像...")
                self.image_results = self._generate_images(self.result.storyboard.shots)
                self.result.completed_images = sum(
                    1 for r in self.image_results if r.status == GenerationStatus.COMPLETED
                )
            
            # 阶段3: 生成音频（TTS旁白）
            if not skip_audio:
                self._update_progress("audio", 0, "开始生成旁白音频...")
                self.audio_results = self._generate_audio(self.result.storyboard.shots, voice_id)
            
            # 阶段4: 生成视频
            if not skip_videos and not skip_images:
                self._update_progress("videos", 0, "开始生成视频...")
                self.video_results = self._generate_videos(self.result.storyboard.shots)
                self.result.completed_videos = sum(
                    1 for r in self.video_results if r.status == GenerationStatus.COMPLETED
                )
            
            # 阶段5: 生成字幕
            if not skip_subtitles:
                self._update_progress("subtitles", 0, "生成字幕...")
                self.subtitle = self._generate_subtitles(self.result.storyboard)
                self._update_progress("subtitles", 100, "字幕生成完成")
            
            # 阶段6: 合成视频/导出草稿
            if not skip_synthesis:
                self._update_progress("synthesis", 0, "准备视频合成...")
                self._compose_video(export_jianying)
                self._update_progress("synthesis", 100, "视频合成配置完成")
            
            # 完成
            self.result.status = GenerationStatus.COMPLETED
            self.result.completed_at = datetime.now().isoformat()
            self._update_progress("completed", 100, "工作流完成")
            
            # 计算成本
            self._calculate_total_cost()
            
            # 保存结果
            self._save_result()
            
            logger.info(f"Workflow {workflow_id} completed successfully")
            
        except Exception as e:
            logger.error(f"Workflow failed: {e}")
            self.result.status = GenerationStatus.FAILED
            self.result.errors.append(str(e))
            raise
        
        return self.result
    
    def run_storyboard_only(
        self,
        interview_text: str,
        protagonist_info: Dict[str, Any]
    ) -> Storyboard:
        """仅运行分镜脚本生成"""
        return self.storyboard_generator.generate(
            interview_text=interview_text,
            protagonist_info=protagonist_info
        )
    
    def run_images_only(self, storyboard: Storyboard) -> List[ImageResult]:
        """仅运行图像生成"""
        return self._generate_images(storyboard.shots)
    
    def run_videos_only(self, storyboard: Storyboard) -> List[VideoResult]:
        """仅运行视频生成（镜头需要已有图像）"""
        return self._generate_videos(storyboard.shots)
    
    def run_audio_only(self, storyboard: Storyboard, voice_id: str = None) -> List[AudioResult]:
        """仅运行音频生成"""
        for shot in storyboard.shots:
            extend_shot_with_audio(shot)
        return self._generate_audio(storyboard.shots, voice_id)
    
    def run_subtitles_only(self, storyboard: Storyboard) -> Subtitle:
        """仅运行字幕生成"""
        return self._generate_subtitles(storyboard)
    
    def _generate_images(self, shots: List[Shot]) -> List[ImageResult]:
        """生成所有镜头的图像"""
        def progress_callback(current: int, total: int, result: ImageResult):
            progress = current / total * 100
            self._update_progress(
                "images", 
                progress, 
                f"生成图像 {current}/{total}: {result.shot_id}"
            )
        
        return self.image_generator.generate_batch(shots, progress_callback)
    
    def _generate_audio(self, shots: List[Shot], voice_id: str = None) -> List[AudioResult]:
        """生成所有镜头的旁白音频"""
        def progress_callback(current: int, total: int, result: AudioResult):
            progress = current / total * 100
            self._update_progress(
                "audio",
                progress,
                f"生成音频 {current}/{total}: {result.shot_id} ({result.duration:.1f}s)"
            )
        
        return self.audio_generator.generate_batch(shots, voice_id, progress_callback)
    
    def _generate_videos(self, shots: List[Shot]) -> List[VideoResult]:
        """生成所有镜头的视频"""
        def progress_callback(current: int, total: int, result: VideoResult):
            progress = current / total * 100
            self._update_progress(
                "videos",
                progress,
                f"生成视频 {current}/{total}: {result.shot_id}"
            )
        
        return self.video_generator.generate_batch(shots, progress_callback)
    
    def _generate_subtitles(self, storyboard: Storyboard) -> Subtitle:
        """生成字幕"""
        subtitle = self.subtitle_generator.generate_from_storyboard(storyboard)
        
        # 保存多种格式
        self.subtitle_generator.save_subtitle(
            subtitle,
            f"{self.result.workflow_id}_subtitle",
            formats=[SubtitleFormat.SRT, SubtitleFormat.ASS, SubtitleFormat.JSON]
        )
        
        return subtitle
    
    def _compose_video(self, export_jianying: bool = True):
        """合成视频/导出草稿"""
        # 准备数据
        images_data = [r.to_dict() for r in self.image_results] if self.image_results else []
        videos_data = [r.to_dict() for r in self.video_results] if self.video_results else []
        audios_data = [r.to_dict() for r in self.audio_results] if self.audio_results else []
        
        # 生成合成配置
        config = self.video_composer.generate_composition_config(
            storyboard=self.result.storyboard,
            images=images_data,
            videos=videos_data,
            audios=audios_data,
            subtitle=self.subtitle
        )
        
        # 导出剪映草稿
        if export_jianying:
            draft = self.video_composer.create_draft_from_storyboard(
                storyboard=self.result.storyboard,
                images=images_data,
                videos=videos_data,
                audios=audios_data,
                subtitle=self.subtitle,
                use_videos=bool(self.video_results)
            )
            
            self.video_composer.export_jianying_draft(
                draft,
                f"{self.result.workflow_id}_jianying"
            )
        
        # 生成FFmpeg脚本
        subtitle_path = str(self.output_dir / "subtitles" / f"{self.result.workflow_id}_subtitle.srt")
        self.video_composer.generate_ffmpeg_script(
            storyboard=self.result.storyboard,
            images=images_data,
            videos=videos_data,
            audios=audios_data,
            subtitle_file=subtitle_path,
            output_file=f"{self.result.workflow_id}_final.mp4"
        )
        
        logger.info("Video composition config generated")
    
    def _synthesize_video(self, video_results: List[VideoResult]):
        """合成最终视频（旧方法，保留兼容）"""
        output_path = self.video_synthesizer.synthesize(
            video_results=video_results,
            output_filename=f"{self.result.workflow_id}_final.mp4"
        )
        logger.info(f"Final video config saved: {output_path}")
    
    def _update_progress(self, phase: str, phase_progress: float, message: str):
        """更新进度"""
        # 计算总进度（包含所有阶段）
        phase_weights = {
            "initialized": 0,
            "storyboard": 5,
            "images": 25,
            "audio": 15,
            "videos": 30,
            "subtitles": 5,
            "synthesis": 10,
            "completed": 10,
        }
        
        phases = list(phase_weights.keys())
        if phase not in phases:
            phase = "initialized"
        current_phase_index = phases.index(phase)
        
        # 累计之前阶段的进度
        total_progress = sum(
            phase_weights[p] for p in phases[:current_phase_index]
        )
        # 加上当前阶段的进度
        total_progress += phase_weights[phase] * (phase_progress / 100)
        
        self.progress = WorkflowProgress(
            phase=phase,
            phase_progress=phase_progress,
            total_progress=total_progress,
            current_task=message,
            message=message,
        )
        
        logger.info(f"[{phase}] {phase_progress:.1f}% - {message}")
        
        if self.progress_callback:
            self.progress_callback(self.progress)
    
    def _calculate_total_cost(self):
        """计算总成本"""
        if self.mode == GenerationMode.MOCK:
            self.result.total_cost = 0.0
            return
        
        cost = estimate_cost(
            num_images=self.result.completed_images,
            num_videos=self.result.completed_videos,
            image_model=self.config.image_config.model,
            video_model=self.config.video_config.model,
        )
        self.result.total_cost = cost["total_cost"]
    
    def _save_result(self):
        """保存工作流结果"""
        result_path = self.output_dir / f"{self.result.workflow_id}_result.json"
        
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(self.result.to_dict(), f, ensure_ascii=False, indent=2)
        
        logger.info(f"Result saved to {result_path}")
    
    def get_progress(self) -> WorkflowProgress:
        """获取当前进度"""
        return self.progress
    
    def get_result(self) -> Optional[WorkflowResult]:
        """获取工作流结果"""
        return self.result
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "mode": self.mode.value,
            "workflow_id": self.result.workflow_id if self.result else None,
            "status": self.result.status.value if self.result else None,
            "progress": self.progress.to_dict(),
            "image_stats": self.image_generator.get_stats(),
            "video_stats": self.video_generator.get_stats(),
            "estimated_cost": self.result.total_cost if self.result else 0,
        }


def estimate_workflow_cost(
    num_shots: int = 28,
    mode: str = "production"
) -> Dict[str, Any]:
    """
    预估工作流成本
    
    Args:
        num_shots: 镜头数量
        mode: 生成模式
        
    Returns:
        成本明细
    """
    if mode == "mock":
        return {"total_cost": 0, "currency": "USD", "note": "Mock模式无成本"}
    
    config = get_default_config(mode)
    
    return estimate_cost(
        num_images=num_shots,
        num_videos=num_shots,
        image_model=config.image_config.model,
        video_model=config.video_config.model,
    )


# ============ 便捷函数 ============

def create_workflow(mode: str = "mock") -> VideoWorkflow:
    """创建工作流实例"""
    return VideoWorkflow(mode=mode)


def run_quick_test() -> WorkflowResult:
    """运行快速测试"""
    workflow = VideoWorkflow(mode="mock")
    
    return workflow.run(
        interview_text="""
        我是1966年生的，那时候家里穷。
        后来高中毕业进了化肥厂，认识了我老婆。
        虽然经历过下岗，但都扛过来了。
        """,
        protagonist_info={
            "type": "爸妈",
            "father_name": "测试爸爸",
            "father_age": 58,
            "mother_name": "测试妈妈",
            "mother_age": 58,
        },
        skip_videos=True,  # 快速测试只生成图像
        skip_synthesis=True,
    )


if __name__ == "__main__":
    print("=" * 60)
    print("视频生成工作流测试")
    print("=" * 60)
    
    # 预估成本
    print("\n成本预估（28个镜头）：")
    mock_cost = estimate_workflow_cost(28, "mock")
    print(f"  Mock模式: ${mock_cost['total_cost']}")
    
    preview_cost = estimate_workflow_cost(28, "preview")
    print(f"  Preview模式: ${preview_cost['total_cost']}")
    
    prod_cost = estimate_workflow_cost(28, "production")
    print(f"  Production模式: ${prod_cost['total_cost']}")
    
    # 运行测试
    print("\n" + "=" * 60)
    print("运行Mock模式完整测试")
    print("=" * 60)
    
    workflow = VideoWorkflow(mode="mock")
    
    # 设置进度回调
    def on_progress(progress: WorkflowProgress):
        print(f"  [{progress.phase}] {progress.total_progress:.1f}% - {progress.message}")
    
    workflow.set_progress_callback(on_progress)
    
    # 运行工作流
    result = workflow.run(
        interview_text="""
        我是1966年生的，在山东农村。那时候家里穷，但是日子过得还算开心。
        我记得小时候冬天特别冷，经常要走很远的路去上学。
        后来高中毕业就进了化肥厂工作，那时候觉得能进厂是很光荣的事。
        我老婆是在厂里联谊会上认识的，她当时在台上唱歌，唱得可好听了。
        后来我们结婚了，生了孩子，虽然遇到过下岗这样的困难，但都一起扛过来了。
        现在回头看看，这辈子虽然平凡，但很满足。
        """,
        protagonist_info={
            "type": "爸妈",
            "father_name": "于永乐",
            "father_age": 58,
            "mother_name": "王红云",
            "mother_age": 58,
        }
    )
    
    print("\n" + "=" * 60)
    print("工作流结果")
    print("=" * 60)
    print(f"  工作流ID: {result.workflow_id}")
    print(f"  状态: {result.status.value}")
    print(f"  分镜标题: {result.storyboard.title}")
    print(f"  总镜头数: {result.storyboard.total_shots}")
    print(f"  已生成图像: {result.completed_images}/{result.total_images}")
    print(f"  已生成视频: {result.completed_videos}/{result.total_videos}")
    print(f"  预计成本: ${result.total_cost}")
    
    print("\n" + "=" * 60)
    print("详细统计")
    print("=" * 60)
    stats = workflow.get_stats()
    print(json.dumps(stats, indent=2, ensure_ascii=False))

