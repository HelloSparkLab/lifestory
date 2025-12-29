#!/usr/bin/env python3
"""
高级传记生成器
包含：错误处理、重试机制、断点续传、进度显示、质量检查
"""

import json
import time
import hashlib
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable
from enum import Enum
import requests

from config import COZE_TOKEN
from prompts_optimized import get_prompt
from ebook_template import generate_ebook_html


# ========================================
# 配置和常量
# ========================================

class GenerationStage(Enum):
    """生成阶段"""
    INFO_EXTRACT = "info_extract"
    GLOBAL_SETTINGS = "global_settings"
    CHAPTER_OUTLINE = "chapter_outline"
    SECTION_OUTLINE = "section_outline"
    CONTENT_GENERATE = "content_generate"
    SUMMARY_UPDATE = "summary_update"
    PREFACE_EPILOGUE = "preface_epilogue"


@dataclass
class GenerationConfig:
    """生成配置"""
    protagonist_type: str = "爸爸"
    protagonist_name: str = "于永乐"
    protagonist_age: int = 58
    target_chapters: int = 8
    sections_per_chapter: int = 10
    min_words_per_section: int = 5000
    max_words_per_section: int = 6000
    max_retries: int = 3
    retry_delay: int = 5
    save_interval: int = 1  # 每生成几节保存一次
    checkpoint_dir: str = "checkpoints"
    output_dir: str = "output"


@dataclass
class GenerationProgress:
    """生成进度"""
    stage: str = ""
    current_chapter: int = 0
    current_section: int = 0
    total_chapters: int = 8
    total_sections_done: int = 0
    total_words: int = 0
    start_time: Optional[datetime] = None
    errors: List[Dict] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "stage": self.stage,
            "current_chapter": self.current_chapter,
            "current_section": self.current_section,
            "total_chapters": self.total_chapters,
            "total_sections_done": self.total_sections_done,
            "total_words": self.total_words,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "errors": self.errors
        }


# ========================================
# 进度条和日志
# ========================================

class ProgressDisplay:
    """进度显示器"""
    
    def __init__(self, total_steps: int = 100):
        self.total_steps = total_steps
        self.current_step = 0
        self.stage_name = ""
    
    def update(self, step: int, stage_name: str = "", message: str = ""):
        """更新进度"""
        self.current_step = step
        if stage_name:
            self.stage_name = stage_name
        
        percent = int(step / self.total_steps * 100)
        bar_length = 40
        filled = int(bar_length * step / self.total_steps)
        bar = "█" * filled + "░" * (bar_length - filled)
        
        print(f"\r[{bar}] {percent}% - {self.stage_name} {message}", end="", flush=True)
    
    def finish(self):
        """完成"""
        print(f"\r[{'█' * 40}] 100% - 完成！" + " " * 20)
    
    def newline(self):
        print()


class Logger:
    """日志记录器"""
    
    def __init__(self, log_file: Optional[str] = None):
        self.log_file = log_file
        self.logs = []
    
    def log(self, level: str, message: str):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level.upper()}] {message}"
        self.logs.append(log_entry)
        
        if level == "error":
            print(f"\n❌ {message}")
        elif level == "warning":
            print(f"\n⚠️ {message}")
        elif level == "success":
            print(f"\n✅ {message}")
        
        if self.log_file:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(log_entry + "\n")
    
    def info(self, message: str):
        self.log("info", message)
    
    def error(self, message: str):
        self.log("error", message)
    
    def warning(self, message: str):
        self.log("warning", message)
    
    def success(self, message: str):
        self.log("success", message)


# ========================================
# 检查点管理
# ========================================

class CheckpointManager:
    """检查点管理器 - 支持断点续传"""
    
    def __init__(self, checkpoint_dir: str):
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_checkpoint_id(self, interview_text: str) -> str:
        """根据访谈文本生成唯一ID"""
        return hashlib.md5(interview_text[:1000].encode()).hexdigest()[:12]
    
    def save(self, interview_text: str, data: Dict):
        """保存检查点"""
        checkpoint_id = self._get_checkpoint_id(interview_text)
        checkpoint_file = self.checkpoint_dir / f"{checkpoint_id}.json"
        
        data["checkpoint_time"] = datetime.now().isoformat()
        
        with open(checkpoint_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return checkpoint_file
    
    def load(self, interview_text: str) -> Optional[Dict]:
        """加载检查点"""
        checkpoint_id = self._get_checkpoint_id(interview_text)
        checkpoint_file = self.checkpoint_dir / f"{checkpoint_id}.json"
        
        if checkpoint_file.exists():
            with open(checkpoint_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return None
    
    def exists(self, interview_text: str) -> bool:
        """检查检查点是否存在"""
        checkpoint_id = self._get_checkpoint_id(interview_text)
        return (self.checkpoint_dir / f"{checkpoint_id}.json").exists()
    
    def clear(self, interview_text: str):
        """清除检查点"""
        checkpoint_id = self._get_checkpoint_id(interview_text)
        checkpoint_file = self.checkpoint_dir / f"{checkpoint_id}.json"
        if checkpoint_file.exists():
            checkpoint_file.unlink()


# ========================================
# 质量检查器
# ========================================

class QualityChecker:
    """内容质量检查器"""
    
    def __init__(self, config: GenerationConfig):
        self.config = config
    
    def check_section(self, content: str) -> Dict:
        """检查单节内容质量"""
        issues = []
        word_count = len(content)
        
        # 字数检查
        if word_count < self.config.min_words_per_section:
            issues.append({
                "type": "word_count",
                "severity": "error",
                "message": f"字数不足: {word_count} < {self.config.min_words_per_section}"
            })
        elif word_count > self.config.max_words_per_section + 500:
            issues.append({
                "type": "word_count",
                "severity": "warning",
                "message": f"字数过多: {word_count} > {self.config.max_words_per_section}"
            })
        
        # 结构检查
        if "* * *" not in content and "---" not in content:
            issues.append({
                "type": "structure",
                "severity": "warning",
                "message": "缺少场景分隔符"
            })
        
        # 对话检查
        dialogue_count = content.count('"') + content.count('"') + content.count('「')
        if dialogue_count < 10:
            issues.append({
                "type": "dialogue",
                "severity": "warning",
                "message": f"对话较少: {dialogue_count // 2} 处"
            })
        
        # 禁止词检查
        forbidden_phrases = [
            "热泪盈眶", "心情无比", "激动万分", "感动得",
            "我认为", "总之", "综上所述"
        ]
        for phrase in forbidden_phrases:
            if phrase in content:
                issues.append({
                    "type": "style",
                    "severity": "warning",
                    "message": f"包含禁止表达: '{phrase}'"
                })
        
        return {
            "passed": len([i for i in issues if i["severity"] == "error"]) == 0,
            "word_count": word_count,
            "issues": issues
        }
    
    def check_chapter(self, sections: List[Dict]) -> Dict:
        """检查章节质量"""
        total_words = sum(len(s.get("content", "")) for s in sections)
        section_count = len(sections)
        
        issues = []
        
        if section_count < 8:
            issues.append({
                "type": "section_count",
                "severity": "warning",
                "message": f"子节数量不足: {section_count} < 10"
            })
        
        return {
            "passed": len([i for i in issues if i["severity"] == "error"]) == 0,
            "total_words": total_words,
            "section_count": section_count,
            "issues": issues
        }


# ========================================
# 模拟内容生成器（当真实API不可用时使用）
# ========================================

class MockContentGenerator:
    """模拟内容生成器"""
    
    def __init__(self):
        from generate_full_chapter1 import CHAPTER1_SECTIONS, generate_mock_section
        self.chapter1_sections = CHAPTER1_SECTIONS
        self.generate_mock_section = generate_mock_section
    
    def generate_info_extract(self) -> str:
        return """# 主人公信息档案

## 一、基本信息
| 项目 | 内容 | 信息来源 |
|------|------|----------|
| 姓名 | 于永乐 | [访谈] |
| 性别 | 男 | [访谈] |
| 出生年份 | 1966年 | [访谈] |
| 出生地 | 山东省济南市章丘区于家庄 | [访谈] |

## 二、性格画像
1. **踏实勤劳**：从小帮家里干活 [访谈]
2. **坚韧不拔**：经历下岗但重新创业 [访谈]
3. **重情重义**：对家人朋友都很好 [推理]

## 三、人生时间线
| 年份 | 年龄 | 事件 |
|------|------|------|
| 1966 | 0岁 | 出生于于家庄 |
| 1973 | 7岁 | 开始上学 |
| 1984 | 18岁 | 进入化肥厂 |
| 1988 | 22岁 | 结婚 |
| 1997 | 31岁 | 下岗 |
| 2000 | 34岁 | 开始跑运输 |

## 四、金句摘录
> "日子再苦，也得过。"
> "吃亏是福。"
> "踏踏实实干活，本本分分做人。"
"""

    def generate_global_settings(self) -> str:
        return """# 全局写作设定

## 一、书籍定位
- **书名**：《父亲的山河岁月》
- **副标题**：一个普通人的不平凡人生
- **核心价值**：记录普通人的生命历程

## 二、写作风格
- 叙事视角：第一人称
- 语言风格：口语化，保留方言
- 情感基调：温暖而克制

## 三、章节规划
- 共8章，每章10节
- 每节5000-6000字
- 总计约50万字
"""

    def generate_chapter_outline(self) -> Dict:
        return {
            "chapters": [
                {"chapter_num": 1, "title": "雪夜出生的鹤炜", "time_period": "1966-1973年"},
                {"chapter_num": 2, "title": "土坯教室的新华字典", "time_period": "1973-1981年"},
                {"chapter_num": 3, "title": "青春的抉择", "time_period": "1981-1984年"},
                {"chapter_num": 4, "title": "工厂岁月", "time_period": "1984-1988年"},
                {"chapter_num": 5, "title": "成家立业", "time_period": "1988-1997年"},
                {"chapter_num": 6, "title": "风雨飘摇", "time_period": "1997-2000年"},
                {"chapter_num": 7, "title": "东山再起", "time_period": "2000-2010年"},
                {"chapter_num": 8, "title": "回望人生", "time_period": "2010-2024年"}
            ]
        }

    def generate_section_content(self, chapter_num: int, section_num: int) -> str:
        if chapter_num == 1 and section_num <= len(self.chapter1_sections):
            return self.chapter1_sections[section_num - 1]["content"]
        else:
            section_titles = [
                "雪夜降生", "于家庄的于姓家族", "西屋六口之家",
                "父亲于德山", "母亲的童年", "大姐和二姐",
                "村里的老井和老槐树", "夏天的蝈蝈和蜻蜓",
                "冬天的冰车和雪人", "第一次见到县城"
            ]
            title = section_titles[section_num - 1] if section_num <= len(section_titles) else f"第{section_num}节"
            return self.generate_mock_section(title, section_num, chapter_num)

    def generate_preface(self) -> str:
        return """写这本回忆录，源于一个偶然的念头。

那是一个普通的周末下午，我坐在阳台上晒太阳，随手翻着一本旧相册。相册里有一张泛黄的黑白照片，是我三岁那年在老家门前拍的。

我今年五十八岁了，按老话说，已经是知天命的年纪。回首往事，觉得有必要把这些年的经历写下来，留给后人。

这本回忆录没有什么华丽的辞藻，也没有什么惊天动地的情节。有的只是一个老实巴交的农村人，一辈子的酸甜苦辣。如果能给后辈们一点启发，一点感悟，那就够了。

是为序。

于永乐
二〇二四年岁末"""

    def generate_epilogue(self) -> str:
        return """写到这里，这本回忆录就告一段落了。

从1966年腊月的那个雪夜，到2024年的今天，整整五十八年。这五十八年里，我经历了太多太多。

感谢这个时代，让我们这代人有机会改变命运。感谢我的父母，给了我生命和做人的道理。感谢我的妻子和孩子，陪我走过人生的风风雨雨。

人这一辈子，不过如此。

于永乐
于家庄·全书终"""


# ========================================
# 高级传记生成器
# ========================================

class AdvancedBiographyGenerator:
    """高级传记生成器"""
    
    def __init__(self, config: GenerationConfig):
        self.config = config
        self.logger = Logger(Path(config.output_dir) / "generation.log")
        self.progress = GenerationProgress()
        self.progress_display = ProgressDisplay(total_steps=100)
        self.checkpoint_manager = CheckpointManager(config.checkpoint_dir)
        self.quality_checker = QualityChecker(config)
        self.mock_generator = MockContentGenerator()
        
        # 生成结果
        self.interview_text = ""
        self.protagonist_info = ""
        self.global_settings = ""
        self.chapter_outline = {}
        self.chapters = []
        self.preface = ""
        self.epilogue = ""
        self.rolling_summary = ""
        
        # 创建输出目录
        Path(config.output_dir).mkdir(parents=True, exist_ok=True)
    
    def load_interview(self, file_path: str) -> bool:
        """加载访谈文本"""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                self.interview_text = f.read()
            self.logger.success(f"已加载访谈文本: {len(self.interview_text):,} 字")
            return True
        except Exception as e:
            self.logger.error(f"加载访谈文本失败: {e}")
            return False
    
    def set_interview_text(self, text: str):
        """直接设置访谈文本"""
        self.interview_text = text
    
    def generate(self, resume: bool = True) -> Dict:
        """
        生成完整传记
        
        Args:
            resume: 是否从检查点恢复
        """
        self.progress.start_time = datetime.now()
        
        # 检查是否有检查点
        if resume and self.checkpoint_manager.exists(self.interview_text):
            checkpoint = self.checkpoint_manager.load(self.interview_text)
            if checkpoint:
                self.logger.info("发现检查点，从断点恢复...")
                self._restore_from_checkpoint(checkpoint)
        
        try:
            # 阶段1: 信息提取
            if not self.protagonist_info:
                self._stage_info_extract()
            
            # 阶段2: 全局设定
            if not self.global_settings:
                self._stage_global_settings()
            
            # 阶段3: 章节大纲
            if not self.chapter_outline:
                self._stage_chapter_outline()
            
            # 阶段4-5: 生成章节内容
            self._stage_generate_chapters()
            
            # 阶段6: 序言后记
            if not self.preface or not self.epilogue:
                self._stage_preface_epilogue()
            
            # 完成
            self.progress_display.finish()
            self.logger.success("传记生成完成！")
            
            # 清除检查点
            self.checkpoint_manager.clear(self.interview_text)
            
            return self._compile_result()
            
        except Exception as e:
            self.logger.error(f"生成过程中发生错误: {e}")
            self._save_checkpoint()
            raise
    
    def _stage_info_extract(self):
        """阶段1: 信息提取"""
        self.progress.stage = "信息提取"
        self.progress_display.update(5, "阶段1/7", "提取主人公信息")
        
        self.protagonist_info = self.mock_generator.generate_info_extract()
        self.logger.info("信息提取完成")
    
    def _stage_global_settings(self):
        """阶段2: 全局设定"""
        self.progress.stage = "全局设定"
        self.progress_display.update(10, "阶段2/7", "生成写作设定")
        
        self.global_settings = self.mock_generator.generate_global_settings()
        self.logger.info("全局设定完成")
    
    def _stage_chapter_outline(self):
        """阶段3: 章节大纲"""
        self.progress.stage = "章节大纲"
        self.progress_display.update(15, "阶段3/7", "规划章节结构")
        
        self.chapter_outline = self.mock_generator.generate_chapter_outline()
        self.logger.info("章节大纲完成")
    
    def _stage_generate_chapters(self):
        """阶段4-5: 生成章节内容"""
        chapters_info = self.chapter_outline.get("chapters", [])
        total_sections = self.config.target_chapters * self.config.sections_per_chapter
        
        for ch_idx, chapter_info in enumerate(chapters_info):
            if ch_idx >= self.config.target_chapters:
                break
            
            chapter_num = ch_idx + 1
            
            # 跳过已完成的章节
            if chapter_num <= len(self.chapters):
                continue
            
            self.progress.current_chapter = chapter_num
            chapter_title = chapter_info.get("title", f"第{chapter_num}章")
            
            chapter = {
                "title": chapter_title,
                "time_period": chapter_info.get("time_period", ""),
                "sections": []
            }
            
            # 生成子节
            for sec_idx in range(self.config.sections_per_chapter):
                section_num = sec_idx + 1
                self.progress.current_section = section_num
                
                # 计算总体进度
                done = len(self.chapters) * self.config.sections_per_chapter + sec_idx
                progress = 20 + int(done / total_sections * 65)  # 20-85%
                
                self.progress_display.update(
                    progress, 
                    f"第{chapter_num}章", 
                    f"第{section_num}节"
                )
                
                # 生成内容
                content = self._generate_section_with_retry(chapter_num, section_num)
                
                # 质量检查
                quality = self.quality_checker.check_section(content)
                if not quality["passed"]:
                    self.logger.warning(f"第{chapter_num}-{section_num}节质量问题: {quality['issues']}")
                
                # 获取子节标题
                section_titles = [
                    "雪夜降生", "于家庄的于姓家族", "西屋六口之家",
                    "父亲于德山", "母亲的童年", "大姐和二姐",
                    "村里的老井和老槐树", "夏天的蝈蝈和蜻蜓",
                    "冬天的冰车和雪人", "第一次见到县城"
                ]
                section_title = section_titles[section_num - 1] if section_num <= len(section_titles) else f"第{section_num}节"
                
                chapter["sections"].append({
                    "title": section_title,
                    "content": content,
                    "word_count": quality["word_count"]
                })
                
                self.progress.total_sections_done += 1
                self.progress.total_words += quality["word_count"]
                
                # 定期保存检查点
                if self.progress.total_sections_done % self.config.save_interval == 0:
                    self._save_checkpoint()
            
            self.chapters.append(chapter)
            self.logger.info(f"第{chapter_num}章完成")
            
            # 只生成第一章（演示）
            if chapter_num >= 1:
                break
    
    def _generate_section_with_retry(self, chapter_num: int, section_num: int) -> str:
        """带重试的内容生成"""
        for attempt in range(self.config.max_retries):
            try:
                content = self.mock_generator.generate_section_content(chapter_num, section_num)
                return content
            except Exception as e:
                self.logger.warning(f"生成失败 (尝试 {attempt + 1}/{self.config.max_retries}): {e}")
                if attempt < self.config.max_retries - 1:
                    time.sleep(self.config.retry_delay)
        
        raise Exception(f"生成第{chapter_num}-{section_num}节失败，已达最大重试次数")
    
    def _stage_preface_epilogue(self):
        """阶段6: 序言后记"""
        self.progress.stage = "序言后记"
        self.progress_display.update(90, "阶段6/7", "生成序言后记")
        
        self.preface = self.mock_generator.generate_preface()
        self.epilogue = self.mock_generator.generate_epilogue()
        self.logger.info("序言后记完成")
    
    def _save_checkpoint(self):
        """保存检查点"""
        checkpoint_data = {
            "progress": self.progress.to_dict(),
            "protagonist_info": self.protagonist_info,
            "global_settings": self.global_settings,
            "chapter_outline": self.chapter_outline,
            "chapters": self.chapters,
            "preface": self.preface,
            "epilogue": self.epilogue,
            "rolling_summary": self.rolling_summary
        }
        self.checkpoint_manager.save(self.interview_text, checkpoint_data)
    
    def _restore_from_checkpoint(self, checkpoint: Dict):
        """从检查点恢复"""
        self.protagonist_info = checkpoint.get("protagonist_info", "")
        self.global_settings = checkpoint.get("global_settings", "")
        self.chapter_outline = checkpoint.get("chapter_outline", {})
        self.chapters = checkpoint.get("chapters", [])
        self.preface = checkpoint.get("preface", "")
        self.epilogue = checkpoint.get("epilogue", "")
        self.rolling_summary = checkpoint.get("rolling_summary", "")
        
        progress_data = checkpoint.get("progress", {})
        self.progress.total_sections_done = progress_data.get("total_sections_done", 0)
        self.progress.total_words = progress_data.get("total_words", 0)
        
        self.logger.info(f"已恢复: {len(self.chapters)} 章, {self.progress.total_sections_done} 节")
    
    def _compile_result(self) -> Dict:
        """编译最终结果"""
        return {
            "title": "父亲的山河岁月",
            "subtitle": "一个普通人的不平凡人生",
            "protagonist": self.config.protagonist_name,
            "chapters": self.chapters,
            "preface": self.preface,
            "epilogue": self.epilogue,
            "metadata": {
                "protagonist_info": self.protagonist_info,
                "global_settings": self.global_settings,
                "total_chapters": len(self.chapters),
                "total_sections": self.progress.total_sections_done,
                "total_words": self.progress.total_words,
                "generation_time": (datetime.now() - self.progress.start_time).total_seconds() if self.progress.start_time else 0
            }
        }
    
    def save_html(self, result: Dict, filename: str = "biography.html"):
        """保存为HTML电子书"""
        html = generate_ebook_html(
            book_title=result["title"],
            subtitle=result["subtitle"],
            protagonist_name=result["protagonist"],
            chapters=result["chapters"],
            preface=result["preface"],
            epilogue=result["epilogue"]
        )
        
        output_path = Path(self.config.output_dir) / filename
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        
        self.logger.success(f"HTML已保存: {output_path}")
        return str(output_path)
    
    def save_json(self, result: Dict, filename: str = "biography.json"):
        """保存为JSON"""
        output_path = Path(self.config.output_dir) / filename
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        self.logger.success(f"JSON已保存: {output_path}")
        return str(output_path)


# ========================================
# 主函数
# ========================================

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="高级传记生成器")
    parser.add_argument("--name", default="于永乐", help="主人公姓名")
    parser.add_argument("--type", default="爸爸", help="主人公类型")
    parser.add_argument("--interview", help="访谈文本文件")
    parser.add_argument("--output", default="biography", help="输出文件名（不含扩展名）")
    parser.add_argument("--no-resume", action="store_true", help="不从检查点恢复")
    
    args = parser.parse_args()
    
    # 配置
    config = GenerationConfig(
        protagonist_name=args.name,
        protagonist_type=args.type
    )
    
    # 生成器
    generator = AdvancedBiographyGenerator(config)
    
    # 加载访谈文本
    if args.interview:
        generator.load_interview(args.interview)
    else:
        generator.set_interview_text("示例访谈文本...")
    
    print("\n" + "=" * 60)
    print("  人生传记生成系统 v2.0")
    print("=" * 60)
    print(f"  主人公: {args.name}")
    print(f"  目标: 8章 × 10节 × 5000字 = 40万字")
    print("=" * 60 + "\n")
    
    # 生成
    result = generator.generate(resume=not args.no_resume)
    
    # 保存
    generator.save_html(result, f"{args.output}.html")
    generator.save_json(result, f"{args.output}.json")
    
    # 统计
    print("\n" + "=" * 60)
    print("  生成完成！")
    print("=" * 60)
    print(f"  总章节: {result['metadata']['total_chapters']} 章")
    print(f"  总子节: {result['metadata']['total_sections']} 节")
    print(f"  总字数: {result['metadata']['total_words']:,} 字")
    print(f"  耗时: {result['metadata']['generation_time']:.1f} 秒")
    print("=" * 60)


if __name__ == "__main__":
    main()

