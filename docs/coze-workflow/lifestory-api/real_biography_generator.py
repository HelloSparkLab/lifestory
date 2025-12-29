#!/usr/bin/env python3
"""
真实AI传记生成器
必须使用Coze API，不允许降级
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

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Bot ID 配置
BOT_IDS = {
    "info_extract": "7588148844845400107",
    "global_settings": "7588148664242520083",
    "chapter_outline": "7588148783465316379",
    "section_outline": "7588148687755837483",
    "content_generate": "7588147802375979042",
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
    api_calls: int = 0
    start_time: float = field(default_factory=time.time)
    
    # 豆包模型定价 (元/千token)
    INPUT_PRICE = 0.0008 * 7.2   # ¥0.00576/千token
    OUTPUT_PRICE = 0.002 * 7.2   # ¥0.0144/千token
    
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
    """Coze Chat API 客户端 - 必须成功，不允许降级"""
    
    def __init__(self, token: str = None):
        self.token = token or COZE_TOKEN
        self.base_url = COZE_API_BASE
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        self.user_id = "biography_user_001"
        self.cost_tracker = CostTracker()
    
    async def chat(self, bot_id: str, message: str, 
                   max_retries: int = 3) -> str:
        """
        发起对话 - 必须成功返回
        
        Raises:
            Exception: 如果API调用失败
        """
        for attempt in range(max_retries):
            try:
                content = await self._do_chat(bot_id, message)
                if content:
                    return content
            except Exception as e:
                print(f"   ⚠️ 尝试 {attempt + 1}/{max_retries} 失败: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # 指数退避
        
        raise Exception(f"API调用失败，已重试{max_retries}次")
    
    async def _do_chat(self, bot_id: str, message: str) -> str:
        """执行单次对话（流式响应）"""
        async with httpx.AsyncClient(timeout=300) as client:
            # 发起流式对话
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
                
                # 收集流式响应 (SSE格式: event:xxx\ndata:xxx\n\n)
                full_content = ""
                current_event = ""
                
                async for line in response.aiter_lines():
                    line = line.strip()
                    if not line:
                        continue
                    
                    # 解析事件类型
                    if line.startswith("event:"):
                        current_event = line[6:].strip()
                        continue
                    
                    # 解析数据
                    if line.startswith("data:"):
                        try:
                            data_str = line[5:].strip()
                            if data_str == "[DONE]":
                                break
                            
                            data = json.loads(data_str)
                            
                            # 根据事件类型处理
                            if current_event == "conversation.message.delta":
                                # 增量内容
                                if data.get("role") == "assistant" and data.get("type") == "answer":
                                    content = data.get("content", "")
                                    full_content += content
                            
                            elif current_event == "conversation.message.completed":
                                # 完整消息（备用）
                                if data.get("role") == "assistant" and data.get("type") == "answer":
                                    # 不覆盖，因为增量已经完整
                                    pass
                            
                            elif current_event == "conversation.chat.completed":
                                # 对话完成，记录使用量
                                usage = data.get("usage", {})
                                self.cost_tracker.add_call(
                                    usage.get("token_count", usage.get("input_count", 0)),
                                    usage.get("output_count", 0)
                                )
                            
                            elif current_event == "conversation.chat.failed":
                                # 对话失败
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
    """上下文管理器 - 保持连贯性"""
    
    def __init__(self):
        self.protagonist_info = ""
        self.global_settings = ""
        self.chapter_outline = ""
        self.rolling_summary = ""
        self.previous_content = ""
        self.characters = {}  # 人物追踪
        self.timeline = []    # 时间线
        self.key_events = []  # 关键事件
    
    def update_after_section(self, content: str, summary: str):
        """更新上下文"""
        self.previous_content = content[-2000:] if len(content) > 2000 else content
        self.rolling_summary = summary
    
    def get_context_for_section(self, chapter: int, section: int) -> str:
        """获取子节生成的上下文"""
        context = f"""
## 已有上下文

### 滚动摘要
{self.rolling_summary or "这是第一节，无历史摘要"}

### 上一节末尾（用于衔接）
{self.previous_content[-500:] if self.previous_content else "这是本章第一节"}

### 关键人物
{json.dumps(self.characters, ensure_ascii=False, indent=2) if self.characters else "待提取"}

### 时间线
{json.dumps(self.timeline[-5:], ensure_ascii=False) if self.timeline else "待记录"}
"""
        return context


# ========================================
# 真实传记生成器
# ========================================

class RealBiographyGenerator:
    """真实AI传记生成器 - 必须使用API"""
    
    def __init__(self):
        self.chat = CozeChat()
        self.context = ContextManager()
        self.chapters = []
    
    async def generate_chapter(self, chapter_num: int, 
                                protagonist_info: str) -> Dict:
        """生成一整章"""
        from chapter_templates import get_chapter_template
        
        template = get_chapter_template(chapter_num)
        
        print(f"\n{'='*60}")
        print(f"📖 第{chapter_num}章: {template.title}")
        print(f"   时间段: {template.time_period}")
        print(f"{'='*60}")
        
        chapter_data = {
            "chapter_num": chapter_num,
            "title": template.title,
            "time_period": template.time_period,
            "sections": []
        }
        
        for i, section_template in enumerate(template.sections[:10]):
            section_num = i + 1
            print(f"\n📝 生成第{section_num}节: {section_template.title}")
            
            # 构建提示词
            prompt = self._build_section_prompt(
                chapter_num, section_num,
                template, section_template,
                protagonist_info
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
            
            print(f"   ✅ 完成! 字数: {word_count:,}, 耗时: {duration:.1f}s")
            
            # 更新摘要
            print(f"   📋 更新上下文摘要...")
            summary = await self._update_summary(content)
            self.context.update_after_section(content, summary)
            
            chapter_data["sections"].append({
                "section_num": section_num,
                "title": section_template.title,
                "content": content,
                "word_count": word_count
            })
        
        return chapter_data
    
    def _build_section_prompt(self, chapter_num: int, section_num: int,
                               chapter, section, protagonist_info: str) -> str:
        """构建子节生成提示词"""
        context = self.context.get_context_for_section(chapter_num, section_num)
        
        return f"""# 人生传记正文生成任务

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

## 写作要求

### 字数要求【必须严格遵守】
- 最低字数：5000字
- 理想字数：5500字
- 最高字数：6000字

### 叙事风格
- 第一人称叙述（"我"）
- 口语化表达，保留方言特色
- 情感真挚但不煽情
- 细节丰富，五感描写

### 结构要求
1. 开篇（800-1000字）：场景切入，设置悬念或氛围
2. 发展（2000-2500字）：事件展开，人物互动，细节描写
3. 高潮/转折（1000-1500字）：情感爆发或关键事件
4. 收尾（500-800字）：情感沉淀，承上启下

### 对话要求
- 对话占比30%-40%
- 对话要有地方特色
- 体现人物性格

### 场景分隔
- 用 * * * 分隔不同场景

请开始创作（直接输出正文，不要解释）：
"""

    async def _update_summary(self, content: str) -> str:
        """更新滚动摘要"""
        prompt = f"""请为以下传记段落生成一个简洁的摘要（200字以内），
用于帮助后续章节保持连贯性。

重点提取：
1. 主要事件
2. 出现的人物
3. 情感基调
4. 时间线索

段落内容：
{content[:3000]}

请直接输出摘要：
"""
        
        try:
            summary = await self.chat.chat(
                BOT_IDS["summary_update"],
                prompt
            )
            return summary
        except:
            # 摘要失败不影响主流程
            return content[:200] + "..."
    
    def get_cost_stats(self) -> Dict:
        """获取成本统计"""
        return self.chat.cost_tracker.get_stats()


# ========================================
# 书本样式 HTML 生成器
# ========================================

def generate_book_html(chapters: List[Dict], 
                       protagonist_name: str,
                       cost_stats: Dict) -> str:
    """生成真实书本翻页效果的HTML"""
    
    # 生成章节内容
    pages_html = ""
    page_num = 1
    
    # 封面页
    pages_html += f"""
        <div class="page" data-page="{page_num}">
            <div class="page-inner cover-page">
                <div class="book-badge">人生回忆录</div>
                <h1 class="book-title">爸爸的山河岁月</h1>
                <p class="book-subtitle">一个普通人的不平凡人生</p>
                <div class="author-info">
                    <div class="author-avatar">{protagonist_name[0]}</div>
                    <span>{protagonist_name} 口述</span>
                </div>
                <div class="book-stats">
                    <div class="stat"><span class="stat-value">{len(chapters)}</span><span class="stat-label">章节</span></div>
                    <div class="stat"><span class="stat-value">{sum(len(ch['sections']) for ch in chapters)}</span><span class="stat-label">小节</span></div>
                    <div class="stat"><span class="stat-value">{sum(sum(s['word_count'] for s in ch['sections']) for ch in chapters)//10000}万+</span><span class="stat-label">字数</span></div>
                </div>
            </div>
        </div>
    """
    page_num += 1
    
    # 成本统计页
    pages_html += f"""
        <div class="page" data-page="{page_num}">
            <div class="page-inner stats-page">
                <h2>📊 生成统计</h2>
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-icon">🤖</div>
                        <div class="stat-value">{cost_stats['api_calls']}</div>
                        <div class="stat-label">API调用次数</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon">📝</div>
                        <div class="stat-value">{cost_stats['total_tokens']:,}</div>
                        <div class="stat-label">总Token数</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon">💰</div>
                        <div class="stat-value">¥{cost_stats['cost_cny']}</div>
                        <div class="stat-label">总成本</div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon">⏱️</div>
                        <div class="stat-value">{cost_stats['duration_seconds']}s</div>
                        <div class="stat-label">总耗时</div>
                    </div>
                </div>
                <p class="stats-note">所有内容均由 Coze AI 真实生成</p>
            </div>
        </div>
    """
    page_num += 1
    
    # 章节内容页
    for chapter in chapters:
        # 章节标题页
        pages_html += f"""
            <div class="page" data-page="{page_num}">
                <div class="page-inner chapter-title-page">
                    <div class="chapter-number">第{chapter['chapter_num']}章</div>
                    <h2 class="chapter-title">{chapter['title']}</h2>
                    <p class="chapter-period">{chapter['time_period']}</p>
                    <div class="chapter-toc">
                        {''.join(f'<div class="toc-item">{s["section_num"]}. {s["title"]}</div>' for s in chapter['sections'])}
                    </div>
                </div>
            </div>
        """
        page_num += 1
        
        # 子节内容页
        for section in chapter["sections"]:
            content = section["content"]
            
            # 分割内容为多页（每页约800字）
            paragraphs = content.split('\n\n')
            current_page_content = ""
            char_count = 0
            
            for para in paragraphs:
                if char_count + len(para) > 800 and current_page_content:
                    # 输出当前页
                    pages_html += f"""
                        <div class="page" data-page="{page_num}">
                            <div class="page-inner content-page">
                                <div class="page-header">
                                    <span>第{chapter['chapter_num']}章 · {section['title']}</span>
                                </div>
                                <div class="page-content">
                                    {format_content(current_page_content)}
                                </div>
                                <div class="page-footer">
                                    <span class="page-number">{page_num}</span>
                                </div>
                            </div>
                        </div>
                    """
                    page_num += 1
                    current_page_content = para
                    char_count = len(para)
                else:
                    current_page_content += "\n\n" + para if current_page_content else para
                    char_count += len(para)
            
            # 最后一页
            if current_page_content:
                pages_html += f"""
                    <div class="page" data-page="{page_num}">
                        <div class="page-inner content-page">
                            <div class="page-header">
                                <span>第{chapter['chapter_num']}章 · {section['title']}</span>
                            </div>
                            <div class="page-content">
                                {format_content(current_page_content)}
                            </div>
                            <div class="page-footer">
                                <span class="page-number">{page_num}</span>
                            </div>
                        </div>
                    </div>
                """
                page_num += 1
    
    total_pages = page_num - 1
    
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>爸爸的山河岁月 | 电子书</title>
    <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --page-width: 700px;
            --page-height: 900px;
            --bg-paper: #f8f5f0;
            --text-color: #2c2c2c;
            --accent: #8b4513;
            --gold: #c9a96e;
        }}
        
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        
        body {{
            font-family: 'Noto Serif SC', serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 40px 20px;
        }}
        
        .book-container {{
            perspective: 2000px;
            width: var(--page-width);
        }}
        
        .book {{
            position: relative;
            width: 100%;
            height: var(--page-height);
            transform-style: preserve-3d;
        }}
        
        .page {{
            position: absolute;
            width: 100%;
            height: 100%;
            background: var(--bg-paper);
            border-radius: 0 8px 8px 0;
            box-shadow: 
                0 0 20px rgba(0,0,0,0.3),
                inset -2px 0 10px rgba(0,0,0,0.1);
            transition: transform 0.6s ease;
            transform-origin: left center;
            backface-visibility: hidden;
            display: none;
        }}
        
        .page.active {{
            display: block;
            z-index: 10;
        }}
        
        .page.prev {{
            display: block;
            z-index: 5;
        }}
        
        .page.flipping {{
            transform: rotateY(-180deg);
        }}
        
        .page-inner {{
            padding: 50px;
            height: 100%;
            display: flex;
            flex-direction: column;
        }}
        
        /* 封面样式 */
        .cover-page {{
            background: linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%);
            color: #fff;
            justify-content: center;
            align-items: center;
            text-align: center;
        }}
        
        .book-badge {{
            background: var(--gold);
            color: #1a1a1a;
            padding: 8px 20px;
            border-radius: 20px;
            font-size: 0.9rem;
            margin-bottom: 30px;
        }}
        
        .book-title {{
            font-size: 2.8rem;
            color: var(--gold);
            letter-spacing: 0.15em;
            margin-bottom: 15px;
        }}
        
        .book-subtitle {{
            color: #aaa;
            font-size: 1.1rem;
            margin-bottom: 40px;
        }}
        
        .author-info {{
            display: flex;
            align-items: center;
            gap: 15px;
            margin-bottom: 40px;
        }}
        
        .author-avatar {{
            width: 50px;
            height: 50px;
            background: var(--gold);
            color: #1a1a1a;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.5rem;
            font-weight: bold;
        }}
        
        .book-stats {{
            display: flex;
            gap: 40px;
        }}
        
        .book-stats .stat {{
            text-align: center;
        }}
        
        .book-stats .stat-value {{
            display: block;
            font-size: 2rem;
            color: var(--gold);
        }}
        
        .book-stats .stat-label {{
            font-size: 0.8rem;
            color: #888;
        }}
        
        /* 统计页样式 */
        .stats-page {{
            justify-content: center;
            align-items: center;
        }}
        
        .stats-page h2 {{
            color: var(--accent);
            margin-bottom: 30px;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .stat-card {{
            background: #fff;
            padding: 25px;
            border-radius: 12px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        
        .stat-card .stat-icon {{
            font-size: 2rem;
            margin-bottom: 10px;
        }}
        
        .stat-card .stat-value {{
            font-size: 1.8rem;
            color: var(--accent);
            font-weight: bold;
        }}
        
        .stat-card .stat-label {{
            color: #666;
            font-size: 0.85rem;
        }}
        
        .stats-note {{
            color: #888;
            font-size: 0.9rem;
        }}
        
        /* 章节标题页 */
        .chapter-title-page {{
            justify-content: center;
            align-items: center;
            text-align: center;
        }}
        
        .chapter-number {{
            color: var(--gold);
            font-size: 1rem;
            letter-spacing: 0.3em;
            margin-bottom: 20px;
        }}
        
        .chapter-title {{
            font-size: 2.2rem;
            color: var(--accent);
            margin-bottom: 15px;
        }}
        
        .chapter-period {{
            color: #888;
            margin-bottom: 40px;
        }}
        
        .chapter-toc {{
            text-align: left;
            max-width: 300px;
        }}
        
        .toc-item {{
            padding: 8px 0;
            border-bottom: 1px solid #eee;
            color: #666;
            font-size: 0.9rem;
        }}
        
        /* 内容页 */
        .content-page {{
            background: var(--bg-paper);
        }}
        
        .page-header {{
            color: #888;
            font-size: 0.85rem;
            padding-bottom: 20px;
            border-bottom: 1px solid #ddd;
            margin-bottom: 30px;
        }}
        
        .page-content {{
            flex: 1;
            font-size: 1.05rem;
            line-height: 2;
            color: var(--text-color);
            overflow: hidden;
        }}
        
        .page-content p {{
            text-indent: 2em;
            margin-bottom: 1em;
        }}
        
        .page-content .dialogue {{
            padding-left: 1em;
            border-left: 3px solid var(--gold);
            margin: 1em 0;
            font-style: italic;
        }}
        
        .page-content .scene-break {{
            text-align: center;
            color: var(--gold);
            margin: 2em 0;
            letter-spacing: 0.5em;
        }}
        
        .page-footer {{
            padding-top: 20px;
            border-top: 1px solid #ddd;
            text-align: center;
        }}
        
        .page-number {{
            color: #888;
            font-size: 0.9rem;
        }}
        
        /* 导航控制 */
        .nav-controls {{
            position: fixed;
            bottom: 30px;
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            gap: 20px;
            z-index: 100;
        }}
        
        .nav-btn {{
            width: 50px;
            height: 50px;
            border-radius: 50%;
            border: none;
            background: var(--gold);
            color: #1a1a1a;
            font-size: 1.5rem;
            cursor: pointer;
            transition: all 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        
        .nav-btn:hover {{
            transform: scale(1.1);
            box-shadow: 0 5px 20px rgba(201, 169, 110, 0.4);
        }}
        
        .nav-btn:disabled {{
            opacity: 0.3;
            cursor: not-allowed;
        }}
        
        .page-indicator {{
            position: fixed;
            bottom: 30px;
            right: 30px;
            background: rgba(0,0,0,0.7);
            color: #fff;
            padding: 10px 20px;
            border-radius: 20px;
            font-size: 0.9rem;
        }}
    </style>
</head>
<body>
    <div class="book-container">
        <div class="book" id="book">
            {pages_html}
        </div>
    </div>
    
    <div class="nav-controls">
        <button class="nav-btn" id="prevBtn" onclick="prevPage()">←</button>
        <button class="nav-btn" id="nextBtn" onclick="nextPage()">→</button>
    </div>
    
    <div class="page-indicator">
        <span id="currentPage">1</span> / <span id="totalPages">{total_pages}</span>
    </div>
    
    <script>
        let currentPage = 1;
        const totalPages = {total_pages};
        const pages = document.querySelectorAll('.page');
        
        function showPage(pageNum) {{
            pages.forEach((page, index) => {{
                const pNum = parseInt(page.dataset.page);
                page.classList.remove('active', 'prev', 'flipping');
                
                if (pNum === pageNum) {{
                    page.classList.add('active');
                }} else if (pNum === pageNum - 1) {{
                    page.classList.add('prev');
                }}
            }});
            
            document.getElementById('currentPage').textContent = pageNum;
            document.getElementById('prevBtn').disabled = pageNum <= 1;
            document.getElementById('nextBtn').disabled = pageNum >= totalPages;
        }}
        
        function nextPage() {{
            if (currentPage < totalPages) {{
                const currentPageEl = document.querySelector('.page.active');
                currentPageEl.classList.add('flipping');
                
                setTimeout(() => {{
                    currentPage++;
                    showPage(currentPage);
                }}, 300);
            }}
        }}
        
        function prevPage() {{
            if (currentPage > 1) {{
                currentPage--;
                showPage(currentPage);
            }}
        }}
        
        // 键盘导航
        document.addEventListener('keydown', (e) => {{
            if (e.key === 'ArrowRight') nextPage();
            if (e.key === 'ArrowLeft') prevPage();
        }});
        
        // 初始化
        showPage(1);
    </script>
</body>
</html>
"""


def format_content(text: str) -> str:
    """格式化内容为HTML"""
    lines = text.strip().split('\n')
    html = ""
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # 场景分隔符
        if line == "* * *" or line == "***":
            html += '<div class="scene-break">* * *</div>'
        # 对话
        elif line.startswith('"') or line.startswith('"') or line.startswith('「'):
            html += f'<p class="dialogue">{line}</p>'
        # 标题
        elif line.startswith('#'):
            continue  # 跳过标题
        # 普通段落
        else:
            html += f'<p>{line}</p>'
    
    return html


# ========================================
# 主函数
# ========================================

async def main():
    print("=" * 60)
    print("📚 真实AI传记生成器")
    print("   使用 Coze API 生成，不允许降级")
    print("=" * 60)
    
    # 主人公信息
    protagonist_info = """
姓名：于永乐
出生：1966年腊月二十三，山东章丘于家庄
家庭：父亲于德山（庄稼人），母亲李氏，两个姐姐
性格：朴实、勤劳、有韧性
经历：农村童年→进城打工→工厂工人→下岗→货运创业
"""
    
    generator = RealBiographyGenerator()
    
    try:
        # 生成第一章（测试）
        chapter = await generator.generate_chapter(1, protagonist_info)
        
        # 获取统计
        stats = generator.get_cost_stats()
        
        print("\n" + "=" * 60)
        print("📊 生成统计")
        print("=" * 60)
        print(f"   API调用: {stats['api_calls']} 次")
        print(f"   总Token: {stats['total_tokens']:,}")
        print(f"   总成本: ¥{stats['cost_cny']}")
        print(f"   总耗时: {stats['duration_seconds']}s")
        
        # 生成HTML
        print("\n📖 生成电子书HTML...")
        html = generate_book_html([chapter], "于永乐", stats)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        html_path = OUTPUT_DIR / f"real_ai_book_{timestamp}.html"
        
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"   ✅ 已保存: {html_path}")
        
        # 保存JSON数据
        json_path = OUTPUT_DIR / f"real_ai_data_{timestamp}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump({
                "chapters": [chapter],
                "stats": stats,
                "generated_at": timestamp
            }, f, ensure_ascii=False, indent=2)
        
        print(f"   ✅ 数据: {json_path}")
        
        print("\n🎉 生成完成！")
        
    except Exception as e:
        print(f"\n❌ 生成失败: {e}")
        print("\n请确保:")
        print("  1. Bot 已发布到 'Agent as API' 通道")
        print("  2. API Token 有效")
        print("  3. 网络连接正常")
        raise


if __name__ == "__main__":
    asyncio.run(main())

