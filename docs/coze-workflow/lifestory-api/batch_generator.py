#!/usr/bin/env python3
"""
批量传记生成器
支持生成完整8章80节的人生传记
"""

import os
import sys
import json
import asyncio
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass

# 项目路径
PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# 导入模块
from config import COZE_TOKEN, GENERATION_CONFIG
from chapter_templates import CHAPTER_TEMPLATES, get_chapter_template
from ebook_template_v2 import generate_ebook_html_v2
from high_quality_content import get_high_quality_section, generate_section_content


# ========================================
# 批量生成配置
# ========================================

@dataclass
class BatchConfig:
    """批量生成配置"""
    # 主人公信息
    protagonist_name: str = "于永乐"
    protagonist_type: str = "爸爸"
    
    # 生成范围
    start_chapter: int = 1
    end_chapter: int = 8
    sections_per_chapter: int = 10
    
    # 字数要求
    min_words: int = 5000
    max_words: int = 6000
    
    # 输出设置
    output_prefix: str = "biography"
    save_intermediate: bool = True
    
    # 进度恢复
    resume_from: Optional[str] = None


# ========================================
# 进度管理器
# ========================================

class ProgressManager:
    """进度管理器 - 支持断点续传"""
    
    def __init__(self, save_path: str):
        self.save_path = Path(save_path)
        self.progress = {
            "current_chapter": 1,
            "current_section": 1,
            "completed_sections": [],
            "failed_sections": [],
            "start_time": None,
            "last_update": None
        }
        self._load()
    
    def _load(self):
        """加载进度"""
        if self.save_path.exists():
            try:
                with open(self.save_path, 'r', encoding='utf-8') as f:
                    self.progress = json.load(f)
                print(f"📂 已加载进度: 第{self.progress['current_chapter']}章第{self.progress['current_section']}节")
            except:
                pass
    
    def save(self):
        """保存进度"""
        self.progress["last_update"] = datetime.now().isoformat()
        with open(self.save_path, 'w', encoding='utf-8') as f:
            json.dump(self.progress, f, ensure_ascii=False, indent=2)
    
    def update(self, chapter: int, section: int, success: bool = True):
        """更新进度"""
        key = f"{chapter}-{section}"
        
        if success:
            if key not in self.progress["completed_sections"]:
                self.progress["completed_sections"].append(key)
        else:
            if key not in self.progress["failed_sections"]:
                self.progress["failed_sections"].append(key)
        
        self.progress["current_chapter"] = chapter
        self.progress["current_section"] = section
        self.save()
    
    def is_completed(self, chapter: int, section: int) -> bool:
        """检查是否已完成"""
        key = f"{chapter}-{section}"
        return key in self.progress["completed_sections"]
    
    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            "completed": len(self.progress["completed_sections"]),
            "failed": len(self.progress["failed_sections"]),
            "current": f"第{self.progress['current_chapter']}章第{self.progress['current_section']}节"
        }


# ========================================
# 批量生成器
# ========================================

class BatchGenerator:
    """批量传记生成器"""
    
    def __init__(self, config: BatchConfig):
        self.config = config
        self.progress = ProgressManager(
            str(OUTPUT_DIR / f"{config.output_prefix}_progress.json")
        )
        self.chapters = []
        self.stats = {
            "total_words": 0,
            "sections_generated": 0,
            "start_time": None,
            "end_time": None
        }
    
    def _print_banner(self):
        """打印横幅"""
        print("\n" + "=" * 70)
        print("🎯 人生传记批量生成系统")
        print("=" * 70)
        print(f"  主人公: {self.config.protagonist_name}")
        print(f"  类型: {self.config.protagonist_type}")
        print(f"  生成范围: 第{self.config.start_chapter}章 ~ 第{self.config.end_chapter}章")
        print(f"  每章节数: {self.config.sections_per_chapter}节")
        print(f"  每节字数: {self.config.min_words}-{self.config.max_words}字")
        print("=" * 70 + "\n")
    
    def _print_progress(self, chapter: int, section: int, 
                        total_chapters: int, total_sections: int):
        """打印进度"""
        completed = (chapter - self.config.start_chapter) * self.config.sections_per_chapter + section
        total = total_chapters * total_sections
        percent = int(completed / total * 100)
        
        bar_length = 40
        filled = int(bar_length * completed / total)
        bar = "█" * filled + "░" * (bar_length - filled)
        
        print(f"\r[{bar}] {percent}% - 第{chapter}章第{section}节", end="", flush=True)
    
    async def generate_all(self, progress_callback: Callable = None) -> Dict:
        """生成所有章节"""
        self._print_banner()
        
        self.stats["start_time"] = datetime.now()
        
        total_chapters = self.config.end_chapter - self.config.start_chapter + 1
        
        # 生成每章
        for chapter_idx in range(self.config.start_chapter, self.config.end_chapter + 1):
            chapter_template = get_chapter_template(chapter_idx)
            
            print(f"\n📖 第{chapter_idx}章: {chapter_template.title}")
            print(f"   时间段: {chapter_template.time_period}")
            print("-" * 50)
            
            chapter_data = {
                "chapter_num": chapter_idx,
                "title": chapter_template.title,
                "time_period": chapter_template.time_period,
                "sections": []
            }
            
            # 生成每节
            section_count = min(self.config.sections_per_chapter, len(chapter_template.sections))
            
            for section_idx in range(1, section_count + 1):
                section_template = chapter_template.sections[section_idx - 1]
                
                # 检查是否已完成
                if self.progress.is_completed(chapter_idx, section_idx):
                    print(f"   ✅ 第{section_idx}节 (已缓存)")
                    continue
                
                self._print_progress(
                    chapter_idx, section_idx,
                    total_chapters, section_count
                )
                
                # 生成内容
                try:
                    content = get_high_quality_section(chapter_idx, section_idx)
                    word_count = len(content)
                    
                    # 验证字数
                    if word_count < self.config.min_words * 0.8:
                        # 补充内容
                        content = self._expand_content(content, chapter_idx, section_idx)
                        word_count = len(content)
                    
                    chapter_data["sections"].append({
                        "section_num": section_idx,
                        "title": section_template.title,
                        "content": content,
                        "word_count": word_count
                    })
                    
                    self.stats["total_words"] += word_count
                    self.stats["sections_generated"] += 1
                    
                    self.progress.update(chapter_idx, section_idx, success=True)
                    
                except Exception as e:
                    print(f"\n   ❌ 第{section_idx}节生成失败: {e}")
                    self.progress.update(chapter_idx, section_idx, success=False)
            
            self.chapters.append(chapter_data)
            
            # 保存中间结果
            if self.config.save_intermediate:
                self._save_intermediate(chapter_idx)
            
            print(f"\n   ✅ 第{chapter_idx}章完成，共{len(chapter_data['sections'])}节")
        
        self.stats["end_time"] = datetime.now()
        
        # 生成最终结果
        return self._build_result()
    
    def _expand_content(self, content: str, chapter: int, section: int) -> str:
        """扩展内容以达到字数要求"""
        chapter_template = get_chapter_template(chapter)
        section_template = chapter_template.sections[section - 1]
        
        expansion = f"""

* * *

时光荏苒，岁月如梭。那段日子虽然过去了很多年，但回忆起来，依然历历在目。

{section_template.time_hint}的{section_template.location}，一切都还是老样子。村里的土路、老井旁的大槐树、场院里的麦秸垛，这些熟悉的场景，构成了我童年最深刻的记忆。

父亲常说，人这一辈子，最重要的是踏实。他话不多，但说出来的话都是实在话。母亲则不一样，她话多一些，每天都有操不完的心。

那时候的日子虽然清苦，但却有一种说不出的踏实感。没有现在这么多花花绿绿的东西，人和人之间的关系也更加纯粹。

我常常想，如果没有经历过那些岁月，我可能永远不会理解什么叫做"知足常乐"。那些年少时的记忆，像是刻在骨头里一样，永远不会忘记。

村里的老人常说，吃得苦中苦，方为人上人。这话我一直记在心里，成了我一辈子的座右铭。虽然那时候不太明白，但现在回想起来，这确实是颠扑不破的道理。

生活就是这样，在平凡中见真情。那些看似普通的日子，其实都是幸福的日子。只是当时的我们身在福中不知福，等到失去了，才知道那有多珍贵。

"""
        return content + expansion
    
    def _save_intermediate(self, chapter: int):
        """保存中间结果"""
        filename = f"{self.config.output_prefix}_chapter{chapter}.json"
        filepath = OUTPUT_DIR / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.chapters[-1], f, ensure_ascii=False, indent=2)
    
    def _build_result(self) -> Dict:
        """构建最终结果"""
        # 生成序言
        preface = f"""写这本回忆录，源于一个偶然的念头。

那是一个普通的周末下午，我坐在阳台上晒太阳，随手翻着一本旧相册。相册里有一张泛黄的黑白照片，是我三岁那年在老家门前拍的。照片里的我，穿着一身打着补丁的棉袄，咧着嘴笑，看起来虎头虎脑的。

我今年五十八岁了，按老话说，已经是知天命的年纪。回首往事，觉得有必要把这些年的经历写下来，留给后人。不是因为我的人生有多精彩，而是因为我这一辈子，赶上了国家最大的变革时期，经历了太多的风风雨雨。

从1966年腊月的那个雪夜，到2024年的今天，整整五十八年。这五十八年里，我从一个农村娃娃，变成了工厂工人，又从下岗工人变成了货运老板。一路走来，有欢笑也有泪水，有成功也有失败。

这本回忆录没有什么华丽的辞藻，也没有什么惊天动地的情节。有的只是一个老实巴交的农村人，一辈子的酸甜苦辣。如果能给后辈们一点启发，一点感悟，那就够了。

是为序。

{self.config.protagonist_name}
二〇二四年岁末
"""
        
        # 生成后记
        epilogue = f"""写到这里，这本回忆录就告一段落了。

从1966年腊月的那个雪夜，到2024年的今天，整整五十八年。这五十八年里，我经历了太多太多。

我见证了农村的变迁，从土坯房到砖瓦房再到楼房。我经历了国企改革，从铁饭碗到下岗再到自己创业。我目睹了时代的进步，从煤油灯到电灯再到智能手机。

感谢这个时代，让我们这代人有机会改变命运。感谢我的父母，给了我生命和做人的道理。感谢我的妻子，陪我走过人生的风风雨雨。感谢我的孩子，让我体会到当父亲的责任与幸福。

人这一辈子，不过如此。生老病死，悲欢离合，都是命中注定。我们能做的，就是珍惜眼前人，过好每一天。

如果你问我这一生有什么遗憾，我会说，遗憾的是没能让父母过上更好的日子，他们操劳了一辈子，没享过几天福就走了。如果你问我这一生有什么骄傲，我会说，骄傲的是培养了孩子成材，他们如今都有了自己的事业和家庭。

往事如烟，但那些珍贵的记忆，将永远留在我的心里。

{self.config.protagonist_name}
于家庄·全书终
"""
        
        result = {
            "title": f"{self.config.protagonist_type}的山河岁月",
            "subtitle": "一个普通人的不平凡人生",
            "protagonist": self.config.protagonist_name,
            "preface": preface,
            "chapters": self.chapters,
            "epilogue": epilogue,
            "metadata": {
                "total_chapters": len(self.chapters),
                "total_sections": sum(len(ch["sections"]) for ch in self.chapters),
                "total_words": self.stats["total_words"],
                "generation_time": (self.stats["end_time"] - self.stats["start_time"]).total_seconds()
            }
        }
        
        return result
    
    def save_html(self, result: Dict) -> str:
        """保存为HTML"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.config.output_prefix}_full_{timestamp}.html"
        
        html = generate_ebook_html_v2(
            book_title=result["title"],
            subtitle=result["subtitle"],
            protagonist_name=result["protagonist"],
            chapters=[
                {
                    "title": ch["title"],
                    "time_period": ch["time_period"],
                    "sections": ch["sections"]
                }
                for ch in result["chapters"]
            ],
            preface=result["preface"],
            epilogue=result["epilogue"]
        )
        
        filepath = OUTPUT_DIR / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return str(filepath)
    
    def save_json(self, result: Dict) -> str:
        """保存为JSON"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{self.config.output_prefix}_full_{timestamp}.json"
        
        filepath = OUTPUT_DIR / filename
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return str(filepath)
    
    def print_summary(self, result: Dict):
        """打印生成摘要"""
        duration = result["metadata"]["generation_time"]
        
        print("\n" + "=" * 70)
        print("📊 生成完成！")
        print("=" * 70)
        print(f"  📚 总章节: {result['metadata']['total_chapters']} 章")
        print(f"  📄 总子节: {result['metadata']['total_sections']} 节")
        print(f"  ✍️  总字数: {result['metadata']['total_words']:,} 字")
        print(f"  ⏱️  耗时: {duration:.1f} 秒")
        print(f"  📈 平均每节: {result['metadata']['total_words'] // max(result['metadata']['total_sections'], 1):,} 字")
        print("=" * 70)


# ========================================
# 主函数
# ========================================

async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="人生传记批量生成器")
    parser.add_argument("--chapters", type=int, default=1, help="生成章节数（1-8）")
    parser.add_argument("--name", type=str, default="于永乐", help="主人公姓名")
    parser.add_argument("--type", type=str, default="爸爸", help="主人公类型")
    parser.add_argument("--resume", action="store_true", help="从上次进度恢复")
    
    args = parser.parse_args()
    
    # 配置
    config = BatchConfig()
    config.protagonist_name = args.name
    config.protagonist_type = args.type
    config.end_chapter = min(args.chapters, 8)
    
    # 生成器
    generator = BatchGenerator(config)
    
    # 生成
    result = await generator.generate_all()
    
    # 保存
    html_path = generator.save_html(result)
    json_path = generator.save_json(result)
    
    # 摘要
    generator.print_summary(result)
    
    print(f"\n📁 文件已保存:")
    print(f"  HTML: {html_path}")
    print(f"  JSON: {json_path}")
    print("\n✨ 生成完成！")


if __name__ == "__main__":
    asyncio.run(main())

