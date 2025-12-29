"""
视频生成工作流测试套件
"""

import json
import sys
from pathlib import Path

# 确保可以导入本地模块
sys.path.insert(0, str(Path(__file__).parent))

from config import GenerationMode, get_default_config, estimate_cost
from models import Storyboard, Shot, Character, GenerationStatus
from character_manager import CharacterManager, create_father_character, create_mother_character
from storyboard_generator import StoryboardGenerator
from image_generator import ImageGenerator, MockImageGenerator
from video_generator import VideoGenerator, MockVideoGenerator, VideoSynthesizer
from main_workflow import VideoWorkflow, estimate_workflow_cost


def test_config():
    """测试配置模块"""
    print("\n" + "=" * 50)
    print("测试配置模块")
    print("=" * 50)
    
    # 测试不同模式的配置
    for mode in ["mock", "preview", "production"]:
        config = get_default_config(mode)
        print(f"\n{mode}模式配置:")
        print(f"  图像模型: {config.image_config.model.value}")
        print(f"  图像分辨率: {config.image_config.width}x{config.image_config.height}")
        print(f"  视频模型: {config.video_config.model.value}")
        print(f"  视频分辨率: {config.video_config.width}x{config.video_config.height}")
    
    # 测试成本估算
    print("\n成本估算（28张图+28个5秒视频）:")
    cost = estimate_cost(28, 28)
    print(f"  图片: ${cost['image_cost']}")
    print(f"  视频: ${cost['video_cost']}")
    print(f"  总计: ${cost['total_cost']}")
    
    print("\n✓ 配置模块测试通过")


def test_models():
    """测试数据模型"""
    print("\n" + "=" * 50)
    print("测试数据模型")
    print("=" * 50)
    
    # 创建角色
    character = Character(
        id="char_001",
        name="张三",
        age=58,
        gender="male",
        appearance="中等身材，头发花白"
    )
    
    # 创建镜头
    shot = Shot(
        shot_id="1-01",
        chapter_id=1,
        chapter_name="童年时光",
        duration=5,
        image_prompt="1966年中国农村冬季全景",
        video_prompt="航拍镜头缓缓下降",
        narration="那一年的冬天，雪下得很大。"
    )
    
    # 创建分镜脚本
    storyboard = Storyboard(
        id="sb_test_001",
        title="测试分镜",
        subtitle="测试副标题",
        shots=[shot],
        characters=[character]
    )
    
    print(f"创建分镜脚本: {storyboard.title}")
    print(f"  镜头数: {storyboard.total_shots}")
    print(f"  总时长: {storyboard.actual_duration}秒")
    
    # 测试序列化
    json_str = storyboard.to_json()
    loaded = Storyboard.from_json(json_str)
    assert loaded.title == storyboard.title
    assert loaded.total_shots == storyboard.total_shots
    
    print("  序列化/反序列化: ✓")
    print("\n✓ 数据模型测试通过")


def test_character_manager():
    """测试角色管理器"""
    print("\n" + "=" * 50)
    print("测试角色管理器")
    print("=" * 50)
    
    manager = CharacterManager(storage_dir="./output/test_characters")
    
    # 添加角色
    manager.add_character(
        character_id="father",
        name="于永乐",
        age=58,
        gender="male",
        face_description="中国北方中年男性，面容敦厚",
        age_variations={
            "childhood": "圆脸大眼的小男孩",
            "young_adult": "年轻男子，面容英俊",
            "elderly": "头发花白，面容慈祥",
        },
        clothing_styles={
            "1960s": "蓝色中山装",
            "1980s": "工装服",
        }
    )
    
    print(f"添加角色: 于永乐")
    
    # 测试prompt增强
    original = "1986年中国工厂联谊晚会，一个男子坐在观众席"
    enhanced = manager.enhance_prompt(
        original_prompt=original,
        character_id="father",
        scene_age=20,
        era="1980s"
    )
    
    print(f"原始Prompt: {original}")
    print(f"增强Prompt: {enhanced}")
    
    # 测试模板
    father_profile = create_father_character("测试爸爸", 1966)
    print(f"\n使用模板创建角色: {father_profile.name}, {father_profile.age}岁")
    print(f"  童年外观: {father_profile.get_appearance_for_age(8)}")
    print(f"  1980s服装: {father_profile.get_clothing_for_era('1980s')}")
    
    print("\n✓ 角色管理器测试通过")


def test_image_generator():
    """测试图像生成器"""
    print("\n" + "=" * 50)
    print("测试图像生成器")
    print("=" * 50)
    
    generator = MockImageGenerator(output_dir="./output/test_images")
    
    # 测试单张生成
    result = generator.generate(
        shot_id="1-01",
        prompt="1966年中国农村冬季全景，大雪覆盖的村庄"
    )
    
    print(f"生成图像: {result.shot_id}")
    print(f"  状态: {result.status.value}")
    print(f"  URL: {result.image_url[:50]}...")
    
    # 测试批量生成
    shots = [
        Shot(
            shot_id=f"1-{i:02d}",
            chapter_id=1,
            chapter_name="测试",
            duration=5,
            image_prompt=f"测试图像 {i}",
            video_prompt="测试视频",
            narration="测试旁白"
        )
        for i in range(1, 4)
    ]
    
    results = generator.generate_batch(shots)
    print(f"\n批量生成: {len(results)}张图像")
    
    stats = generator.get_stats()
    print(f"  成功率: {stats['success_rate']:.0f}%")
    print(f"  总成本: ${stats['total_cost']}")
    
    print("\n✓ 图像生成器测试通过")


def test_video_generator():
    """测试视频生成器"""
    print("\n" + "=" * 50)
    print("测试视频生成器")
    print("=" * 50)
    
    generator = MockVideoGenerator(output_dir="./output/test_videos")
    
    # 测试单个生成
    result = generator.generate(
        shot_id="1-01",
        image_url="https://example.com/image.png",
        video_prompt="航拍镜头缓缓下降",
        duration=5
    )
    
    print(f"生成视频: {result.shot_id}")
    print(f"  状态: {result.status.value}")
    print(f"  URL: {result.video_url}")
    print(f"  时长: {result.duration}秒")
    
    # 测试批量生成
    shots = [
        Shot(
            shot_id=f"1-{i:02d}",
            chapter_id=1,
            chapter_name="测试",
            duration=5,
            image_prompt="测试",
            video_prompt=f"测试视频动作 {i}",
            narration="测试",
            image_url=f"https://example.com/image_{i}.png"
        )
        for i in range(1, 4)
    ]
    
    results = generator.generate_batch(shots)
    print(f"\n批量生成: {len(results)}个视频")
    
    stats = generator.get_stats()
    print(f"  成功率: {stats['success_rate']:.0f}%")
    print(f"  总视频时长: {stats['total_video_duration']}秒")
    
    print("\n✓ 视频生成器测试通过")


def test_storyboard_generator():
    """测试分镜脚本生成器"""
    print("\n" + "=" * 50)
    print("测试分镜脚本生成器")
    print("=" * 50)
    
    generator = StoryboardGenerator(mode="mock", output_dir="./output/test_storyboards")
    
    storyboard = generator.generate(
        interview_text="""
        我是1966年生的，在山东农村。
        后来高中毕业进了化肥厂，认识了我老婆。
        虽然经历过下岗，但都扛过来了。
        """,
        protagonist_info={
            "type": "爸妈",
            "father_name": "于永乐",
            "father_age": 58,
            "mother_name": "王红云",
            "mother_age": 58,
        }
    )
    
    print(f"生成分镜脚本: {storyboard.title}")
    print(f"  总镜头数: {storyboard.total_shots}")
    print(f"  总时长: {storyboard.actual_duration}秒")
    print(f"  角色数: {len(storyboard.characters)}")
    
    print(f"\n前3个镜头:")
    for shot in storyboard.shots[:3]:
        print(f"  [{shot.shot_id}] {shot.chapter_name} - {shot.narration[:20]}...")
    
    print("\n✓ 分镜脚本生成器测试通过")


def test_full_workflow():
    """测试完整工作流"""
    print("\n" + "=" * 50)
    print("测试完整工作流（Mock模式）")
    print("=" * 50)
    
    workflow = VideoWorkflow(mode="mock", output_dir="./output/test_workflow")
    
    # 设置进度回调
    def on_progress(progress):
        print(f"  [{progress.phase}] {progress.total_progress:.0f}% - {progress.message}")
    
    workflow.set_progress_callback(on_progress)
    
    # 运行工作流
    result = workflow.run(
        interview_text="""
        我是1966年生的，那时候家里穷。
        后来高中毕业进了化肥厂，认识了老婆。
        虽然经历过困难，但都一起扛过来了。
        """,
        protagonist_info={
            "type": "爸妈",
            "father_name": "于永乐",
            "father_age": 58,
            "mother_name": "王红云",
            "mother_age": 58,
        }
    )
    
    print(f"\n工作流完成:")
    print(f"  工作流ID: {result.workflow_id}")
    print(f"  状态: {result.status.value}")
    print(f"  分镜标题: {result.storyboard.title}")
    print(f"  已生成图像: {result.completed_images}/{result.total_images}")
    print(f"  已生成视频: {result.completed_videos}/{result.total_videos}")
    print(f"  总成本: ${result.total_cost}")
    
    print("\n✓ 完整工作流测试通过")


def test_cost_estimation():
    """测试成本估算"""
    print("\n" + "=" * 50)
    print("测试成本估算")
    print("=" * 50)
    
    for mode in ["mock", "preview", "production"]:
        cost = estimate_workflow_cost(28, mode)
        print(f"{mode}模式（28个镜头）: ${cost.get('total_cost', 0)}")
    
    print("\n✓ 成本估算测试通过")


def run_all_tests():
    """运行所有测试"""
    print("=" * 60)
    print("视频生成工作流测试套件")
    print("=" * 60)
    
    tests = [
        ("配置模块", test_config),
        ("数据模型", test_models),
        ("角色管理器", test_character_manager),
        ("图像生成器", test_image_generator),
        ("视频生成器", test_video_generator),
        ("分镜脚本生成器", test_storyboard_generator),
        ("成本估算", test_cost_estimation),
        ("完整工作流", test_full_workflow),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n✗ {name} 测试失败: {e}")
            failed += 1
    
    print("\n" + "=" * 60)
    print(f"测试完成: {passed} 通过, {failed} 失败")
    print("=" * 60)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

