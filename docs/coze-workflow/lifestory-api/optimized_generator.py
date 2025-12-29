#!/usr/bin/env python3
"""
优化版传记生成器 - 解决字数不足问题

主要优化：
1. 强化字数要求的提示词
2. 字数验证和自动续写机制
3. 分段生成策略（确保达标）
4. 更好的质量检查
"""

import json
import time
import asyncio
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
import httpx

from config import COZE_TOKEN, COZE_API_BASE

# ========================================
# 配置
# ========================================

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# 正文生成 Bot ID
CONTENT_BOT_ID = "7588147802375979042"
SUMMARY_BOT_ID = "7588148687755886635"

# 字数配置
MIN_WORDS = 5000  # 最低字数
TARGET_WORDS = 5500  # 目标字数
MAX_WORDS = 6500  # 最高字数


# ========================================
# 强化版提示词
# ========================================

ENHANCED_PROMPT = '''# 重要！字数要求【必须严格遵守】

## ⚠️ 本节最终字数必须在 5000-6000 字之间 ⚠️

这是硬性要求，不达标的内容将被退回重写。请在写作过程中注意控制篇幅：
- 开篇：约 800-1000 字
- 发展：约 2000-2500 字  
- 高潮/转折：约 1000-1500 字
- 收尾：约 500-800 字

---

# 传记正文生成任务

## 基本信息
- 书名：《爸爸的山河岁月》
- 章节：第{chapter_num}章《{chapter_title}》
- 子节：第{section_num}节《{section_title}》
- 时间段：{time_period}

## 子节要求
- 类型：{section_type}
- 时间提示：{time_hint}
- 地点：{location}
- 人物：{characters}
- 核心事件：{core_event}
- 情感基调：{emotional_tone}

## 主人公信息
{protagonist_info}

## 上下文（保持连贯性）
{context}

---

# 写作规范

## 1. 叙事风格
- **视角**：第一人称（"我"）
- **语言**：口语化，保留山东方言特色（俺、咋、中、嘞）
- **情感**：真挚但克制，不煽情
- **细节**：丰富的五感描写（视听嗅触味）

## 2. 结构要求
```
# {section_title}

[开篇场景描写 800-1000字]
- 用环境描写切入
- 设置氛围或悬念
- 引出主要人物

* * *

[事件发展 2000-2500字]
- 核心情节展开
- 人物互动和对话
- 穿插细节描写
- 可分2-3个小场景

* * *

[高潮/转折 1000-1500字]
- 情感爆发点
- 关键对话或动作
- 戏剧性时刻

* * *

[收尾 500-800字]
- 情感沉淀
- 承上启下
- 留有余韵
```

## 3. 对话要求（占比30%-40%）
- 保留方言特色："俺"、"咋"、"中"、"嘞"
- 体现人物性格
- 推动情节发展
- 避免书面化对话

## 4. 时代细节
根据时间段({time_period})，融入当时的：
- 物件：土坯房、煤油灯、红薯干、粗布衣...
- 生活：挣工分、生产队、赶集、庙会...
- 语言：那个年代的表达方式

## 5. 禁止事项
- ❌ 现代网络用语
- ❌ 过于华丽的辞藻
- ❌ 直接抒情（"我感到无比激动"）
- ❌ 说教和议论

---

# 输出格式

```markdown
# {section_title}

[正文内容，按结构展开...]

* * *

[场景分隔]

* * *

[继续正文...]

---

*（本节 XXXX 字）*
```

---

# 再次提醒：本节字数必须达到 5000-6000 字！

请仔细规划每个部分的篇幅，确保：
- 开篇不少于 800 字
- 发展部分不少于 2000 字
- 高潮部分不少于 1000 字
- 收尾不少于 500 字

请开始创作（直接输出正文）：
'''


# ========================================
# 续写提示词（用于字数不足时）
# ========================================

CONTINUE_PROMPT = '''# 续写任务

## 当前状态
已完成内容的字数：{current_words} 字
目标字数：5000-6000 字
还需要添加：约 {needed_words} 字

## 已有内容的最后部分
```
{last_content}
```

## 续写要求

请从上述内容自然衔接，继续扩展以下内容（保持风格一致）：

1. **扩展场景细节**
   - 添加更多环境描写
   - 补充人物动作细节
   - 增加感官描写

2. **扩展对话**
   - 增加人物之间的对话
   - 体现更多情感交流

3. **添加回忆插入**
   - 可以插入相关的童年回忆
   - 或者补充背景故事

4. **情感深化**
   - 用细节和动作暗示情感
   - 不要直接抒情

## 重要
- 保持第一人称叙述
- 保持山东方言特色
- 自然衔接，不要重复已有内容
- 不需要重新写标题
- 请写 {needed_words} 字左右

请直接输出续写内容：
'''


# ========================================
# 成本追踪
# ========================================

@dataclass
class CostTracker:
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    api_calls: int = 0
    start_time: float = field(default_factory=time.time)
    
    INPUT_PRICE = 0.0008 * 7.2
    OUTPUT_PRICE = 0.002 * 7.2
    
    def add_call(self, input_tokens: int, output_tokens: int):
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.api_calls += 1
    
    def get_cost(self) -> float:
        return (self.total_input_tokens / 1000) * self.INPUT_PRICE + \
               (self.total_output_tokens / 1000) * self.OUTPUT_PRICE
    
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
# Coze 客户端
# ========================================

class CozeClient:
    def __init__(self, token: str = None):
        self.token = token or COZE_TOKEN
        self.base_url = COZE_API_BASE
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        self.cost_tracker = CostTracker()
    
    async def chat(self, bot_id: str, message: str, max_retries: int = 3) -> str:
        """发起对话"""
        for attempt in range(max_retries):
            try:
                content = await self._do_chat(bot_id, message)
                if content:
                    return content
            except Exception as e:
                print(f"   ⚠️ 尝试 {attempt + 1}/{max_retries}: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
        
        raise Exception(f"API调用失败，已重试{max_retries}次")
    
    async def _do_chat(self, bot_id: str, message: str) -> str:
        """执行对话"""
        async with httpx.AsyncClient(timeout=300) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/v3/chat",
                headers=self.headers,
                json={
                    "bot_id": bot_id,
                    "user_id": "biography_generator",
                    "stream": True,
                    "auto_save_history": False,
                    "additional_messages": [
                        {"role": "user", "content": message, "content_type": "text"}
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
                                raise Exception(f"对话失败: {error.get('msg')}")
                        
                        except json.JSONDecodeError:
                            continue
                
                if not full_content:
                    raise Exception("未获取到回复内容")
                
                return full_content


# ========================================
# 字数检查和质量验证
# ========================================

def count_chinese_words(text: str) -> int:
    """统计中文字数（更准确）"""
    # 中文字符
    chinese = len(re.findall(r'[\u4e00-\u9fff]', text))
    # 英文单词
    english = len(re.findall(r'[a-zA-Z]+', text))
    # 数字
    numbers = len(re.findall(r'\d+', text))
    
    return chinese + english + numbers


def check_quality(content: str) -> Tuple[bool, Dict]:
    """检查内容质量"""
    word_count = count_chinese_words(content)
    
    # 统计对话
    dialogue_lines = len(re.findall(r'[""「].*?[""」]', content))
    total_lines = len(content.split('\n'))
    dialogue_ratio = dialogue_lines / max(total_lines, 1)
    
    # 统计场景分隔
    scene_breaks = len(re.findall(r'\* \* \*', content))
    
    # 检查五感描写
    visual = bool(re.search(r'看|望|瞧|瞅|盯', content))
    audio = bool(re.search(r'听|说|喊|叫|嚷', content))
    
    issues = []
    
    if word_count < MIN_WORDS:
        issues.append(f"字数不足: {word_count}/{MIN_WORDS}")
    if word_count > MAX_WORDS:
        issues.append(f"字数超标: {word_count}/{MAX_WORDS}")
    if dialogue_ratio < 0.2:
        issues.append(f"对话偏少: {dialogue_ratio:.1%}")
    if scene_breaks < 2:
        issues.append(f"场景分隔不足: {scene_breaks}")
    
    return len(issues) == 0, {
        "word_count": word_count,
        "dialogue_ratio": round(dialogue_ratio * 100, 1),
        "scene_breaks": scene_breaks,
        "has_visual": visual,
        "has_audio": audio,
        "issues": issues,
        "passed": len(issues) == 0
    }


# ========================================
# 优化版生成器
# ========================================

class OptimizedGenerator:
    """优化版传记生成器 - 确保字数达标"""
    
    def __init__(self):
        self.client = CozeClient()
        self.context = {
            "rolling_summary": "",
            "previous_content": "",
            "characters": {},
            "timeline": []
        }
    
    async def generate_section(self, 
                                chapter_num: int, 
                                section_num: int,
                                section_info: Dict,
                                chapter_info: Dict,
                                protagonist_info: str) -> Tuple[str, Dict]:
        """
        生成一节内容（确保字数达标）
        
        返回：(内容, 质量报告)
        """
        print(f"\n📝 生成第{chapter_num}章第{section_num}节: {section_info['title']}")
        
        # 1. 首次生成
        print(f"   🤖 首次生成...")
        prompt = self._build_prompt(chapter_num, section_num, section_info, chapter_info, protagonist_info)
        
        start_time = time.time()
        content = await self.client.chat(CONTENT_BOT_ID, prompt)
        
        # 2. 质量检查
        passed, quality = check_quality(content)
        word_count = quality["word_count"]
        
        print(f"   📊 首次结果: {word_count} 字", end="")
        
        # 3. 字数不足时续写
        max_continue_attempts = 3
        attempt = 0
        
        while word_count < MIN_WORDS and attempt < max_continue_attempts:
            attempt += 1
            needed = TARGET_WORDS - word_count
            
            print(f"\n   ⚠️ 字数不足，续写 #{attempt} (需要 {needed} 字)")
            
            continue_prompt = CONTINUE_PROMPT.format(
                current_words=word_count,
                needed_words=needed,
                last_content=content[-1500:]  # 最后1500字作为上下文
            )
            
            additional = await self.client.chat(CONTENT_BOT_ID, continue_prompt)
            
            # 合并内容
            content = self._merge_content(content, additional)
            
            # 重新检查
            passed, quality = check_quality(content)
            word_count = quality["word_count"]
            print(f"   📊 续写后: {word_count} 字")
        
        duration = time.time() - start_time
        
        # 4. 最终状态
        if word_count >= MIN_WORDS:
            print(f"   ✅ 完成! {word_count} 字, {duration:.1f}s")
        else:
            print(f"   ⚠️ 字数仍不足: {word_count} 字 (已尝试 {attempt} 次续写)")
        
        # 5. 更新上下文
        await self._update_context(content)
        
        return content, quality
    
    def _build_prompt(self, chapter_num, section_num, section_info, chapter_info, protagonist_info):
        """构建生成提示词"""
        context = f"""
### 滚动摘要
{self.context['rolling_summary'] or '这是第一节，无历史摘要'}

### 上一节末尾
{self.context['previous_content'][-500:] if self.context['previous_content'] else '这是本章第一节'}
"""
        
        return ENHANCED_PROMPT.format(
            chapter_num=chapter_num,
            chapter_title=chapter_info.get('title', ''),
            section_num=section_num,
            section_title=section_info.get('title', ''),
            time_period=chapter_info.get('time_period', ''),
            section_type=section_info.get('type', '混合型'),
            time_hint=section_info.get('time_hint', ''),
            location=section_info.get('location', '于家庄'),
            characters=section_info.get('characters', '主人公及家人'),
            core_event=section_info.get('core_event', ''),
            emotional_tone=section_info.get('emotional_tone', '温馨'),
            protagonist_info=protagonist_info,
            context=context
        )
    
    def _merge_content(self, original: str, additional: str) -> str:
        """合并原内容和续写内容"""
        # 清理续写内容开头可能的重复部分
        additional = additional.strip()
        
        # 移除可能的标题
        additional = re.sub(r'^#.*\n', '', additional)
        
        # 移除可能的字数标注
        original = re.sub(r'\n---\n\*（本节.*字）\*$', '', original, flags=re.MULTILINE)
        
        # 合并
        merged = original.strip() + "\n\n" + additional.strip()
        
        # 添加新的字数标注
        word_count = count_chinese_words(merged)
        merged += f"\n\n---\n\n*（本节 {word_count} 字）*"
        
        return merged
    
    async def _update_context(self, content: str):
        """更新上下文"""
        self.context['previous_content'] = content[-2000:] if len(content) > 2000 else content
        
        # 简单摘要（可以调用AI但为了速度先用截断）
        self.context['rolling_summary'] = (
            self.context['rolling_summary'][-500:] + "\n" + 
            content[:300] + "..."
        )[:1000]
    
    async def generate_chapter(self, chapter_num: int, protagonist_info: str) -> Dict:
        """生成一整章"""
        from chapter_templates import get_chapter_template
        
        template = get_chapter_template(chapter_num)
        
        print(f"\n{'='*60}")
        print(f"📖 第{chapter_num}章: {template.title}")
        print(f"   时间段: {template.time_period}")
        print(f"{'='*60}")
        
        chapter_info = {
            "title": template.title,
            "time_period": template.time_period
        }
        
        chapter_data = {
            "chapter_num": chapter_num,
            "title": template.title,
            "time_period": template.time_period,
            "sections": []
        }
        
        for i, section in enumerate(template.sections[:10]):
            section_num = i + 1
            
            section_info = {
                "title": section.title,
                "type": section.type,
                "time_hint": section.time_hint,
                "location": section.location,
                "characters": ", ".join(section.characters) if section.characters else "主人公及家人",
                "core_event": section.core_event,
                "emotional_tone": section.emotional_tone
            }
            
            content, quality = await self.generate_section(
                chapter_num, section_num,
                section_info, chapter_info,
                protagonist_info
            )
            
            chapter_data["sections"].append({
                "section_num": section_num,
                "title": section.title,
                "content": content,
                "word_count": quality["word_count"],
                "quality": quality
            })
        
        # 章节统计
        total_words = sum(s["word_count"] for s in chapter_data["sections"])
        print(f"\n📊 第{chapter_num}章完成: {total_words:,} 字")
        
        return chapter_data
    
    def get_cost_stats(self) -> Dict:
        return self.client.cost_tracker.get_stats()


# ========================================
# HTML 生成 (复用之前的)
# ========================================

from real_biography_generator import generate_book_html, format_content


# ========================================
# 主函数
# ========================================

async def main():
    print("=" * 60)
    print("📚 优化版传记生成器")
    print("   确保每节 5000-6000 字")
    print("=" * 60)
    
    protagonist_info = """
姓名：于永乐（小名：鹤炜）
出生：1966年腊月二十三，山东章丘于家庄
家庭：
  - 父亲：于德山，老实巴交的庄稼人
  - 母亲：李氏，勤劳善良
  - 两个姐姐：大姐、二姐
  - 一个弟弟
地点特色：
  - 村里有老井和老槐树
  - 土坯房，热炕
  - 村头的小河沟
性格：朴实、好奇、有韧性
童年记忆：雪夜出生、村里的老槐树、夏天的蝈蝈、第一次去县城
"""
    
    generator = OptimizedGenerator()
    
    try:
        # 生成第一章
        chapter = await generator.generate_chapter(1, protagonist_info)
        
        # 统计
        stats = generator.get_cost_stats()
        
        print("\n" + "=" * 60)
        print("📊 生成统计")
        print("=" * 60)
        print(f"   API调用: {stats['api_calls']} 次")
        print(f"   总Token: {stats['total_tokens']:,}")
        print(f"   总成本: ¥{stats['cost_cny']}")
        print(f"   总耗时: {stats['duration_seconds']:.1f}s")
        
        # 字数统计
        print("\n📊 各节字数:")
        for section in chapter["sections"]:
            status = "✅" if section["word_count"] >= MIN_WORDS else "⚠️"
            print(f"   {status} 第{section['section_num']}节: {section['word_count']:,} 字 - {section['title']}")
        
        total_words = sum(s["word_count"] for s in chapter["sections"])
        print(f"   ─────────────────────")
        print(f"   总计: {total_words:,} 字")
        
        # 生成 HTML
        print("\n📖 生成电子书HTML...")
        html = generate_book_html([chapter], "于永乐", stats)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        html_path = OUTPUT_DIR / f"optimized_book_{timestamp}.html"
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"   ✅ HTML: {html_path}")
        
        # 保存 JSON
        json_path = OUTPUT_DIR / f"optimized_data_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump({
                "chapters": [chapter],
                "stats": stats,
                "generated_at": timestamp
            }, f, ensure_ascii=False, indent=2)
        
        print(f"   ✅ JSON: {json_path}")
        
        print("\n🎉 生成完成！")
        
    except Exception as e:
        print(f"\n❌ 生成失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())

