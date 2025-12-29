#!/usr/bin/env python3
"""
真实AI传记生成器
强制使用Coze API，禁止降级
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

# ========================================
# 配置
# ========================================

PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Bot ID 配置
BOT_IDS = {
    "info_extract": "7588148844845400107",
    "global_settings": "7588148664242520083",
    "chapter_outline": "7588148783465316379",
    "section_outline": "7588148687755837483",
    "content_generate": "7588147802375979042",  # 核心正文生成
    "summary_update": "7588148687755886635",
    "preface_epilogue": "7588148333752582178"
}


# ========================================
# 成本统计
# ========================================

@dataclass
class CostTracker:
    """成本追踪器"""
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_requests: int = 0
    total_time: float = 0
    
    # 豆包模型定价 (元/千token)
    input_price: float = 0.0008 * 7.2  # doubao-pro-32k
    output_price: float = 0.002 * 7.2
    
    def add_request(self, input_tokens: int, output_tokens: int, duration: float):
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_requests += 1
        self.total_time += duration
    
    def get_cost(self) -> float:
        """获取总成本（元）"""
        input_cost = (self.total_input_tokens / 1000) * self.input_price
        output_cost = (self.total_output_tokens / 1000) * self.output_price
        return input_cost + output_cost
    
    def to_dict(self) -> Dict:
        return {
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_requests": self.total_requests,
            "total_time_seconds": round(self.total_time, 2),
            "estimated_cost_cny": round(self.get_cost(), 4)
        }


# ========================================
# 上下文管理器
# ========================================

@dataclass
class ContextManager:
    """上下文管理器 - 维护生成过程中的记忆"""
    rolling_summary: str = ""
    character_map: Dict[str, str] = field(default_factory=dict)
    timeline: List[Dict] = field(default_factory=list)
    previous_section_ending: str = ""
    current_chapter: int = 1
    current_section: int = 1
    
    def update_after_section(self, content: str, section_title: str):
        """每节生成后更新上下文"""
        # 保存末尾用于衔接
        self.previous_section_ending = content[-800:] if len(content) > 800 else content
        
        # 更新时间线
        self.timeline.append({
            "chapter": self.current_chapter,
            "section": self.current_section,
            "title": section_title,
            "generated_at": datetime.now().isoformat()
        })
    
    def get_context_prompt(self) -> str:
        """获取上下文提示词"""
        return f"""
## 上下文信息

### 滚动摘要
{self.rolling_summary or "这是第一节，无历史摘要"}

### 上一节结尾（用于衔接）
{self.previous_section_ending or "这是本章第一节"}

### 当前位置
第{self.current_chapter}章 第{self.current_section}节
"""


# ========================================
# Coze API 客户端（流式处理）
# ========================================

class CozeClient:
    """Coze API 客户端 - 流式处理真实调用"""
    
    def __init__(self, token: str = None):
        self.token = token or COZE_TOKEN
        self.base_url = COZE_API_BASE
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        self.user_id = "biography_real_user"
        self.cost_tracker = CostTracker()
    
    async def chat(self, bot_id: str, message: str, 
                   timeout: int = 300) -> Dict:
        """
        发起对话 - 流式处理
        """
        start_time = time.time()
        
        try:
            print(f"   📡 调用 Coze API (Bot: {bot_id[:8]}...)")
            
            async with httpx.AsyncClient(timeout=timeout) as client:
                # 使用流式接口
                async with client.stream(
                    "POST",
                    f"{self.base_url}/v3/chat",
                    headers=self.headers,
                    json={
                        "bot_id": bot_id,
                        "user_id": self.user_id,
                        "stream": True,
                        "auto_save_history": True,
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
                        raise Exception(f"HTTP {response.status_code}: {text.decode()}")
                    
                    print(f"   ⏳ 接收 AI 响应流...")
                    
                    # 处理SSE流
                    content = ""
                    conversation_id = ""
                    chat_id = ""
                    tokens_info = {"input": 0, "output": 0}
                    
                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        
                        try:
                            data_str = line[5:].strip()  # 去掉 "data:" 前缀
                            if not data_str or data_str == "[DONE]":
                                continue
                            
                            data = json.loads(data_str)
                            
                            event = data.get("event", "")
                            
                            if event == "conversation.chat.created":
                                conversation_id = data.get("conversation_id", "")
                                chat_id = data.get("id", "")
                            
                            elif event == "conversation.message.delta":
                                msg = data.get("message", {})
                                if msg.get("role") == "assistant" and msg.get("type") == "answer":
                                    delta = msg.get("content", "")
                                    content += delta
                                    # 进度指示
                                    if len(content) % 500 < len(delta):
                                        print(f"   📝 已生成 {len(content)} 字...")
                            
                            elif event == "conversation.message.completed":
                                msg = data.get("message", {})
                                if msg.get("role") == "assistant" and msg.get("type") == "answer":
                                    # 完整内容
                                    full_content = msg.get("content", "")
                                    if full_content:
                                        content = full_content
                            
                            elif event == "conversation.chat.completed":
                                usage = data.get("usage", {})
                                tokens_info = {
                                    "input": usage.get("input_count", 0),
                                    "output": usage.get("output_count", 0)
                                }
                        
                        except json.JSONDecodeError:
                            continue
                    
                    duration = time.time() - start_time
                    
                    # 估算tokens（如果API没返回）
                    if tokens_info["output"] == 0:
                        tokens_info["input"] = 2000
                        tokens_info["output"] = int(len(content) * 0.7)
                    
                    # 记录成本
                    self.cost_tracker.add_request(
                        tokens_info["input"],
                        tokens_info["output"],
                        duration
                    )
                    
                    print(f"   ✅ 完成 ({duration:.1f}秒, {len(content)} 字)")
                    
                    if not content:
                        raise Exception("AI 返回内容为空")
                    
                    return {
                        "success": True,
                        "content": content,
                        "error": None,
                        "tokens": tokens_info,
                        "duration": duration
                    }
                    
        except Exception as e:
            duration = time.time() - start_time
            error_msg = str(e)
            print(f"   ❌ 失败: {error_msg}")
            
            # 强制模式：不降级
            raise Exception(f"Coze API 调用失败: {error_msg}")


# ========================================
# 真实传记生成器
# ========================================

class RealBiographyGenerator:
    """真实AI传记生成器 - 强制使用Coze API"""
    
    def __init__(self):
        self.client = CozeClient()
        self.context = ContextManager()
        self.chapters = []
    
    async def generate_section(self, chapter_num: int, section_num: int,
                                section_title: str,
                                protagonist_info: str = "") -> str:
        """生成单节内容"""
        
        self.context.current_chapter = chapter_num
        self.context.current_section = section_num
        
        # 构建提示词
        prompt = f"""# 传记正文生成任务

## 基本信息
- 章节：第{chapter_num}章
- 子节：第{section_num}节《{section_title}》
- 主人公：于永乐（爸爸）

{self.context.get_context_prompt()}

## 写作要求

### 字数要求【必须严格遵守】
- 最低字数：5000字
- 理想字数：5500字
- 最高字数：6000字
- 如果不够5000字，继续扩写直到达标

### 结构要求
1. 开篇（800-1000字）：场景切入，引人入胜
2. 发展（2000-2500字）：事件展开，细节丰富
3. 高潮/转折（1000-1500字）：情感爆发或重要转折
4. 收尾（500-800字）：余韵悠长，承上启下

### 写作风格
- 第一人称叙述（"我"）
- 口语化，有山东方言韵味
- 情感真挚但不煽情
- 对话占比30%-40%
- 五感描写齐全（视觉、听觉、嗅觉、触觉、味觉）
- 用 * * * 分隔不同场景

### 时代背景
- 1966-1973年：文革时期的农村
- 要有时代感：生产队、工分、大队、公社
- 物资匮乏：煤油灯、土坯房、糊糊、窝窝头

### 输出格式
直接输出正文内容，纯Markdown格式，不要任何元数据或说明。

请开始创作《{section_title}》：
"""
        
        # 调用AI
        bot_id = BOT_IDS["content_generate"]
        result = await self.client.chat(bot_id, prompt)
        
        content = result["content"]
        
        # 验证字数
        word_count = len(content)
        if word_count < 4000:
            print(f"   ⚠️ 字数不足 ({word_count}字)，请求补充...")
            
            # 请求补充
            supplement_prompt = f"""
当前内容只有{word_count}字，需要补充到5000字以上。

已有内容前1000字：
{content[:1000]}

...

已有内容后1000字：
{content[-1000:]}

请继续扩写中间部分，补充更多细节、对话和场景描写，直到达到5000字以上。
只输出补充的内容，需要无缝接入原文。
"""
            try:
                supplement_result = await self.client.chat(bot_id, supplement_prompt)
                # 插入补充内容
                mid_point = len(content) // 2
                content = content[:mid_point] + "\n\n" + supplement_result["content"] + "\n\n" + content[mid_point:]
            except Exception as e:
                print(f"   ⚠️ 补充失败: {e}")
        
        # 更新上下文
        self.context.update_after_section(content, section_title)
        
        return content
    
    async def update_summary(self, new_content: str) -> str:
        """更新滚动摘要"""
        prompt = f"""
请根据以下新生成的内容，更新滚动摘要。

新内容（前2000字）：
{new_content[:2000]}

当前摘要：
{self.context.rolling_summary or "无"}

请输出更新后的摘要（控制在500字以内），包含：
1. 主要事件
2. 出场人物
3. 情感基调
4. 时间线索
"""
        
        try:
            bot_id = BOT_IDS["summary_update"]
            result = await self.client.chat(bot_id, prompt)
            self.context.rolling_summary = result["content"]
            return result["content"]
        except Exception as e:
            print(f"   ⚠️ 摘要更新失败: {e}")
            # 手动摘要
            self.context.rolling_summary = new_content[:500]
            return self.context.rolling_summary
    
    async def generate_chapter(self, chapter_num: int,
                                section_count: int = 10,
                                progress_callback=None) -> Dict:
        """生成一整章"""
        from chapter_templates import get_chapter_template
        
        chapter_template = get_chapter_template(chapter_num)
        
        chapter_data = {
            "chapter_num": chapter_num,
            "title": chapter_template.title,
            "time_period": chapter_template.time_period,
            "sections": []
        }
        
        actual_section_count = min(section_count, len(chapter_template.sections))
        
        for i in range(actual_section_count):
            section_num = i + 1
            section_template = chapter_template.sections[i]
            
            if progress_callback:
                progress_callback(
                    progress=int((section_num / actual_section_count) * 100),
                    chapter=chapter_num,
                    section=section_num,
                    title=section_template.title
                )
            
            print(f"\n📝 第{chapter_num}章 第{section_num}节: {section_template.title}")
            
            # 生成内容
            content = await self.generate_section(
                chapter_num, section_num,
                section_template.title
            )
            
            # 更新摘要（每隔2节更新一次，减少API调用）
            if section_num % 2 == 0:
                await self.update_summary(content)
            
            word_count = len(content)
            
            chapter_data["sections"].append({
                "section_num": section_num,
                "title": section_template.title,
                "content": content,
                "word_count": word_count
            })
            
            print(f"   📊 字数: {word_count:,}")
            
            # 短暂延迟，避免API限流
            await asyncio.sleep(1)
        
        self.chapters.append(chapter_data)
        return chapter_data
    
    def get_cost_summary(self) -> Dict:
        """获取成本摘要"""
        return self.client.cost_tracker.to_dict()


# ========================================
# 主函数
# ========================================

async def main():
    """主函数"""
    print("=" * 70)
    print("🚀 真实AI传记生成器")
    print("   强制使用 Coze API，禁止降级")
    print("=" * 70)
    
    generator = RealBiographyGenerator()
    
    try:
        # 生成第一章（先生成3节测试）
        print("\n📖 开始生成第一章...")
        print("   ⚠️ 首次测试只生成3节，验证API正常后可生成完整章节")
        
        def progress(progress, chapter, section, title):
            print(f"   进度: {progress}% - 第{chapter}章第{section}节《{title}》")
        
        chapter_data = await generator.generate_chapter(
            chapter_num=1,
            section_count=3,  # 测试模式：只生成3节
            progress_callback=progress
        )
        
        # 统计
        total_words = sum(s["word_count"] for s in chapter_data["sections"])
        
        print("\n" + "=" * 70)
        print("✅ 生成完成！")
        print("=" * 70)
        print(f"   章节: {chapter_data['title']}")
        print(f"   子节数: {len(chapter_data['sections'])}")
        print(f"   总字数: {total_words:,}")
        
        # 成本统计
        cost = generator.get_cost_summary()
        print(f"\n💰 成本统计:")
        print(f"   API调用次数: {cost['total_requests']}")
        print(f"   输入tokens: {cost['total_input_tokens']:,}")
        print(f"   输出tokens: {cost['total_output_tokens']:,}")
        print(f"   总耗时: {cost['total_time_seconds']:.1f}秒")
        print(f"   估算费用: ¥{cost['estimated_cost_cny']:.4f}")
        
        # 保存结果
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存JSON
        result = {
            "title": "爸爸的山河岁月",
            "chapters": [chapter_data],
            "cost": cost,
            "generated_at": timestamp
        }
        
        json_path = OUTPUT_DIR / f"real_chapter1_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        print(f"\n📁 已保存: {json_path}")
        
        # 生成HTML
        from book_html_template import generate_book_html
        
        html_path = OUTPUT_DIR / f"real_book_{timestamp}.html"
        html = generate_book_html(result)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"📁 已保存: {html_path}")
        print(f"\n🌐 请打开查看: file://{html_path}")
        
        return result
        
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        print("\n请检查:")
        print("1. Bot 是否已发布到 'Agent as API' 通道")
        print("2. API Token 是否有效")
        print("3. 网络连接是否正常")
        
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    asyncio.run(main())
