"""
分镜脚本生成器
从访谈内容生成完整的视频分镜脚本
"""

import json
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime
from pathlib import Path

from config import (
    GenerationMode,
    StoryboardConfig,
    get_default_config,
    WORKFLOW_IDS,
    BOT_IDS,
)
from coze_client import CozeClient, CozeAPIError
from models import (
    Storyboard,
    Shot,
    Character,
    GenerationStatus,
    parse_coze_storyboard_output,
)
from character_manager import CharacterManager

logger = logging.getLogger(__name__)


# ============ 分镜脚本生成Prompt ============

STORYBOARD_SYSTEM_PROMPT = """你是一位资深的纪录片导演兼分镜师，擅长用影像讲述普通人的人生故事。你将根据访谈内容，为一部3分钟的人生回忆录短片生成完整的分镜头脚本。

## 视频规格
- 总时长：180秒（3分钟）
- 章节数：8个
- 镜头时长：5秒或10秒
- 总镜头数：约28个
- 风格：央视纪录片风格，温情怀旧

## 八章结构
1. 童年/出生 (20s, 3个镜头)
2. 求学 (20s, 3个镜头)
3. 工作/进厂 (20s, 3个镜头)
4. 恋爱/相识 (25s, 4个镜头)
5. 结婚/成家 (20s, 3个镜头)
6. 困难/低谷 (25s, 4个镜头)
7. 奋斗/转机 (25s, 4个镜头)
8. 回顾/感悟 (25s, 4个镜头)

## 输出格式
必须输出纯JSON格式，结构如下：
{
  "video_info": {
    "title": "视频标题",
    "subtitle": "副标题",
    "total_duration": 180,
    "total_chapters": 8,
    "total_shots": 28,
    "style": "温情纪录片"
  },
  "shots": [
    {
      "chapter_id": 1,
      "chapter_name": "章节名称",
      "shot_id": "1-01",
      "duration": 5,
      "image_prompt": "图像生成提示词（80-150字，描述画面主体、环境、光线）",
      "video_prompt": "视频生成提示词（50-100字，描述镜头运动和动态元素）",
      "narration": "旁白文案（5秒镜头15-25字，10秒镜头30-50字）"
    }
  ]
}

## 图像描述要求
- 80-150字，描述画面主体、环境、光线、色调、风格
- 结尾加英文关键词（cinematic, documentary style）
- 禁止：对话、文字、旁白内容、主观评价

## 视频描述要求
- 50-100字，描述镜头运动（推、拉、摇、移、跟、固定、航拍）
- 描述画面中的动态元素
- 5秒镜头1-2个动作，10秒镜头2-3个动作

## 旁白要求
- 5秒镜头：15-25字
- 10秒镜头：30-50字
- 语言朴实有情感，可引用访谈原话
"""


class StoryboardGenerator:
    """
    分镜脚本生成器
    
    使用示例:
        generator = StoryboardGenerator()
        
        storyboard = generator.generate(
            interview_text="访谈内容...",
            protagonist_info={
                "type": "爸妈",
                "father_name": "于永乐",
                "father_age": 58,
                "mother_name": "王红云",
                "mother_age": 58
            }
        )
    """
    
    def __init__(
        self,
        mode: str = "production",
        config: StoryboardConfig = None,
        client: CozeClient = None,
        character_manager: CharacterManager = None,
        output_dir: str = "./output/storyboards"
    ):
        """
        初始化分镜脚本生成器
        
        Args:
            mode: 生成模式
            config: 分镜配置
            client: Coze客户端
            character_manager: 角色管理器
            output_dir: 输出目录
        """
        self.mode = GenerationMode(mode)
        self.config = config or get_default_config(mode).storyboard_config
        self.client = client or CozeClient()
        self.character_manager = character_manager or CharacterManager()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"StoryboardGenerator initialized in {mode} mode")
    
    def generate(
        self,
        interview_text: str,
        protagonist_info: Dict[str, Any],
        custom_prompt: str = None,
        save_to_disk: bool = True
    ) -> Storyboard:
        """
        生成分镜脚本
        
        Args:
            interview_text: 访谈文本
            protagonist_info: 主角信息
            custom_prompt: 自定义提示词（覆盖默认）
            save_to_disk: 是否保存到磁盘
            
        Returns:
            Storyboard对象
        """
        logger.info("Starting storyboard generation...")
        
        # 构建用户消息
        user_message = self._build_user_message(interview_text, protagonist_info)
        
        try:
            if self.mode == GenerationMode.MOCK:
                # Mock模式：返回示例脚本
                storyboard = self._generate_mock(protagonist_info)
            else:
                # 调用Coze API
                storyboard = self._generate_real(user_message, custom_prompt)
            
            # 注册角色
            self._register_characters(storyboard, protagonist_info)
            
            # 保存到磁盘
            if save_to_disk:
                self._save_storyboard(storyboard)
            
            storyboard.status = GenerationStatus.COMPLETED
            logger.info(f"Storyboard generated: {storyboard.title} ({storyboard.total_shots} shots)")
            
            return storyboard
            
        except Exception as e:
            logger.error(f"Storyboard generation failed: {e}")
            raise
    
    def _build_user_message(self, interview_text: str, protagonist_info: Dict) -> str:
        """构建用户消息"""
        parts = []
        
        # 主角信息
        if protagonist_info.get("type") == "爸妈":
            parts.append(f"这是一对夫妻的故事：")
            if protagonist_info.get("father_name"):
                parts.append(f"- 丈夫：{protagonist_info['father_name']}，{protagonist_info.get('father_age', '')}岁")
            if protagonist_info.get("mother_name"):
                parts.append(f"- 妻子：{protagonist_info['mother_name']}，{protagonist_info.get('mother_age', '')}岁")
        else:
            name = protagonist_info.get("name", "主角")
            age = protagonist_info.get("age", "")
            parts.append(f"这是{name}的故事，今年{age}岁。")
        
        parts.append("\n## 访谈内容\n")
        parts.append(interview_text)
        parts.append("\n\n请根据以上访谈内容，生成完整的3分钟视频分镜脚本（JSON格式）。")
        
        return "\n".join(parts)
    
    def _generate_mock(self, protagonist_info: Dict) -> Storyboard:
        """生成Mock分镜脚本"""
        # 使用预定义的示例脚本
        father_name = protagonist_info.get("father_name", "父亲")
        mother_name = protagonist_info.get("mother_name", "母亲")
        
        storyboard = Storyboard(
            id=f"sb_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            title="我们的来时路",
            subtitle=f"{father_name}与{mother_name}的故事",
            total_duration=180,
            total_chapters=8,
            style="温情纪录片，央视风格",
        )
        
        # 生成示例镜头
        mock_shots = self._create_mock_shots(protagonist_info)
        storyboard.shots = mock_shots
        
        return storyboard
    
    def _create_mock_shots(self, protagonist_info: Dict) -> List[Shot]:
        """创建Mock镜头"""
        chapters = [
            (1, "童年时光", 20, 3),
            (2, "求学路", 20, 3),
            (3, "进厂时代", 20, 3),
            (4, "遇见你", 25, 4),
            (5, "成家", 20, 3),
            (6, "风雨同舟", 25, 4),
            (7, "再出发", 25, 4),
            (8, "岁月静好", 25, 4),
        ]
        
        shots = []
        shot_templates = {
            1: [
                ("5", "1960年代中国农村冬季全景，大雪覆盖的村庄，低矮的土坯房错落分布，炊烟袅袅，写实纪录片风格，cinematic", 
                 "航拍镜头缓缓下降，俯瞰雪中村庄",
                 "那一年的冬天，雪下得很大。"),
                ("5", "1960年代农村室内，昏暗煤油灯光，婴儿躺在火炕上，温暖色调，cinematic",
                 "室内固定镜头，煤油灯火焰轻轻摇曳",
                 "在这个普通的村子里，一个孩子来到了人间。"),
                ("10", "1960年代农村院子，几个孩子在玩耍，泥土地面，简陋的木门，纪录片风格",
                 "镜头跟随孩子们奔跑，笑声回荡",
                 "那时候日子虽然苦，但孩子们的笑声从未停止。"),
            ],
            2: [
                ("5", "1970年代农村学校，破旧的教室，木质课桌，学生认真听课，暖黄色调",
                 "镜头从教室窗外缓缓推进",
                 "上学是那个年代最大的奢望。"),
                ("10", "1970年代少年走在田埂上，背着书包，夕阳西下，金色光芒",
                 "跟拍镜头，少年在田间小路前行",
                 "每天来回十几里山路，风雨无阻。"),
                ("5", "1970年代煤油灯下读书的少年，专注的侧脸，柔和光线",
                 "固定镜头，灯光摇曳",
                 "夜里，煤油灯下，是他最安静的时光。"),
            ],
        }
        
        for chapter_id, chapter_name, duration, num_shots in chapters:
            if chapter_id in shot_templates:
                templates = shot_templates[chapter_id]
            else:
                # 生成通用模板
                templates = [
                    ("5", f"1980年代中国城市场景，{chapter_name}相关画面，纪录片风格，cinematic",
                     "镜头缓缓推进，展现时代氛围",
                     f"那段{chapter_name}的日子，历历在目。")
                ] * num_shots
            
            for i, template in enumerate(templates[:num_shots]):
                shot_duration, image_prompt, video_prompt, narration = template
                shot = Shot(
                    shot_id=f"{chapter_id}-{i+1:02d}",
                    chapter_id=chapter_id,
                    chapter_name=chapter_name,
                    duration=int(shot_duration),
                    image_prompt=image_prompt,
                    video_prompt=video_prompt,
                    narration=narration,
                )
                shots.append(shot)
        
        return shots
    
    def _generate_real(self, user_message: str, custom_prompt: str = None) -> Storyboard:
        """调用真实API生成分镜脚本"""
        workflow_id = WORKFLOW_IDS.get("storyboard_generation")
        bot_id = BOT_IDS.get("storyboard_writer")
        
        if workflow_id:
            # 使用工作流
            result = self.client.run_workflow(
                workflow_id=workflow_id,
                parameters={"user_message": user_message}
            )
            output = result.get("output", "{}")
        elif bot_id:
            # 使用Bot对话
            result = self.client.chat_and_wait(
                bot_id=bot_id,
                message=user_message,
                custom_variables={"system_prompt": custom_prompt or STORYBOARD_SYSTEM_PROMPT}
            )
            # 从回复中提取JSON
            messages = result.get("messages", [])
            output = self._extract_json_from_messages(messages)
        else:
            raise CozeAPIError(code=-4, message="未配置分镜生成工作流或Bot")
        
        # 解析输出
        if isinstance(output, str):
            output = json.loads(output)
        
        return parse_coze_storyboard_output(output)
    
    def _extract_json_from_messages(self, messages: List[Dict]) -> str:
        """从消息列表中提取JSON"""
        for msg in messages:
            if msg.get("role") == "assistant":
                content = msg.get("content", "")
                # 尝试提取JSON
                if "{" in content and "}" in content:
                    start = content.find("{")
                    end = content.rfind("}") + 1
                    return content[start:end]
        return "{}"
    
    def _register_characters(self, storyboard: Storyboard, protagonist_info: Dict):
        """注册角色到角色管理器"""
        if protagonist_info.get("type") == "爸妈":
            if protagonist_info.get("father_name"):
                self.character_manager.add_character(
                    character_id="father",
                    name=protagonist_info["father_name"],
                    age=protagonist_info.get("father_age", 0),
                    gender="male"
                )
                storyboard.characters.append(Character(
                    id="father",
                    name=protagonist_info["father_name"],
                    age=protagonist_info.get("father_age", 0),
                    gender="male"
                ))
            
            if protagonist_info.get("mother_name"):
                self.character_manager.add_character(
                    character_id="mother",
                    name=protagonist_info["mother_name"],
                    age=protagonist_info.get("mother_age", 0),
                    gender="female"
                )
                storyboard.characters.append(Character(
                    id="mother",
                    name=protagonist_info["mother_name"],
                    age=protagonist_info.get("mother_age", 0),
                    gender="female"
                ))
    
    def _save_storyboard(self, storyboard: Storyboard):
        """保存分镜脚本到磁盘"""
        filename = f"{storyboard.id}.json"
        filepath = self.output_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(storyboard.to_json())
        
        logger.info(f"Storyboard saved to {filepath}")
    
    def load_storyboard(self, storyboard_id: str) -> Optional[Storyboard]:
        """加载分镜脚本"""
        filepath = self.output_dir / f"{storyboard_id}.json"
        
        if not filepath.exists():
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return Storyboard.from_json(f.read())
    
    def enhance_prompts_with_characters(self, storyboard: Storyboard) -> Storyboard:
        """使用角色信息增强分镜提示词"""
        for shot in storyboard.shots:
            # 确定场景年代
            era = self._detect_era_from_prompt(shot.image_prompt)
            
            # 确定场景中角色的年龄
            scene_age = self._estimate_scene_age(shot.chapter_id, storyboard.characters)
            
            # 增强图像prompt
            shot.image_prompt = self.character_manager.enhance_prompt(
                original_prompt=shot.image_prompt,
                character_ids=["father", "mother"],
                scene_age=scene_age,
                era=era
            )
        
        return storyboard
    
    def _detect_era_from_prompt(self, prompt: str) -> str:
        """从prompt中检测年代"""
        era_keywords = {
            "1960": "1960s",
            "1970": "1970s",
            "1980": "1980s",
            "1990": "1990s",
            "2000": "2000s",
            "2010": "2010s",
            "2020": "2020s",
        }
        
        for keyword, era in era_keywords.items():
            if keyword in prompt:
                return era
        
        return ""
    
    def _estimate_scene_age(self, chapter_id: int, characters: List[Character]) -> int:
        """估算场景中角色的年龄"""
        if not characters:
            return 0
        
        # 假设主角当前年龄
        current_age = characters[0].age if characters else 58
        
        # 根据章节估算年龄
        age_estimates = {
            1: 5,    # 童年
            2: 15,   # 求学
            3: 20,   # 工作
            4: 22,   # 恋爱
            5: 25,   # 成家
            6: 35,   # 困难
            7: 45,   # 奋斗
            8: current_age,  # 回望
        }
        
        return age_estimates.get(chapter_id, 30)


if __name__ == "__main__":
    # 测试代码
    print("=" * 50)
    print("测试分镜脚本生成")
    print("=" * 50)
    
    # 创建生成器（Mock模式）
    generator = StoryboardGenerator(mode="mock")
    
    # 测试生成
    storyboard = generator.generate(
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
    
    print(f"\n生成的分镜脚本:")
    print(f"标题: {storyboard.title}")
    print(f"副标题: {storyboard.subtitle}")
    print(f"总时长: {storyboard.actual_duration}秒")
    print(f"总镜头数: {storyboard.total_shots}")
    
    print(f"\n前5个镜头:")
    for shot in storyboard.shots[:5]:
        print(f"\n  [{shot.shot_id}] {shot.chapter_name} ({shot.duration}s)")
        print(f"  图像: {shot.image_prompt[:60]}...")
        print(f"  旁白: {shot.narration}")

