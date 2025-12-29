#!/usr/bin/env python3
"""
真实AI内容生成服务
直接调用Coze Chat API生成传记内容
"""

import json
import time
import asyncio
from typing import Dict, List, Optional, Generator
from dataclasses import dataclass
import httpx

from config import COZE_TOKEN, COZE_BASE_URL
from prompts_optimized import get_prompt
from chapter_templates import get_chapter_template, get_section_template


# ========================================
# 配置
# ========================================

# 已创建的Bot ID（从bots_created.json读取）
BOT_IDS = {
    "info_extract": "7588148844845400107",
    "global_settings": "7588148664242520083", 
    "chapter_outline": "7588148783465316379",
    "section_outline": "7588148687755837483",
    "content_generate": "7588147802375979042",  # 核心：正文生成
    "summary_update": "7588148687755886635",
    "preface_epilogue": "7588148333752582178"
}


@dataclass
class AIResponse:
    """AI响应"""
    content: str
    success: bool
    error: Optional[str] = None
    tokens_used: int = 0
    duration: float = 0


# ========================================
# Coze Chat 服务
# ========================================

class CozeChatService:
    """Coze Chat API 服务"""
    
    def __init__(self, token: str = None):
        self.token = token or COZE_TOKEN
        self.base_url = COZE_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        self.user_id = "biography_user_001"
        self.timeout = 300  # 5分钟超时
    
    async def chat(self, bot_id: str, message: str, 
                   stream: bool = False) -> AIResponse:
        """
        发起对话
        
        Args:
            bot_id: Bot ID
            message: 用户消息
            stream: 是否流式返回
        
        Returns:
            AIResponse
        """
        start_time = time.time()
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # 发起对话
                response = await client.post(
                    f"{self.base_url}/v3/chat",
                    headers=self.headers,
                    json={
                        "bot_id": bot_id,
                        "user_id": self.user_id,
                        "stream": stream,
                        "auto_save_history": False,
                        "additional_messages": [
                            {
                                "role": "user",
                                "content": message,
                                "content_type": "text"
                            }
                        ]
                    }
                )
                
                result = response.json()
                duration = time.time() - start_time
                
                # 检查响应
                if response.status_code != 200:
                    return AIResponse(
                        content="",
                        success=False,
                        error=f"HTTP {response.status_code}: {result.get('msg', 'Unknown')}",
                        duration=duration
                    )
                
                if result.get("code") != 0:
                    return AIResponse(
                        content="",
                        success=False,
                        error=f"API Error: {result.get('msg', 'Unknown')}",
                        duration=duration
                    )
                
                # 获取对话信息
                data = result.get("data", {})
                conversation_id = data.get("conversation_id", "")
                chat_id = data.get("id", "")
                
                # 等待对话完成并获取结果
                content = await self._wait_for_response(conversation_id, chat_id)
                
                return AIResponse(
                    content=content,
                    success=True,
                    duration=time.time() - start_time
                )
                
        except httpx.TimeoutException:
            return AIResponse(
                content="",
                success=False,
                error="Request timeout",
                duration=time.time() - start_time
            )
        except Exception as e:
            return AIResponse(
                content="",
                success=False,
                error=str(e),
                duration=time.time() - start_time
            )
    
    async def _wait_for_response(self, conversation_id: str, 
                                  chat_id: str,
                                  max_wait: int = 300) -> str:
        """等待对话响应"""
        start_time = time.time()
        
        while True:
            try:
                async with httpx.AsyncClient(timeout=60) as client:
                    # 查询对话状态
                    response = await client.get(
                        f"{self.base_url}/v3/chat/retrieve",
                        headers=self.headers,
                        params={
                            "conversation_id": conversation_id,
                            "chat_id": chat_id
                        }
                    )
                    
                    result = response.json()
                    
                    if result.get("code") != 0:
                        await asyncio.sleep(2)
                        continue
                    
                    data = result.get("data", {})
                    status = data.get("status", "")
                    
                    if status == "completed":
                        # 获取消息列表
                        return await self._get_assistant_message(conversation_id, chat_id)
                    elif status == "failed":
                        return f"对话失败: {data.get('last_error', {}).get('msg', 'Unknown')}"
                    
                    # 继续等待
                    if time.time() - start_time > max_wait:
                        return "等待超时"
                    
                    await asyncio.sleep(2)
                    
            except Exception as e:
                if time.time() - start_time > max_wait:
                    return f"等待错误: {e}"
                await asyncio.sleep(2)
    
    async def _get_assistant_message(self, conversation_id: str, 
                                      chat_id: str) -> str:
        """获取助手消息"""
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.get(
                    f"{self.base_url}/v3/chat/message/list",
                    headers=self.headers,
                    params={
                        "conversation_id": conversation_id,
                        "chat_id": chat_id
                    }
                )
                
                result = response.json()
                
                if result.get("code") != 0:
                    return ""
                
                messages = result.get("data", [])
                
                # 找到助手的回复
                for msg in messages:
                    if msg.get("role") == "assistant" and msg.get("type") == "answer":
                        return msg.get("content", "")
                
                return ""
                
        except Exception as e:
            return f"获取消息错误: {e}"


# ========================================
# 传记生成服务
# ========================================

class BiographyAIService:
    """传记AI生成服务"""
    
    def __init__(self, token: str = None):
        self.chat_service = CozeChatService(token)
        self.bot_ids = BOT_IDS
    
    async def generate_section_content(self, 
                                        chapter_num: int,
                                        section_num: int,
                                        protagonist_info: str,
                                        context_summary: str = "",
                                        previous_content: str = "") -> AIResponse:
        """
        生成单节内容
        
        Args:
            chapter_num: 章节号
            section_num: 子节号
            protagonist_info: 主人公信息
            context_summary: 上下文摘要
            previous_content: 上一节内容（用于衔接）
        
        Returns:
            AIResponse
        """
        # 获取模板
        chapter = get_chapter_template(chapter_num)
        section = get_section_template(chapter_num, section_num)
        
        # 构建提示词
        prompt = f"""# 传记正文生成任务

## 基本信息
- 章节：第{chapter_num}章《{chapter.title}》
- 子节：第{section_num}节《{section.title}》
- 时间段：{chapter.time_period}
- 章节主题：{chapter.theme}
- 情感弧线：{chapter.emotional_arc}

## 子节详情
- 类型：{section.type}
- 时间提示：{section.time_hint}
- 地点：{section.location}
- 人物：{', '.join(section.characters)}
- 核心事件：{section.core_event}
- 情感基调：{section.emotional_tone}

## 主人公信息
{protagonist_info}

## 上下文摘要
{context_summary or "这是本章第一节，无需参考上文"}

## 上一节末尾（用于衔接）
{previous_content[-500:] if previous_content else "这是本章第一节"}

## 写作要求

### 字数要求【必须严格遵守】
- 最低字数：5000字
- 理想字数：5500字
- 最高字数：6000字

### 结构要求
1. 开篇（800-1000字）：场景切入，引人入胜
2. 发展（2000-2500字）：事件展开，细节丰富
3. 高潮/转折（1000-1500字）：情感爆发或重要转折
4. 收尾（500-800字）：余韵悠长，承上启下

### 写作风格
- 第一人称叙述
- 口语化，保留方言特色
- 情感克制，让细节说话
- 五感描写齐全
- 对话占比30%-40%

### 输出格式
直接输出正文内容，用 * * * 分隔场景。

请开始创作：
"""
        
        # 调用AI
        bot_id = self.bot_ids.get("content_generate", "")
        
        if not bot_id:
            return AIResponse(
                content="",
                success=False,
                error="正文生成Bot未配置"
            )
        
        return await self.chat_service.chat(bot_id, prompt)
    
    async def extract_protagonist_info(self, 
                                        interview_text: str,
                                        protagonist_name: str,
                                        protagonist_type: str) -> AIResponse:
        """提取主人公信息"""
        prompt = get_prompt(
            "info_extract",
            protagonist_type=protagonist_type,
            protagonist_name=protagonist_name,
            protagonist_age=58,
            interview_text=interview_text
        )
        
        bot_id = self.bot_ids.get("info_extract", "")
        
        if not bot_id:
            return AIResponse(
                content="",
                success=False,
                error="信息提取Bot未配置"
            )
        
        return await self.chat_service.chat(bot_id, prompt)
    
    async def generate_chapter_outline(self, 
                                         protagonist_info: str) -> AIResponse:
        """生成章节大纲"""
        prompt = get_prompt(
            "chapter_outline",
            protagonist_info=protagonist_info,
            global_settings="基于主人公信息生成8章大纲"
        )
        
        bot_id = self.bot_ids.get("chapter_outline", "")
        
        if not bot_id:
            return AIResponse(
                content="",
                success=False,
                error="章节大纲Bot未配置"
            )
        
        return await self.chat_service.chat(bot_id, prompt)
    
    async def update_summary(self, 
                              new_content: str,
                              previous_summary: str) -> AIResponse:
        """更新摘要"""
        prompt = get_prompt(
            "summary_update",
            new_content=new_content,
            previous_summary=previous_summary or "这是第一节，无历史摘要"
        )
        
        bot_id = self.bot_ids.get("summary_update", "")
        
        if not bot_id:
            return AIResponse(
                content="",
                success=False,
                error="摘要更新Bot未配置"
            )
        
        return await self.chat_service.chat(bot_id, prompt)


# ========================================
# 完整传记生成器
# ========================================

class RealBiographyGenerator:
    """真实AI传记生成器"""
    
    def __init__(self, token: str = None):
        self.ai_service = BiographyAIService(token)
        self.protagonist_info = ""
        self.rolling_summary = ""
        self.chapters = []
    
    async def generate_chapter(self, 
                                chapter_num: int,
                                protagonist_info: str,
                                progress_callback=None) -> Dict:
        """
        生成一整章内容
        
        Args:
            chapter_num: 章节号
            protagonist_info: 主人公信息
            progress_callback: 进度回调
        
        Returns:
            章节数据
        """
        from chapter_templates import get_chapter_template
        
        chapter_template = get_chapter_template(chapter_num)
        
        chapter_data = {
            "title": chapter_template.title,
            "time_period": chapter_template.time_period,
            "sections": []
        }
        
        previous_content = ""
        
        for i, section_template in enumerate(chapter_template.sections):
            section_num = i + 1
            
            if progress_callback:
                progress_callback(
                    progress=int((section_num / len(chapter_template.sections)) * 100),
                    stage=f"第{chapter_num}章",
                    message=f"正在生成第{section_num}节《{section_template.title}》..."
                )
            
            # 生成内容
            response = await self.ai_service.generate_section_content(
                chapter_num=chapter_num,
                section_num=section_num,
                protagonist_info=protagonist_info,
                context_summary=self.rolling_summary,
                previous_content=previous_content
            )
            
            if response.success:
                content = response.content
                
                # 更新摘要
                summary_response = await self.ai_service.update_summary(
                    content, self.rolling_summary
                )
                if summary_response.success:
                    self.rolling_summary = summary_response.content
                
                previous_content = content
            else:
                # 使用模拟内容
                content = self._generate_mock_content(section_template.title, section_num)
            
            chapter_data["sections"].append({
                "title": section_template.title,
                "content": content,
                "word_count": len(content),
                "ai_generated": response.success
            })
        
        return chapter_data
    
    def _generate_mock_content(self, title: str, section_num: int) -> str:
        """生成模拟内容（当AI不可用时）"""
        from generate_full_chapter1 import generate_mock_section
        return generate_mock_section(title, section_num, 1)


# ========================================
# 测试函数
# ========================================

async def test_ai_service():
    """测试AI服务"""
    print("=" * 50)
    print("真实AI服务测试")
    print("=" * 50)
    
    service = CozeChatService()
    
    # 测试正文生成Bot
    bot_id = BOT_IDS.get("content_generate", "")
    
    if bot_id:
        print(f"\n测试Bot: {bot_id}")
        
        response = await service.chat(
            bot_id,
            "请用100字描述一个雪夜出生的场景。"
        )
        
        if response.success:
            print(f"✅ 成功！({response.duration:.1f}秒)")
            print(f"内容: {response.content[:200]}...")
        else:
            print(f"❌ 失败: {response.error}")
    else:
        print("❌ Bot未配置")
    
    print("\n提示：请确保Bot已发布到'Agent as API'通道")


if __name__ == "__main__":
    asyncio.run(test_ai_service())

