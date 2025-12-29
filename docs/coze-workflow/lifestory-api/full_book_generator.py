#!/usr/bin/env python3
"""
完整8章传记生成器
使用真实 Coze API，支持断点续传
"""

import json
import time
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, field
import httpx

from config import COZE_TOKEN, COZE_API_BASE
from chapter_templates import get_chapter_template, ChapterTemplate

# ========================================
# 配置
# ========================================

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
CHECKPOINT_FILE = OUTPUT_DIR / "generation_checkpoint.json"

# Bot ID 配置
BOT_IDS = {
    "content_generate": "7588147802375979042",
    "summary_update": "7588148687755886635"
}

# 生成配置
CONFIG = {
    "total_chapters": 8,
    "sections_per_chapter": 10,
    "min_words_per_section": 5000,
    "target_words_per_section": 5500,
    "max_words_per_section": 6000
}


# ========================================
# 成本统计
# ========================================

@dataclass
class CostTracker:
    """成本追踪器"""
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    api_calls: int = 0
    start_time: float = field(default_factory=time.time)
    
    # 豆包模型定价 (元/千token)
    INPUT_PRICE = 0.0008
    OUTPUT_PRICE = 0.002
    
    def add_call(self, input_tokens: int, output_tokens: int):
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.api_calls += 1
    
    def get_cost(self) -> float:
        """计算总成本（人民币）"""
        input_cost = (self.total_input_tokens / 1000) * self.INPUT_PRICE
        output_cost = (self.total_output_tokens / 1000) * self.OUTPUT_PRICE
        return input_cost + output_cost
    
    def get_stats(self) -> Dict:
        return {
            "api_calls": self.api_calls,
            "input_tokens": self.total_input_tokens,
            "output_tokens": self.total_output_tokens,
            "total_tokens": self.total_input_tokens + self.total_output_tokens,
            "cost_cny": round(self.get_cost(), 4),
            "duration_seconds": round(time.time() - self.start_time, 1)
        }


# ========================================
# Coze Chat 客户端
# ========================================

class CozeChat:
    """Coze Chat API 客户端"""
    
    def __init__(self, token: str = None):
        self.token = token or COZE_TOKEN
        self.base_url = COZE_API_BASE
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        self.user_id = "biography_user_001"
        self.cost_tracker = CostTracker()
    
    async def chat(self, bot_id: str, message: str, max_retries: int = 3) -> str:
        """发起对话"""
        for attempt in range(max_retries):
            try:
                content = await self._do_chat(bot_id, message)
                if content:
                    return content
            except Exception as e:
                print(f"   ⚠️ 尝试 {attempt + 1}/{max_retries} 失败: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
        
        raise Exception(f"API调用失败，已重试{max_retries}次")
    
    async def _do_chat(self, bot_id: str, message: str) -> str:
        """执行单次对话（流式响应）"""
        async with httpx.AsyncClient(timeout=300) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v3/chat",
                headers=self.headers,
                json={
                    "bot_id": bot_id,
                    "user_id": self.user_id,
                    "stream": True,
                    "auto_save_history": False,
                    "additional_messages": [
                        {
                            "role": "user",
                            "content": message,
                            "content_type": "text"
                        }
                    ]
                }
            ) as response:
                if response.status_code != 200:
                    text = await response.aread()
                    raise Exception(f"HTTP {response.status_code}: {text.decode()[:200]}")
                
                full_content = ""
                current_event = ""
                
                async for line in response.aiter_lines():
                    line = line.strip()
                    if not line:
                        continue
                    
                    if line.startswith("event:"):
                        current_event = line[6:].strip()
                        continue
                    
                    if line.startswith("data:"):
                        try:
                            data_str = line[5:].strip()
                            if data_str == "[DONE]":
                                break
                            
                            data = json.loads(data_str)
                            
                            if current_event == "conversation.message.delta":
                                if data.get("role") == "assistant" and data.get("type") == "answer":
                                    content = data.get("content", "")
                                    full_content += content
                            
                            elif current_event == "conversation.chat.completed":
                                usage = data.get("usage", {})
                                self.cost_tracker.add_call(
                                    usage.get("token_count", usage.get("input_count", 0)),
                                    usage.get("output_count", 0)
                                )
                            
                            elif current_event == "conversation.chat.failed":
                                error = data.get("last_error", {})
                                raise Exception(f"对话失败: {error.get('msg', 'Unknown')}")
                        
                        except json.JSONDecodeError:
                            continue
                
                if not full_content:
                    raise Exception("未获取到回复内容")
                
                return full_content


# ========================================
# 上下文管理器
# ========================================

class ContextManager:
    """上下文管理器"""
    
    def __init__(self):
        self.rolling_summary = ""
        self.previous_content = ""
        self.characters = {}
        self.timeline = []
        self.chapter_summaries = {}
    
    def update_after_section(self, chapter: int, section: int, 
                             content: str, summary: str):
        """更新上下文"""
        self.previous_content = content[-2000:] if len(content) > 2000 else content
        self.rolling_summary = summary
    
    def update_chapter_summary(self, chapter: int, summary: str):
        """更新章节摘要"""
        self.chapter_summaries[chapter] = summary
    
    def get_context_for_section(self, chapter: int, section: int) -> str:
        """获取子节生成的上下文"""
        # 构建之前章节的摘要
        prev_chapters = ""
        for ch in range(1, chapter):
            if ch in self.chapter_summaries:
                prev_chapters += f"\n### 第{ch}章摘要\n{self.chapter_summaries[ch]}\n"
        
        return f"""
## 已有上下文

### 之前章节回顾
{prev_chapters if prev_chapters else "这是第一章"}

### 本章滚动摘要
{self.rolling_summary or "这是本章第一节"}

### 上一节末尾（用于衔接）
{self.previous_content[-800:] if self.previous_content else "这是本章第一节"}
"""
    
    def to_dict(self) -> Dict:
        """导出为字典"""
        return {
            "rolling_summary": self.rolling_summary,
            "previous_content": self.previous_content,
            "characters": self.characters,
            "timeline": self.timeline,
            "chapter_summaries": self.chapter_summaries
        }
    
    def from_dict(self, data: Dict):
        """从字典恢复"""
        self.rolling_summary = data.get("rolling_summary", "")
        self.previous_content = data.get("previous_content", "")
        self.characters = data.get("characters", {})
        self.timeline = data.get("timeline", [])
        self.chapter_summaries = data.get("chapter_summaries", {})


# ========================================
# 检查点管理
# ========================================

class Checkpoint:
    """检查点管理"""
    
    @staticmethod
    def save(chapters: List[Dict], context: ContextManager, 
             current_chapter: int, current_section: int,
             cost_stats: Dict):
        """保存检查点"""
        data = {
            "chapters": chapters,
            "context": context.to_dict(),
            "current_chapter": current_chapter,
            "current_section": current_section,
            "cost_stats": cost_stats,
            "saved_at": datetime.now().isoformat()
        }
        with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"   💾 检查点已保存")
    
    @staticmethod
    def load() -> Optional[Dict]:
        """加载检查点"""
        if not CHECKPOINT_FILE.exists():
            return None
        
        with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    @staticmethod
    def clear():
        """清除检查点"""
        if CHECKPOINT_FILE.exists():
            CHECKPOINT_FILE.unlink()


# ========================================
# 优化的提示词
# ========================================

def build_section_prompt(chapter_num: int, section_num: int,
                          chapter: ChapterTemplate, section,
                          protagonist_info: str, context: str) -> str:
    """构建优化的子节生成提示词"""
    return f"""# 人生传记正文生成任务

## 【极其重要】字数要求
你必须生成至少5000字的正文内容。这是硬性要求，不可违反。
- 最低字数：5000字
- 理想字数：5500字
- 最高字数：6000字

如果你生成的内容不足5000字，将被视为失败。请确保：
1. 每个场景都有详细的环境描写（200-300字）
2. 每段对话都有动作、表情、心理描写
3. 有充分的细节和五感描写
4. 情节发展充实，不要匆匆收尾

## 基本信息
- 书名：《爸爸的山河岁月》
- 章节：第{chapter_num}章《{chapter.title}》
- 子节：第{section_num}节《{section.title}》
- 时间段：{chapter.time_period}

## 子节要求
- 类型：{section.type}
- 时间提示：{section.time_hint}
- 地点：{section.location}
- 人物：{', '.join(section.characters) if section.characters else '主人公及家人'}
- 核心事件：{section.core_event}
- 情感基调：{section.emotional_tone}

## 主人公信息
{protagonist_info}

{context}

## 写作规范

### 叙事风格
- 第一人称叙述（"我"视角）
- 口语化表达，保留山东方言特色
- 情感真挚自然，不刻意煽情
- 细节丰富，有画面感

### 结构安排【必须遵守】
1. **开篇引入**（800-1000字）
   - 场景环境描写
   - 时间背景交代
   - 悬念或氛围铺垫

2. **情节发展**（2000-2500字）
   - 事件具体展开
   - 人物互动对话
   - 细节刻画描写
   - 情感递进变化

3. **高潮/转折**（1000-1500字）
   - 核心事件呈现
   - 情感爆发点
   - 矛盾冲突解决

4. **收尾沉淀**（500-800字）
   - 情感回味
   - 人生感悟
   - 承上启下暗示

### 对话要求
- 对话占比30%-40%
- 对话有方言特色（"咋""俺""嘞"等）
- 每句对话配动作或表情

### 场景分隔
- 用 * * * 分隔不同时空的场景

### 禁止事项
- 不要写标题（如"第X节"）
- 不要在文末写字数统计
- 不要提及"上一节""下一节"

请开始创作（直接输出正文，至少5000字）：
"""


# ========================================
# 完整传记生成器
# ========================================

class FullBookGenerator:
    """完整8章传记生成器"""
    
    def __init__(self):
        self.chat = CozeChat()
        self.context = ContextManager()
        self.chapters = []
        self.protagonist_info = """
姓名：于永乐
出生：1966年腊月二十三，山东章丘于家庄
家庭：父亲于德山（庄稼人），母亲李氏，两个姐姐（大姐、二姐）
性格：朴实、勤劳、有韧性、乐观
经历：农村童年→求学岁月→进城打工→工厂工人→下岗→货运创业
口头禅："人活着就得往前走"
"""
    
    async def generate_full_book(self, resume: bool = True):
        """生成完整8章传记"""
        print("=" * 70)
        print("📚 完整8章人生传记生成器")
        print("   使用 Coze API 真实生成")
        print("=" * 70)
        
        # 检查是否有检查点
        start_chapter = 1
        start_section = 1
        
        if resume:
            checkpoint = Checkpoint.load()
            if checkpoint:
                print(f"\n📂 发现检查点 ({checkpoint['saved_at']})")
                print(f"   已完成: 第{checkpoint['current_chapter']}章第{checkpoint['current_section']}节")
                
                response = input("是否从检查点继续? (y/n): ")
                if response.lower() == 'y':
                    self.chapters = checkpoint['chapters']
                    self.context.from_dict(checkpoint['context'])
                    start_chapter = checkpoint['current_chapter']
                    start_section = checkpoint['current_section'] + 1
                    
                    # 恢复成本统计
                    stats = checkpoint.get('cost_stats', {})
                    self.chat.cost_tracker.total_input_tokens = stats.get('input_tokens', 0)
                    self.chat.cost_tracker.total_output_tokens = stats.get('output_tokens', 0)
                    self.chat.cost_tracker.api_calls = stats.get('api_calls', 0)
                    
                    print(f"   ✅ 从第{start_chapter}章第{start_section}节继续")
        
        try:
            for chapter_num in range(start_chapter, CONFIG["total_chapters"] + 1):
                await self._generate_chapter(chapter_num, 
                    start_section if chapter_num == start_chapter else 1)
                start_section = 1  # 后续章节从第1节开始
            
            # 生成完成
            Checkpoint.clear()
            await self._save_final_output()
            
        except KeyboardInterrupt:
            print("\n\n⚠️ 用户中断，保存检查点...")
            Checkpoint.save(
                self.chapters, self.context,
                chapter_num, section_num,
                self.chat.cost_tracker.get_stats()
            )
            raise
        
        except Exception as e:
            print(f"\n❌ 生成失败: {e}")
            print("保存检查点...")
            raise
    
    async def _generate_chapter(self, chapter_num: int, start_section: int = 1):
        """生成单章"""
        template = get_chapter_template(chapter_num)
        
        print(f"\n{'='*60}")
        print(f"📖 第{chapter_num}章: {template.title}")
        print(f"   时间段: {template.time_period}")
        print(f"{'='*60}")
        
        # 查找或创建章节数据
        chapter_data = None
        for ch in self.chapters:
            if ch['chapter_num'] == chapter_num:
                chapter_data = ch
                break
        
        if not chapter_data:
            chapter_data = {
                "chapter_num": chapter_num,
                "title": template.title,
                "time_period": template.time_period,
                "sections": []
            }
            self.chapters.append(chapter_data)
        
        sections = template.sections[:CONFIG["sections_per_chapter"]]
        
        for i in range(start_section - 1, len(sections)):
            section_num = i + 1
            section_template = sections[i]
            
            print(f"\n📝 第{section_num}节: {section_template.title}")
            
            # 构建上下文
            context = self.context.get_context_for_section(chapter_num, section_num)
            
            # 构建提示词
            prompt = build_section_prompt(
                chapter_num, section_num,
                template, section_template,
                self.protagonist_info, context
            )
            
            # 调用AI生成
            print(f"   🤖 调用 Coze API...")
            start_time = time.time()
            
            content = await self.chat.chat(
                BOT_IDS["content_generate"],
                prompt
            )
            
            duration = time.time() - start_time
            word_count = len(content)
            
            # 质量检查
            quality = "✅" if word_count >= CONFIG["min_words_per_section"] else "⚠️"
            print(f"   {quality} 完成! 字数: {word_count:,}, 耗时: {duration:.1f}s")
            
            # 如果字数不足，尝试扩写
            if word_count < CONFIG["min_words_per_section"]:
                print(f"   📝 字数不足，尝试扩写...")
                content = await self._expand_content(content, section_template)
                word_count = len(content)
                print(f"   ✅ 扩写完成: {word_count:,}字")
            
            # 更新摘要
            print(f"   📋 更新上下文...")
            summary = await self._generate_summary(content)
            self.context.update_after_section(chapter_num, section_num, content, summary)
            
            # 保存节数据
            section_data = {
                "section_num": section_num,
                "title": section_template.title,
                "content": content,
                "word_count": word_count
            }
            
            # 检查是否已存在
            existing = False
            for j, s in enumerate(chapter_data["sections"]):
                if s["section_num"] == section_num:
                    chapter_data["sections"][j] = section_data
                    existing = True
                    break
            
            if not existing:
                chapter_data["sections"].append(section_data)
            
            # 保存检查点
            if section_num % 3 == 0:
                Checkpoint.save(
                    self.chapters, self.context,
                    chapter_num, section_num,
                    self.chat.cost_tracker.get_stats()
                )
        
        # 章节完成，生成章节摘要
        chapter_summary = await self._generate_chapter_summary(chapter_num, chapter_data)
        self.context.update_chapter_summary(chapter_num, chapter_summary)
        
        # 打印章节统计
        total_words = sum(s["word_count"] for s in chapter_data["sections"])
        print(f"\n   📊 第{chapter_num}章完成: {len(chapter_data['sections'])}节, {total_words:,}字")
    
    async def _expand_content(self, content: str, section) -> str:
        """扩写内容"""
        prompt = f"""请扩写以下传记内容，使其达到5500字左右。

要求：
1. 保持原有情节和人物
2. 增加更多细节描写（环境、动作、心理）
3. 扩展对话内容
4. 添加更多场景过渡

原内容：
{content}

请输出扩写后的完整内容：
"""
        expanded = await self.chat.chat(BOT_IDS["content_generate"], prompt)
        return expanded if len(expanded) > len(content) else content
    
    async def _generate_summary(self, content: str) -> str:
        """生成摘要"""
        prompt = f"""为以下传记段落生成简洁摘要（150字以内），用于保持后续内容连贯。

重点提取：
1. 主要事件
2. 关键人物
3. 情感基调
4. 时间线索

内容：
{content[:3000]}

摘要：
"""
        try:
            return await self.chat.chat(BOT_IDS["summary_update"], prompt)
        except:
            return content[:150] + "..."
    
    async def _generate_chapter_summary(self, chapter_num: int, 
                                         chapter_data: Dict) -> str:
        """生成章节摘要"""
        sections_text = "\n".join([
            f"第{s['section_num']}节《{s['title']}》: {s['content'][:200]}..."
            for s in chapter_data["sections"]
        ])
        
        prompt = f"""为第{chapter_num}章生成一个200字的章节摘要。

章节标题：{chapter_data['title']}
时间段：{chapter_data['time_period']}

各节内容概述：
{sections_text}

章节摘要：
"""
        try:
            return await self.chat.chat(BOT_IDS["summary_update"], prompt)
        except:
            return f"第{chapter_num}章完成"
    
    async def _save_final_output(self):
        """保存最终输出"""
        stats = self.chat.cost_tracker.get_stats()
        
        print("\n" + "=" * 60)
        print("📊 生成统计")
        print("=" * 60)
        
        # 统计
        total_sections = sum(len(ch["sections"]) for ch in self.chapters)
        total_words = sum(
            sum(s["word_count"] for s in ch["sections"]) 
            for ch in self.chapters
        )
        
        print(f"   章节: {len(self.chapters)}章 {total_sections}节")
        print(f"   总字数: {total_words:,}字")
        print(f"   API调用: {stats['api_calls']}次")
        print(f"   总Token: {stats['total_tokens']:,}")
        print(f"   总成本: ¥{stats['cost_cny']}")
        print(f"   总耗时: {stats['duration_seconds']}秒")
        
        # 保存JSON
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        json_path = OUTPUT_DIR / f"full_book_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump({
                "book_title": "爸爸的山河岁月",
                "chapters": self.chapters,
                "stats": stats,
                "total_words": total_words,
                "generated_at": timestamp
            }, f, ensure_ascii=False, indent=2)
        
        print(f"\n   📄 JSON: {json_path}")
        
        # 生成HTML
        from real_biography_generator import generate_book_html
        html = generate_book_html(self.chapters, "于永乐", stats)
        
        html_path = OUTPUT_DIR / f"full_book_{timestamp}.html"
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"   📖 HTML: {html_path}")
        print("\n🎉 完整8章传记生成完成！")


# ========================================
# 主函数
# ========================================

async def main():
    generator = FullBookGenerator()
    await generator.generate_full_book(resume=True)


if __name__ == "__main__":
    asyncio.run(main())

