"""
角色一致性管理器
确保生成的图像和视频中角色外观保持一致
"""

import os
import json
import hashlib
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import base64

from models import Character

logger = logging.getLogger(__name__)


@dataclass
class CharacterProfile:
    """角色档案"""
    character_id: str
    name: str
    age: int = 0
    gender: str = ""
    
    # 外观描述
    face_description: str = ""  # 面部特征
    body_description: str = ""  # 身材特征
    hair_description: str = ""  # 发型描述
    
    # 年龄段外观变化
    age_variations: Dict[str, str] = field(default_factory=dict)
    # 例如: {"childhood": "圆脸，大眼睛，短发", "adult": "方脸，花白短发"}
    
    # 服装风格
    clothing_styles: Dict[str, str] = field(default_factory=dict)
    # 例如: {"1960s": "蓝色中山装", "1980s": "工装服"}
    
    # 参考图像
    reference_image_path: str = ""
    reference_image_url: str = ""
    reference_image_base64: str = ""
    
    # 生成的一致性锚点
    consistency_seed: int = 0
    style_reference: str = ""
    
    # 元数据
    created_at: str = ""
    updated_at: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()
    
    def get_appearance_for_age(self, age: int) -> str:
        """获取特定年龄的外观描述"""
        if age < 12:
            return self.age_variations.get("childhood", self.face_description)
        elif age < 18:
            return self.age_variations.get("teenage", self.face_description)
        elif age < 35:
            return self.age_variations.get("young_adult", self.face_description)
        elif age < 55:
            return self.age_variations.get("middle_age", self.face_description)
        else:
            return self.age_variations.get("elderly", self.face_description)
    
    def get_clothing_for_era(self, era: str) -> str:
        """获取特定年代的服装描述"""
        return self.clothing_styles.get(era, "")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "character_id": self.character_id,
            "name": self.name,
            "age": self.age,
            "gender": self.gender,
            "face_description": self.face_description,
            "body_description": self.body_description,
            "hair_description": self.hair_description,
            "age_variations": self.age_variations,
            "clothing_styles": self.clothing_styles,
            "reference_image_path": self.reference_image_path,
            "reference_image_url": self.reference_image_url,
            "consistency_seed": self.consistency_seed,
            "style_reference": self.style_reference,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterProfile":
        return cls(
            character_id=data.get("character_id", ""),
            name=data.get("name", ""),
            age=data.get("age", 0),
            gender=data.get("gender", ""),
            face_description=data.get("face_description", ""),
            body_description=data.get("body_description", ""),
            hair_description=data.get("hair_description", ""),
            age_variations=data.get("age_variations", {}),
            clothing_styles=data.get("clothing_styles", {}),
            reference_image_path=data.get("reference_image_path", ""),
            reference_image_url=data.get("reference_image_url", ""),
            consistency_seed=data.get("consistency_seed", 0),
            style_reference=data.get("style_reference", ""),
            created_at=data.get("created_at", ""),
        )


class CharacterManager:
    """
    角色一致性管理器
    
    功能:
    1. 管理多个角色的参考图像和描述
    2. 根据场景需求生成增强的prompt
    3. 维护角色在不同年龄段的外观一致性
    4. 提供角色风格参考
    
    使用示例:
        manager = CharacterManager()
        
        # 添加角色
        manager.add_character(
            character_id="father",
            name="于永乐",
            age=58,
            reference_image="path/to/photo.jpg"
        )
        
        # 增强prompt
        enhanced_prompt = manager.enhance_prompt(
            original_prompt="一个男子站在田野边",
            character_id="father",
            scene_age=30,
            era="1990s"
        )
    """
    
    def __init__(self, storage_dir: str = "./output/characters"):
        """
        初始化角色管理器
        
        Args:
            storage_dir: 角色数据存储目录
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.characters: Dict[str, CharacterProfile] = {}
        
        # 加载已有角色
        self._load_characters()
        
        logger.info(f"CharacterManager initialized with {len(self.characters)} characters")
    
    def add_character(
        self,
        character_id: str,
        name: str,
        age: int = 0,
        gender: str = "",
        reference_image: str = None,
        face_description: str = "",
        body_description: str = "",
        age_variations: Dict[str, str] = None,
        clothing_styles: Dict[str, str] = None
    ) -> CharacterProfile:
        """
        添加角色
        
        Args:
            character_id: 角色ID
            name: 角色名称
            age: 当前年龄
            gender: 性别
            reference_image: 参考图像路径或URL
            face_description: 面部描述
            body_description: 身材描述
            age_variations: 年龄段外观变化
            clothing_styles: 服装风格
            
        Returns:
            CharacterProfile对象
        """
        # 生成一致性种子
        consistency_seed = int(hashlib.md5(f"{character_id}{name}".encode()).hexdigest()[:8], 16)
        
        profile = CharacterProfile(
            character_id=character_id,
            name=name,
            age=age,
            gender=gender,
            face_description=face_description,
            body_description=body_description,
            age_variations=age_variations or {},
            clothing_styles=clothing_styles or {},
            consistency_seed=consistency_seed,
        )
        
        # 处理参考图像
        if reference_image:
            self._process_reference_image(profile, reference_image)
        
        # 自动生成描述（如果没有提供）
        if not face_description:
            profile.face_description = self._generate_default_description(profile)
        
        self.characters[character_id] = profile
        self._save_character(profile)
        
        logger.info(f"Added character: {name} ({character_id})")
        
        return profile
    
    def get_character(self, character_id: str) -> Optional[CharacterProfile]:
        """获取角色"""
        return self.characters.get(character_id)
    
    def list_characters(self) -> List[CharacterProfile]:
        """列出所有角色"""
        return list(self.characters.values())
    
    def update_character(self, character_id: str, **updates) -> Optional[CharacterProfile]:
        """更新角色信息"""
        profile = self.characters.get(character_id)
        if not profile:
            return None
        
        for key, value in updates.items():
            if hasattr(profile, key):
                setattr(profile, key, value)
        
        profile.updated_at = datetime.now().isoformat()
        self._save_character(profile)
        
        return profile
    
    def delete_character(self, character_id: str) -> bool:
        """删除角色"""
        if character_id in self.characters:
            del self.characters[character_id]
            
            # 删除存储文件
            profile_path = self.storage_dir / f"{character_id}.json"
            if profile_path.exists():
                profile_path.unlink()
            
            logger.info(f"Deleted character: {character_id}")
            return True
        return False
    
    def enhance_prompt(
        self,
        original_prompt: str,
        character_id: str = None,
        character_ids: List[str] = None,
        scene_age: int = None,
        era: str = None,
        include_reference: bool = True
    ) -> str:
        """
        增强图像生成prompt，添加角色一致性描述
        
        Args:
            original_prompt: 原始prompt
            character_id: 单个角色ID
            character_ids: 多个角色ID列表
            scene_age: 场景中角色的年龄
            era: 年代（用于服装）
            include_reference: 是否包含参考图像信息
            
        Returns:
            增强后的prompt
        """
        # 收集所有相关角色
        ids_to_process = []
        if character_id:
            ids_to_process.append(character_id)
        if character_ids:
            ids_to_process.extend(character_ids)
        
        if not ids_to_process:
            return original_prompt
        
        # 构建角色描述
        character_descriptions = []
        
        for char_id in ids_to_process:
            profile = self.characters.get(char_id)
            if not profile:
                continue
            
            desc_parts = []
            
            # 基础描述
            if profile.gender:
                desc_parts.append(f"{profile.gender}")
            
            # 年龄相关外观
            if scene_age:
                age_desc = profile.get_appearance_for_age(scene_age)
                if age_desc:
                    desc_parts.append(age_desc)
            elif profile.face_description:
                desc_parts.append(profile.face_description)
            
            # 身材描述
            if profile.body_description:
                desc_parts.append(profile.body_description)
            
            # 年代服装
            if era:
                clothing = profile.get_clothing_for_era(era)
                if clothing:
                    desc_parts.append(f"穿着{clothing}")
            
            if desc_parts:
                character_descriptions.append(f"{profile.name}（{'，'.join(desc_parts)}）")
        
        # 组合prompt
        if character_descriptions:
            character_str = "；".join(character_descriptions)
            enhanced = f"{original_prompt}，画面中的人物：{character_str}"
        else:
            enhanced = original_prompt
        
        # 添加一致性标记
        if include_reference and ids_to_process:
            first_profile = self.characters.get(ids_to_process[0])
            if first_profile and first_profile.consistency_seed:
                enhanced += f" [seed:{first_profile.consistency_seed}]"
        
        return enhanced
    
    def get_reference_image(self, character_id: str) -> Optional[str]:
        """获取角色参考图像路径或URL"""
        profile = self.characters.get(character_id)
        if not profile:
            return None
        
        if profile.reference_image_url:
            return profile.reference_image_url
        return profile.reference_image_path
    
    def get_style_reference(self, character_id: str) -> Dict[str, Any]:
        """获取角色风格参考信息（用于某些支持风格参考的API）"""
        profile = self.characters.get(character_id)
        if not profile:
            return {}
        
        return {
            "reference_image": self.get_reference_image(character_id),
            "consistency_seed": profile.consistency_seed,
            "style_description": profile.face_description,
        }
    
    def _process_reference_image(self, profile: CharacterProfile, image_path: str):
        """处理参考图像"""
        if image_path.startswith(("http://", "https://")):
            profile.reference_image_url = image_path
        else:
            if os.path.exists(image_path):
                profile.reference_image_path = image_path
                
                # 复制到存储目录
                dest_path = self.storage_dir / f"{profile.character_id}_reference{Path(image_path).suffix}"
                if not dest_path.exists():
                    import shutil
                    shutil.copy(image_path, dest_path)
                    profile.reference_image_path = str(dest_path)
                
                # 生成base64（某些API需要）
                try:
                    with open(image_path, 'rb') as f:
                        profile.reference_image_base64 = base64.b64encode(f.read()).decode()
                except Exception as e:
                    logger.warning(f"Failed to encode reference image: {e}")
    
    def _generate_default_description(self, profile: CharacterProfile) -> str:
        """生成默认描述"""
        parts = []
        
        if profile.gender == "male":
            parts.append("中国中年男性")
        elif profile.gender == "female":
            parts.append("中国中年女性")
        else:
            parts.append("中国人")
        
        if profile.age:
            if profile.age > 50:
                parts.append("头发花白")
            elif profile.age > 35:
                parts.append("面容成熟")
        
        return "，".join(parts) if parts else ""
    
    def _save_character(self, profile: CharacterProfile):
        """保存角色到磁盘"""
        profile_path = self.storage_dir / f"{profile.character_id}.json"
        
        # 不保存base64数据（太大）
        data = profile.to_dict()
        data.pop("reference_image_base64", None)
        
        with open(profile_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _load_characters(self):
        """从磁盘加载角色"""
        for profile_path in self.storage_dir.glob("*.json"):
            try:
                with open(profile_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                profile = CharacterProfile.from_dict(data)
                self.characters[profile.character_id] = profile
            except Exception as e:
                logger.error(f"Failed to load character from {profile_path}: {e}")
    
    def export_all(self) -> Dict[str, Any]:
        """导出所有角色数据"""
        return {
            "characters": [p.to_dict() for p in self.characters.values()],
            "exported_at": datetime.now().isoformat(),
        }
    
    def import_characters(self, data: Dict[str, Any]):
        """导入角色数据"""
        for char_data in data.get("characters", []):
            profile = CharacterProfile.from_dict(char_data)
            self.characters[profile.character_id] = profile
            self._save_character(profile)


# ============ 预设角色模板 ============

def create_father_character(
    name: str,
    birth_year: int,
    reference_image: str = None
) -> CharacterProfile:
    """创建父亲角色模板"""
    current_year = datetime.now().year
    age = current_year - birth_year
    
    return CharacterProfile(
        character_id="father",
        name=name,
        age=age,
        gender="male",
        face_description="中国北方中年男性，面容敦厚，皮肤略黑",
        body_description="身材中等，略显发福",
        age_variations={
            "childhood": "圆脸大眼的小男孩，虎头虎脑",
            "teenage": "瘦高的少年，眉眼清秀",
            "young_adult": "年轻男子，面容英俊，精神饱满",
            "middle_age": "中年男性，面容成熟，眼角有皱纹",
            "elderly": "老年男性，头发花白，面容慈祥",
        },
        clothing_styles={
            "1960s": "蓝色或灰色中山装",
            "1970s": "绿色军装或劳动布衣",
            "1980s": "的确良衬衫，工装裤",
            "1990s": "夹克衫，西裤",
            "2000s": "休闲装",
        },
        reference_image_path=reference_image or "",
    )


def create_mother_character(
    name: str,
    birth_year: int,
    reference_image: str = None
) -> CharacterProfile:
    """创建母亲角色模板"""
    current_year = datetime.now().year
    age = current_year - birth_year
    
    return CharacterProfile(
        character_id="mother",
        name=name,
        age=age,
        gender="female",
        face_description="中国北方中年女性，面容温和，眉眼柔和",
        body_description="身材适中，举止端庄",
        age_variations={
            "childhood": "扎着小辫的女孩，眼睛明亮",
            "teenage": "少女时期，面容清秀，扎着两个辫子",
            "young_adult": "年轻女性，面容姣好，气质温婉",
            "middle_age": "中年女性，面容温和，略显操劳",
            "elderly": "老年女性，头发花白，面容慈祥",
        },
        clothing_styles={
            "1960s": "蓝色或灰色布衣，扎两个辫子",
            "1970s": "碎花布衣，或军绿色上衣",
            "1980s": "红毛衣，或的确良连衣裙",
            "1990s": "针织衫，长裙",
            "2000s": "休闲装",
        },
        reference_image_path=reference_image or "",
    )


if __name__ == "__main__":
    # 测试代码
    print("=" * 50)
    print("测试角色管理器")
    print("=" * 50)
    
    manager = CharacterManager(storage_dir="./output/test_characters")
    
    # 创建测试角色
    father = manager.add_character(
        character_id="father",
        name="于永乐",
        age=58,
        gender="male",
        face_description="中国北方中年男性，面容敦厚，皮肤略黑",
        body_description="身材中等，略显发福",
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
    
    print(f"\n创建角色: {father.name}")
    print(f"一致性种子: {father.consistency_seed}")
    
    # 测试prompt增强
    original_prompt = "1986年中国工厂联谊晚会，一个男子坐在观众席"
    
    enhanced = manager.enhance_prompt(
        original_prompt=original_prompt,
        character_id="father",
        scene_age=20,
        era="1980s"
    )
    
    print(f"\n原始Prompt:")
    print(f"  {original_prompt}")
    print(f"\n增强后Prompt:")
    print(f"  {enhanced}")
    
    # 测试使用模板创建角色
    print("\n" + "=" * 50)
    print("使用模板创建角色")
    print("=" * 50)
    
    mother_profile = create_mother_character(
        name="王红云",
        birth_year=1966
    )
    print(f"母亲角色: {mother_profile.name}, 年龄: {mother_profile.age}")
    print(f"少年时期外观: {mother_profile.get_appearance_for_age(15)}")
    print(f"1980年代服装: {mother_profile.get_clothing_for_era('1980s')}")

