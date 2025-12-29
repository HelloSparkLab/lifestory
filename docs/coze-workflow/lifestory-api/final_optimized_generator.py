#!/usr/bin/env python3
"""
最终优化版传记生成器 v3.0

解决的问题：
1. 字数不足 - 使用续写机制确保5000+字
2. 前端样式 - 使用书本翻页风格
3. 上下文记录 - 完整的记忆管理
4. 内容设定 - 统一的人物设定和时间线

特性：
- 强化字数要求的提示词
- 自动续写直到达标
- 上下文摘要管理
- 人物设定追踪
- 时间线记录
- 精美书本样式输出
"""

import json
import time
import asyncio
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, field
import httpx

from config import COZE_TOKEN, COZE_API_BASE

# ========================================
# 配置
# ========================================

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Bot IDs
CONTENT_BOT_ID = "7588147802375979042"  # 正文生成Bot

# 字数配置
MIN_WORDS = 5000
TARGET_WORDS = 5500
MAX_CONTINUE_ATTEMPTS = 3

# 颜色输出
class Color:
    RESET = '\033[0m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'


# ========================================
# 人物设定
# ========================================

PROTAGONIST_SETTINGS = {
    "name": "鹤炜",
    "birth_year": 1966,
    "birthplace": "于家庄",
    "family": {
        "father": {"name": "于德山", "traits": "老实巴交的庄稼人，勤劳朴实"},
        "mother": {"name": "娘", "surname": "王", "traits": "勤劳善良，持家有道"},
        "siblings": ["大姐", "二姐", "弟弟"]
    },
    "landmarks": ["村头老井", "老槐树", "生产队", "土坯房"],
    "dialect_features": [
        "俺 (我)", "恁 (你)", "嘞/咧 (了)", 
        "咋 (怎么)", "中 (好/行)", "啥 (什么)"
    ]
}


# ========================================
# 上下文管理器
# ========================================

@dataclass
class ContextManager:
    """上下文管理器 - 追踪故事发展"""
    
    rolling_summary: str = ""
    character_appearances: Dict[str, List[str]] = field(default_factory=dict)
    plot_points: List[str] = field(default_factory=list)
    timeline: List[Dict] = field(default_factory=list)
    current_chapter: int = 1
    current_section: int = 1
    total_words_generated: int = 0
    
    def update_after_section(self, section_title: str, content: str, word_count: int):
        """更新上下文"""
        # 更新摘要（保留最近2000字）
        summary_addition = f"【第{self.current_section}节-{section_title}】{content[:200]}..."
        self.rolling_summary = (self.rolling_summary + " " + summary_addition)[-2000:]
        
        # 记录情节点
        self.plot_points.append(f"第{self.current_section}节：{section_title}")
        if len(self.plot_points) > 20:
            self.plot_points = self.plot_points[-20:]
        
        # 更新时间线
        self.timeline.append({
            "chapter": self.current_chapter,
            "section": self.current_section,
            "title": section_title,
            "words": word_count,
            "timestamp": datetime.now().isoformat()
        })
        
        # 更新计数
        self.total_words_generated += word_count
        self.current_section += 1
    
    def get_context_for_prompt(self) -> str:
        """获取用于提示词的上下文"""
        recent_plots = "\n".join(self.plot_points[-5:]) if self.plot_points else "暂无"
        
        return f"""
【已生成内容摘要】
{self.rolling_summary if self.rolling_summary else '这是故事的开始，尚无已生成内容。'}

【近期情节点】
{recent_plots}

【人物设定提醒】
- 主人公：{PROTAGONIST_SETTINGS['name']}，{PROTAGONIST_SETTINGS['birth_year']}年出生于{PROTAGONIST_SETTINGS['birthplace']}
- 父亲：{PROTAGONIST_SETTINGS['family']['father']['name']}，{PROTAGONIST_SETTINGS['family']['father']['traits']}
- 母亲：{PROTAGONIST_SETTINGS['family']['mother']['traits']}
- 兄弟姐妹：{', '.join(PROTAGONIST_SETTINGS['family']['siblings'])}
- 重要地点：{', '.join(PROTAGONIST_SETTINGS['landmarks'])}

【方言特点】
请使用山东章丘方言，如：{', '.join(PROTAGONIST_SETTINGS['dialect_features'])}
"""
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "rolling_summary": self.rolling_summary,
            "plot_points": self.plot_points,
            "timeline": self.timeline,
            "total_words": self.total_words_generated
        }


# ========================================
# 优化后的提示词
# ========================================

def get_generation_prompt(section_title: str, chapter_context: str, context_info: str) -> str:
    """获取生成提示词"""
    
    return f"""你是一位专业的传记作家，正在为主人公鹤炜撰写人生回忆录。

## 当前任务
撰写【{section_title}】这一节的内容。

## 章节背景
{chapter_context}

## 上下文信息
{context_info}

## 核心写作要求

### 1. 字数要求【最重要】
- **必须达到 5500-6000 字**
- 这是绝对硬性要求，不可打折
- 字数不够时，深入展开场景描写、对话、心理活动、环境细节
- 每个场景至少 800-1000 字的详细描写

### 2. 叙事视角
- 采用第一人称"俺"的视角
- 使用山东章丘方言特色
- 语言朴实真挚，富有生活气息

### 3. 内容结构
- 开篇：用细腻的环境描写引入场景 (800字)
- 中段：2-3个核心场景，每个场景包含对话、动作、心理 (每个1200字)
- 过渡：场景之间用 "* * *" 分隔
- 结尾：情感升华或承上启下 (800字)

### 4. 写作技巧
- 对话要丰富，占30%以上
- 环境描写要具体：声音、气味、触感、色彩
- 人物动作要细腻：表情、手势、姿态
- 心理描写要真实：童年的好奇、对家人的依恋

### 5. 禁止事项
- 不要写"本节约XXX字"这样的标注
- 不要使用markdown格式
- 不要缩减内容或敷衍

## 开始撰写
请直接开始写正文内容，不需要标题或其他格式。记住：**必须5500字以上！**
"""


def get_continue_prompt(current_content: str, current_words: int, target: int) -> str:
    """获取续写提示词"""
    
    remaining = target - current_words
    
    return f"""请继续扩展以下内容。

## 当前状态
- 已有内容：{current_words} 字
- 目标字数：{target} 字
- 还需补充：{remaining} 字

## 已有内容结尾
...{current_content[-500:]}

## 续写要求
1. 自然衔接上文，不要重复已有内容
2. 补充至少 {remaining} 字的新内容
3. 可以：
   - 添加更多对话细节
   - 扩展环境描写
   - 补充人物心理活动
   - 增加回忆中的小插曲
4. 保持相同的叙事风格和方言特色
5. 不要写任何标注或格式符号

## 直接续写内容：
"""


# ========================================
# Coze API 客户端
# ========================================

class CozeClient:
    """Coze API 客户端"""
    
    def __init__(self, bot_id: str, token: str):
        self.bot_id = bot_id
        self.token = token
        self.base_url = COZE_API_BASE
        self.conversation_id = None
        
    async def create_conversation(self) -> str:
        """创建会话"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/v1/conversation/create",
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json"
                },
                json={"bot_id": self.bot_id}
            )
            data = response.json()
            self.conversation_id = data.get("conversation_id")
            return self.conversation_id
    
    async def chat(self, prompt: str, max_retries: int = 3) -> Dict:
        """发送聊天请求 - 使用v3 API"""
        
        payload = {
            "bot_id": self.bot_id,
            "user_id": "biography_generator",
            "stream": True,
            "auto_save_history": False,
            "additional_messages": [
                {"role": "user", "content": prompt, "content_type": "text"}
            ]
        }
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=300.0) as client:
                    async with client.stream(
                        "POST",
                        f"{self.base_url}/v3/chat",
                        headers=headers,
                        json=payload
                    ) as response:
                        response.raise_for_status()
                        
                        full_content = ""
                        input_tokens = 0
                        output_tokens = 0
                        
                        buffer = ""
                        async for chunk in response.aiter_bytes():
                            try:
                                text = chunk.decode('utf-8')
                            except UnicodeDecodeError:
                                buffer += chunk.decode('utf-8', errors='replace')
                                continue
                            buffer += text
                            
                            while '\n' in buffer:
                                line, buffer = buffer.split('\n', 1)
                                if line.strip() and line.startswith('data:'):
                                    try:
                                        json_str = line[5:].strip()
                                        if json_str:
                                            event = json.loads(json_str)
                                            event_type = event.get('event')
                                            
                                            if event_type == 'conversation.message.delta':
                                                msg = event.get('message', {})
                                                if msg.get('type') == 'answer':
                                                    content = msg.get('content')
                                                    if content:
                                                        full_content += content
                                            
                                            elif event_type == 'conversation.chat.completed':
                                                usage = event.get('usage', {})
                                                input_tokens = usage.get('input_count', 0)
                                                output_tokens = usage.get('output_count', 0)
                                    except:
                                        pass
                        
                        if full_content:
                            return {
                                "content": full_content.strip(),
                                "input_tokens": input_tokens,
                                "output_tokens": output_tokens
                            }
                        
            except Exception as e:
                print(f"{Color.YELLOW}  ⚠️ 尝试 {attempt + 1}/{max_retries}: {e}{Color.RESET}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(3)
        
        raise Exception("API调用失败")


# ========================================
# 生成器
# ========================================

class BiographyGenerator:
    """传记生成器"""
    
    def __init__(self):
        self.client = CozeClient(CONTENT_BOT_ID, COZE_TOKEN)
        self.context = ContextManager()
        self.stats = {
            "api_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "start_time": None
        }
        self.chapters_data = []
    
    def count_chinese_chars(self, text: str) -> int:
        """统计中文字符数"""
        return len(re.findall(r'[\u4e00-\u9fa5]', text))
    
    def clean_content(self, text: str) -> str:
        """清理内容"""
        # 移除markdown代码块
        text = re.sub(r'```\w*\n?', '', text)
        text = re.sub(r'```', '', text)
        
        # 移除markdown标题
        text = re.sub(r'^#{1,6}\s+.*$', '', text, flags=re.MULTILINE)
        
        # 移除字数标注
        text = re.sub(r'\n*---\n*\*?\*?\(本节.*?\)\*?\*?\n*', '', text)
        text = re.sub(r'\*?\*?（本节.*?字）\*?\*?', '', text)
        
        return text.strip()
    
    async def generate_section(
        self, 
        section_num: int, 
        section_title: str,
        chapter_context: str
    ) -> Dict:
        """生成一个小节"""
        
        print(f"\n{Color.CYAN}📝 第{section_num}节: {section_title}{Color.RESET}")
        
        # 获取上下文
        context_info = self.context.get_context_for_prompt()
        
        # 生成主内容
        prompt = get_generation_prompt(section_title, chapter_context, context_info)
        
        print(f"   ⏳ 生成中...")
        response = await self.client.chat(prompt)
        content = self.clean_content(response["content"])
        word_count = self.count_chinese_chars(content)
        
        self.stats["api_calls"] += 1
        self.stats["input_tokens"] += response["input_tokens"]
        self.stats["output_tokens"] += response["output_tokens"]
        
        print(f"   📊 初次生成: {word_count} 字")
        
        # 续写机制
        continue_attempts = 0
        while word_count < MIN_WORDS and continue_attempts < MAX_CONTINUE_ATTEMPTS:
            continue_attempts += 1
            print(f"   {Color.YELLOW}⚡ 字数不足，续写第{continue_attempts}次...{Color.RESET}")
            
            continue_prompt = get_continue_prompt(content, word_count, TARGET_WORDS)
            continue_response = await self.client.chat(continue_prompt)
            additional_content = self.clean_content(continue_response["content"])
            
            content = content + "\n\n" + additional_content
            word_count = self.count_chinese_chars(content)
            
            self.stats["api_calls"] += 1
            self.stats["input_tokens"] += continue_response["input_tokens"]
            self.stats["output_tokens"] += continue_response["output_tokens"]
            
            print(f"   📊 续写后: {word_count} 字")
        
        # 更新上下文
        self.context.update_after_section(section_title, content, word_count)
        
        # 检查结果
        status = "✅" if word_count >= MIN_WORDS else "⚠️"
        color = Color.GREEN if word_count >= MIN_WORDS else Color.YELLOW
        print(f"   {color}{status} 最终: {word_count} 字{Color.RESET}")
        
        return {
            "section_num": section_num,
            "title": section_title,
            "content": content,
            "word_count": word_count,
            "continue_attempts": continue_attempts
        }
    
    async def generate_chapter(self, chapter_num: int, chapter_info: Dict) -> Dict:
        """生成一个章节"""
        
        title = chapter_info["title"]
        time_period = chapter_info["time_period"]
        sections_outline = chapter_info["sections"]
        
        print(f"\n{Color.PURPLE}{'='*60}{Color.RESET}")
        print(f"{Color.PURPLE}📖 第{chapter_num}章: {title}{Color.RESET}")
        print(f"{Color.PURPLE}   时间段: {time_period}{Color.RESET}")
        print(f"{Color.PURPLE}{'='*60}{Color.RESET}")
        
        self.context.current_chapter = chapter_num
        self.context.current_section = 1
        
        chapter_context = f"""
当前章节：第{chapter_num}章 - {title}
时间段：{time_period}
本章共{len(sections_outline)}个小节
"""
        
        sections = []
        for sec in sections_outline:
            section_data = await self.generate_section(
                sec["section_num"],
                sec["title"],
                chapter_context
            )
            sections.append(section_data)
            
            # 节间延迟
            await asyncio.sleep(2)
        
        chapter_total = sum(s["word_count"] for s in sections)
        print(f"\n{Color.GREEN}✅ 第{chapter_num}章完成! 总计 {chapter_total:,} 字{Color.RESET}")
        
        return {
            "chapter_num": chapter_num,
            "title": title,
            "time_period": time_period,
            "sections": sections,
            "total_words": chapter_total
        }
    
    async def generate(self, chapter_templates: List[Dict]) -> Dict:
        """生成完整传记"""
        
        self.stats["start_time"] = time.time()
        
        print(f"\n{Color.BLUE}{'='*60}{Color.RESET}")
        print(f"{Color.BLUE}🚀 开始生成人生传记{Color.RESET}")
        print(f"{Color.BLUE}   主人公: {PROTAGONIST_SETTINGS['name']}{Color.RESET}")
        print(f"{Color.BLUE}   章节数: {len(chapter_templates)}{Color.RESET}")
        print(f"{Color.BLUE}{'='*60}{Color.RESET}")
        
        for ch_template in chapter_templates:
            chapter_data = await self.generate_chapter(
                ch_template["chapter_num"],
                ch_template
            )
            self.chapters_data.append(chapter_data)
        
        # 计算统计
        duration = time.time() - self.stats["start_time"]
        total_words = sum(ch["total_words"] for ch in self.chapters_data)
        
        # Token成本计算（豆包模型价格）
        input_cost = self.stats["input_tokens"] * 0.0008 / 1000  # ¥0.0008/1K tokens
        output_cost = self.stats["output_tokens"] * 0.002 / 1000  # ¥0.002/1K tokens
        total_cost = input_cost + output_cost
        
        print(f"\n{Color.GREEN}{'='*60}{Color.RESET}")
        print(f"{Color.GREEN}🎉 生成完成！{Color.RESET}")
        print(f"{Color.GREEN}{'='*60}{Color.RESET}")
        print(f"   📊 总字数: {total_words:,} 字")
        print(f"   📞 API调用: {self.stats['api_calls']} 次")
        print(f"   🪙 Token: {self.stats['input_tokens'] + self.stats['output_tokens']:,}")
        print(f"   💰 成本: ¥{total_cost:.4f}")
        print(f"   ⏱️ 耗时: {duration/60:.1f} 分钟")
        
        return {
            "chapters": self.chapters_data,
            "context": self.context.to_dict(),
            "stats": {
                "total_words": total_words,
                "api_calls": self.stats["api_calls"],
                "input_tokens": self.stats["input_tokens"],
                "output_tokens": self.stats["output_tokens"],
                "cost_cny": total_cost,
                "duration_seconds": duration
            },
            "generated_at": datetime.now().isoformat()
        }


# ========================================
# 章节模板
# ========================================

CHAPTER_1_TEMPLATE = {
    "chapter_num": 1,
    "title": "雪夜出生的鹤炜",
    "time_period": "1966-1973年",
    "sections": [
        {"section_num": 1, "title": "雪夜降生"},
        {"section_num": 2, "title": "于家庄的于姓家族"},
        {"section_num": 3, "title": "西屋六口之家"},
        {"section_num": 4, "title": "父亲于德山"},
        {"section_num": 5, "title": "母亲的童年"},
        {"section_num": 6, "title": "大姐和二姐"},
        {"section_num": 7, "title": "村里的老井和老槐树"},
        {"section_num": 8, "title": "夏天的蝈蝈和蜻蜓"},
        {"section_num": 9, "title": "冬天的冰车和雪人"},
        {"section_num": 10, "title": "第一次去县城"},
    ]
}


# ========================================
# 主函数
# ========================================

async def main():
    """主函数"""
    
    generator = BiographyGenerator()
    
    # 生成第一章
    result = await generator.generate([CHAPTER_1_TEMPLATE])
    
    # 保存数据
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存JSON
    json_path = OUTPUT_DIR / f"final_v3_data_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n📄 数据已保存: {json_path}")
    
    # 生成HTML
    from ebook_book_style import generate_book_style_html
    
    html = generate_book_style_html(
        book_title="父亲的山河岁月",
        subtitle="一个普通人的不平凡一生",
        protagonist_name="鹤炜",
        chapters=result["chapters"],
        context_summary=result["context"]["rolling_summary"]
    )
    
    html_path = OUTPUT_DIR / f"final_v3_book_{timestamp}.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"📖 电子书已保存: {html_path}")
    
    # 启动预览服务器
    print(f"\n🌐 启动预览服务器...")
    print(f"   请访问: http://localhost:8080/{html_path.name}")


if __name__ == "__main__":
    asyncio.run(main())

