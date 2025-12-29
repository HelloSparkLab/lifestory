#!/usr/bin/env python3
"""
人生传记AI生成系统 - 最终版本
=====================================

功能：
1. 使用 Coze API 真实调用生成内容
2. 字数验证和自动续写
3. 上下文管理和连贯性保证
4. 生成精美电子书HTML

使用方法：
    python3 final_generator.py
"""

import asyncio
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import httpx

# ========================================
# 配置
# ========================================

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Coze API 配置
COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"

# Bot IDs
BOT_IDS = {
    "正文生成": "7588147802375979042",
    "摘要更新": "7588148687755886635",
}

# 字数配置
MIN_WORDS = 5000
TARGET_WORDS = 5500
MAX_WORDS = 6500

# 颜色
class Colors:
    RESET = '\033[0m'
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'


# ========================================
# 测试数据
# ========================================
TEST_INTERVIEW = """
俺叫鹤炜，于家庄人，生于1966年腊月二十三。那天下着大雪，接生婆是踩着雪来的。
俺爹叫于德山，老实巴交的庄稼人；俺娘姓李，勤劳善良。俺家住村西头的土坯房里。
俺有两个姐姐，一个弟弟。大姐比俺大五岁，二姐比俺大两岁。弟弟比俺小四岁。
村里有口老井，井边有棵老槐树，夏天大伙儿都在树底下乘凉。
小时候最高兴的事，就是第一次跟爹去县城，看到那么多人，那么多东西，眼睛都看不过来。
"""

# 章节模板
CHAPTER_TEMPLATE = {
    "chapter_num": 1,
    "title": "雪夜出生的鹤炜",
    "time_period": "1966-1973年",
    "sections": [
        {"section_num": 1, "title": "雪夜降生", "summary": "腊月二十三的雪夜，鹤炜出生"},
        {"section_num": 2, "title": "于家庄的于姓家族", "summary": "于姓家族的历史和地位"},
        {"section_num": 3, "title": "西屋六口之家", "summary": "一家人的日常生活"},
        {"section_num": 4, "title": "父亲于德山", "summary": "父亲的为人和品格"},
        {"section_num": 5, "title": "母亲的童年", "summary": "母亲的身世和故事"},
        {"section_num": 6, "title": "大姐和二姐", "summary": "姐姐们的故事"},
        {"section_num": 7, "title": "村里的老井和老槐树", "summary": "村里的标志性地点"},
        {"section_num": 8, "title": "夏天的蝈蝈和蜻蜓", "summary": "童年的夏日记忆"},
        {"section_num": 9, "title": "冬天的冰车和雪人", "summary": "童年的冬日乐趣"},
        {"section_num": 10, "title": "第一次见到县城", "summary": "第一次进城的震撼"},
    ]
}


# ========================================
# 提示词
# ========================================

SYSTEM_PROMPT = """你是一位专业的传记作家，擅长用真挚动人的笔触书写普通人的不平凡人生。

你的写作风格：
- 使用第一人称"俺"视角
- 融入山东章丘方言特色
- 叙述真挚但不煽情
- 细节丰富，画面感强
- 对话自然，符合人物身份

重要约定：
1. 每个小节必须写5500字左右（5000-6000字之间）
2. 内容要有开头、发展、高潮、结尾的完整结构
3. 要有具体的场景描写、人物对话、心理活动
4. 使用方言词汇：俺、恁、咧、咋、中、啥等
"""

USER_PROMPT_TEMPLATE = """请为人生传记写一个小节：

## 基本信息
- 主人公: {protagonist_name}
- 章节: 第{chapter_num}章 《{chapter_title}》
- 小节: 第{section_num}节 《{section_title}》
- 时间段: {time_period}

## 小节摘要
{section_summary}

## 访谈原文参考
{interview_excerpt}

## 已有内容摘要
{context_summary}

## 写作要求
1. 字数必须达到5500字（5000-6000字之间）
2. 使用第一人称"俺"视角
3. 融入山东章丘方言
4. 包含具体场景描写和人物对话
5. 情感真挚但不煽情

请开始写作："""

CONTINUE_PROMPT = """上面的内容还不够长，目前只有{current_words}字，还差{remaining_words}字。

请继续写作，补充更多内容：
1. 可以扩展已有场景的细节
2. 可以增加人物对话
3. 可以补充心理活动描写
4. 可以增加环境氛围描写

直接续写，不要重复已有内容："""


# ========================================
# Coze API 客户端
# ========================================

class CozeClient:
    """Coze API 客户端"""
    
    def __init__(self, bot_id: str):
        self.bot_id = bot_id
        self.base_url = COZE_API_BASE
        self.headers = {
            "Authorization": f"Bearer {COZE_TOKEN}",
            "Content-Type": "application/json",
        }
        self.conversation_id = None
    
    async def create_conversation(self) -> str:
        """创建对话"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/v1/conversation/create",
                headers=self.headers,
                json={}
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("code") == 0:
                    self.conversation_id = data.get("data", {}).get("id")
                    return self.conversation_id
            print(f"{Colors.YELLOW}⚠️ 创建对话失败: {resp.text}{Colors.RESET}")
            return None
    
    async def chat(self, query: str, max_retries: int = 3) -> Optional[str]:
        """发送消息并获取回复"""
        if not self.conversation_id:
            await self.create_conversation()
        
        payload = {
            "bot_id": self.bot_id,
            "user_id": "user_test",
            "stream": True,
            "auto_save_history": True,
        }
        
        if self.conversation_id:
            payload["conversation_id"] = self.conversation_id
        
        # 添加 additional_messages
        payload["additional_messages"] = [
            {
                "role": "user",
                "content": query,
                "content_type": "text"
            }
        ]
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=300.0) as client:
                    async with client.stream(
                        "POST",
                        f"{self.base_url}/v3/chat",
                        headers=self.headers,
                        json=payload
                    ) as response:
                        if response.status_code != 200:
                            print(f"{Colors.RED}❌ API错误 (尝试 {attempt+1}/{max_retries}): {response.status_code}{Colors.RESET}")
                            continue
                        
                        full_content = ""
                        current_event = None
                        
                        async for line in response.aiter_lines():
                            line = line.strip()
                            if not line:
                                continue
                            
                            # Coze v3 格式: event:xxx 然后 data:{...}
                            if line.startswith("event:"):
                                current_event = line[6:].strip()
                            elif line.startswith("data:"):
                                try:
                                    data = json.loads(line[5:].strip())
                                    
                                    # 处理消息增量 - content直接在顶层
                                    if current_event == "conversation.message.delta":
                                        if data.get("type") == "answer":
                                            content = data.get("content", "")
                                            if content:
                                                full_content += content
                                    
                                    # 处理完成事件
                                    elif current_event == "conversation.message.completed":
                                        if data.get("type") == "answer":
                                            # 如果没有增量内容，使用完整消息
                                            if not full_content:
                                                full_content = data.get("content", "")
                                    
                                    elif current_event == "done":
                                        break
                                        
                                except json.JSONDecodeError:
                                    continue
                        
                        if full_content:
                            return full_content
                        
            except Exception as e:
                print(f"{Colors.RED}❌ 请求异常 (尝试 {attempt+1}/{max_retries}): {e}{Colors.RESET}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2)
        
        return None


# ========================================
# 模拟生成器 (备用)
# ========================================

class MockGenerator:
    """模拟生成器 - 用于演示"""
    
    def generate_section(self, section_info: Dict) -> str:
        """生成模拟内容"""
        title = section_info.get("title", "未命名")
        
        # 生成约5500字的模拟内容
        content = f"""# {title}

{self._generate_opening(section_info)}

{self._generate_development(section_info)}

{self._generate_climax(section_info)}

{self._generate_ending(section_info)}
"""
        return content
    
    def _generate_opening(self, info: Dict) -> str:
        """生成开头"""
        paragraphs = []
        for i in range(8):
            paragraphs.append(self._generate_paragraph(150))
        return "\n\n".join(paragraphs)
    
    def _generate_development(self, info: Dict) -> str:
        """生成发展"""
        paragraphs = []
        for i in range(20):
            paragraphs.append(self._generate_paragraph(180))
        return "\n\n".join(paragraphs)
    
    def _generate_climax(self, info: Dict) -> str:
        """生成高潮"""
        paragraphs = []
        for i in range(12):
            paragraphs.append(self._generate_paragraph(160))
        return "\n\n".join(paragraphs)
    
    def _generate_ending(self, info: Dict) -> str:
        """生成结尾"""
        paragraphs = []
        for i in range(6):
            paragraphs.append(self._generate_paragraph(140))
        return "\n\n".join(paragraphs)
    
    def _generate_paragraph(self, target_chars: int) -> str:
        """生成段落"""
        templates = [
            "那时候的日子虽然清苦，可俺们一家人过得和和美美的。",
            "俺爹常说，人活着就得勤快，不能让日子把人给压趴下了。",
            "村里的老人们都说俺娘是个能干的女人，针线活儿做得没得挑。",
            "每到过年的时候，俺们几个孩子都高兴得不得了。",
            "那口老井啊，承载了俺们整个村子几代人的记忆。",
            "俺小时候最盼望的就是跟着爹去赶集，能看到好多新鲜玩意儿。",
            "冬天的时候，俺们几个小伙伴就在村头的土坡上滑冰车。",
            "娘总是说，做人要本分，不能贪小便宜吃大亏。",
        ]
        import random
        result = random.choice(templates)
        while len(result) < target_chars:
            result += random.choice(templates)
        return result[:target_chars]


# ========================================
# 字数统计
# ========================================

def count_chinese_chars(text: str) -> int:
    """统计中文字符数"""
    return len(re.findall(r'[\u4e00-\u9fa5]', text))


# ========================================
# 主生成器
# ========================================

class BiographyGenerator:
    """传记生成器"""
    
    def __init__(self, use_api: bool = True):
        self.use_api = use_api
        self.coze_client = CozeClient(BOT_IDS["正文生成"]) if use_api else None
        self.mock_generator = MockGenerator()
        self.context = {
            "rolling_summary": "",
            "characters": {},
            "timeline": [],
        }
        self.stats = {
            "api_calls": 0,
            "total_words": 0,
            "sections_generated": 0,
        }
        self.generated_sections = []
    
    async def generate_section(self, chapter_info: Dict, section_info: Dict) -> Dict:
        """生成单个小节"""
        section_num = section_info["section_num"]
        section_title = section_info["title"]
        
        print(f"  {Colors.BLUE}📝 生成第{section_num}节: {section_title}{Colors.RESET}")
        
        start_time = time.time()
        
        if self.use_api and self.coze_client:
            content = await self._generate_with_api(chapter_info, section_info)
        else:
            content = self.mock_generator.generate_section(section_info)
        
        # 统计字数
        word_count = count_chinese_chars(content)
        duration = time.time() - start_time
        
        # 更新上下文
        self._update_context(section_title, content)
        
        print(f"    {Colors.GREEN}✓ 完成 ({word_count}字, {duration:.1f}s){Colors.RESET}")
        
        self.stats["sections_generated"] += 1
        self.stats["total_words"] += word_count
        
        return {
            "section_num": section_num,
            "title": section_title,
            "content": content,
            "word_count": word_count,
        }
    
    async def _generate_with_api(self, chapter_info: Dict, section_info: Dict) -> str:
        """使用API生成内容"""
        # 构建提示词
        prompt = USER_PROMPT_TEMPLATE.format(
            protagonist_name="鹤炜",
            chapter_num=chapter_info["chapter_num"],
            chapter_title=chapter_info["title"],
            section_num=section_info["section_num"],
            section_title=section_info["title"],
            time_period=chapter_info["time_period"],
            section_summary=section_info.get("summary", ""),
            interview_excerpt=TEST_INTERVIEW[:500],
            context_summary=self.context["rolling_summary"][:1000] or "这是第一节内容"
        )
        
        # 发送请求
        full_prompt = SYSTEM_PROMPT + "\n\n" + prompt
        content = await self.coze_client.chat(full_prompt)
        self.stats["api_calls"] += 1
        
        if not content:
            print(f"    {Colors.YELLOW}⚠️ API返回空，使用模拟数据{Colors.RESET}")
            return self.mock_generator.generate_section(section_info)
        
        # 检查字数
        word_count = count_chinese_chars(content)
        
        # 如果字数不够，请求续写
        retry_count = 0
        while word_count < MIN_WORDS and retry_count < 3:
            remaining = TARGET_WORDS - word_count
            continue_prompt = CONTINUE_PROMPT.format(
                current_words=word_count,
                remaining_words=remaining
            )
            
            print(f"    {Colors.YELLOW}⚠️ 字数不足({word_count}字)，请求续写...{Colors.RESET}")
            
            additional = await self.coze_client.chat(content + "\n\n" + continue_prompt)
            self.stats["api_calls"] += 1
            
            if additional:
                content += "\n\n" + additional
                word_count = count_chinese_chars(content)
            
            retry_count += 1
        
        return content
    
    def _update_context(self, section_title: str, content: str):
        """更新上下文"""
        # 简单的摘要更新
        summary = content[:500] if len(content) > 500 else content
        self.context["rolling_summary"] = (
            self.context["rolling_summary"] + f"\n[{section_title}]: {summary}"
        )[-3000:]  # 保持摘要长度
        
        self.context["timeline"].append({
            "title": section_title,
            "timestamp": datetime.now().isoformat()
        })
    
    async def generate_chapter(self, chapter_info: Dict) -> Dict:
        """生成一个章节"""
        chapter_num = chapter_info["chapter_num"]
        chapter_title = chapter_info["title"]
        
        print(f"\n{Colors.PURPLE}{'='*60}{Colors.RESET}")
        print(f"{Colors.CYAN}📖 第{chapter_num}章: {chapter_title}{Colors.RESET}")
        print(f"   时间段: {chapter_info['time_period']}")
        print(f"{Colors.PURPLE}{'='*60}{Colors.RESET}\n")
        
        sections = []
        for section_info in chapter_info["sections"]:
            section_data = await self.generate_section(chapter_info, section_info)
            sections.append(section_data)
            self.generated_sections.append(section_data)
            
            # 间隔
            await asyncio.sleep(1)
        
        chapter_words = sum(s["word_count"] for s in sections)
        
        print(f"\n{Colors.GREEN}✅ 第{chapter_num}章完成！共 {chapter_words} 字{Colors.RESET}")
        
        return {
            "chapter_num": chapter_num,
            "title": chapter_title,
            "time_period": chapter_info["time_period"],
            "sections": sections,
            "total_words": chapter_words,
        }
    
    def save_results(self, chapters: List[Dict]):
        """保存结果"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存JSON数据
        data = {
            "chapters": chapters,
            "context": self.context,
            "stats": self.stats,
            "generated_at": timestamp,
        }
        
        json_path = OUTPUT_DIR / f"final_data_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n{Colors.BLUE}💾 数据已保存: {json_path.name}{Colors.RESET}")
        
        # 生成HTML
        html_path = self.generate_html(chapters, timestamp)
        print(f"{Colors.BLUE}📖 电子书已生成: {html_path.name}{Colors.RESET}")
        
        return json_path, html_path
    
    def generate_html(self, chapters: List[Dict], timestamp: str) -> Path:
        """生成HTML电子书"""
        try:
            from ebook_book_style import generate_book_style_html
            html = generate_book_style_html(
                book_title="父亲的山河岁月",
                subtitle="一个普通人的不平凡一生",
                protagonist_name="鹤炜",
                chapters=chapters,
                context_summary=self.context.get("rolling_summary", "")
            )
        except ImportError:
            html = self._generate_simple_html(chapters)
        
        html_path = OUTPUT_DIR / f"final_book_{timestamp}.html"
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        
        return html_path
    
    def _generate_simple_html(self, chapters: List[Dict]) -> str:
        """生成简单HTML"""
        sections_html = ""
        for ch in chapters:
            sections_html += f"<h2>第{ch['chapter_num']}章 {ch['title']}</h2>"
            for sec in ch.get("sections", []):
                sections_html += f"<h3>{sec['section_num']}. {sec['title']}</h3>"
                content = sec.get("content", "").replace("\n", "</p><p>")
                sections_html += f"<div class='content'><p>{content}</p></div>"
        
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>父亲的山河岁月</title>
    <style>
        body {{ font-family: serif; max-width: 800px; margin: 0 auto; padding: 40px; line-height: 1.8; }}
        h2 {{ color: #8b4513; border-bottom: 2px solid #8b4513; padding-bottom: 10px; }}
        h3 {{ color: #654321; }}
        .content p {{ text-indent: 2em; }}
    </style>
</head>
<body>
    <h1>父亲的山河岁月</h1>
    {sections_html}
</body>
</html>"""


# ========================================
# 主函数
# ========================================

async def main():
    """主函数"""
    print(f"""
{Colors.CYAN}╔══════════════════════════════════════════════════════════════╗
║                                                                  ║
║   📖  人生传记AI生成系统 - 最终版                                 ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════╝{Colors.RESET}
""")
    
    # 检测API可用性 - 使用v3 chat接口测试
    print(f"{Colors.BLUE}🔍 检测Coze API...{Colors.RESET}")
    
    use_api = True
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            # 发送一个简单的测试请求到v3/chat
            test_payload = {
                "bot_id": BOT_IDS["正文生成"],
                "user_id": "api_test",
                "stream": False,
                "additional_messages": [
                    {"role": "user", "content": "测试", "content_type": "text"}
                ]
            }
            resp = await client.post(
                f"{COZE_API_BASE}/v3/chat",
                headers={"Authorization": f"Bearer {COZE_TOKEN}", "Content-Type": "application/json"},
                json=test_payload
            )
            if resp.status_code == 200:
                print(f"{Colors.GREEN}✓ API可用 (v3/chat){Colors.RESET}")
            else:
                print(f"{Colors.YELLOW}⚠️ API返回 {resp.status_code}，将使用模拟数据{Colors.RESET}")
                use_api = False
    except Exception as e:
        print(f"{Colors.YELLOW}⚠️ API连接失败: {e}{Colors.RESET}")
        use_api = False
    
    # 创建生成器
    generator = BiographyGenerator(use_api=use_api)
    
    # 生成第一章
    start_time = time.time()
    chapter_data = await generator.generate_chapter(CHAPTER_TEMPLATE)
    
    # 保存结果
    json_path, html_path = generator.save_results([chapter_data])
    
    # 统计
    duration = time.time() - start_time
    print(f"""
{Colors.PURPLE}{'='*60}{Colors.RESET}
{Colors.GREEN}🎉 生成完成！{Colors.RESET}

📊 统计:
   - 章节数: 1
   - 小节数: {generator.stats['sections_generated']}
   - 总字数: {generator.stats['total_words']:,}
   - API调用: {generator.stats['api_calls']} 次
   - 总耗时: {duration:.1f}s

📁 输出文件:
   - 数据: {json_path.name}
   - 电子书: {html_path.name}

🌐 预览: python3 -m http.server 8080 --directory output
{Colors.PURPLE}{'='*60}{Colors.RESET}
""")


if __name__ == "__main__":
    asyncio.run(main())

