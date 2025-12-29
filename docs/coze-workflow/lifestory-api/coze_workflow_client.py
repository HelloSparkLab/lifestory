#!/usr/bin/env python3
"""
Coze 工作流 API 客户端
实现对 Coze 工作流的调用
"""

import json
import time
import httpx
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum

from config import COZE_TOKEN, COZE_BASE_URL


# ========================================
# 配置和常量
# ========================================

class WorkflowStatus(Enum):
    """工作流状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class WorkflowResult:
    """工作流结果"""
    workflow_id: str
    run_id: str
    status: WorkflowStatus
    output: Dict
    error: Optional[str] = None
    duration: float = 0


# ========================================
# Coze 工作流客户端
# ========================================

class CozeWorkflowClient:
    """Coze 工作流 API 客户端"""
    
    def __init__(self, token: str = None, base_url: str = None):
        self.token = token or COZE_TOKEN
        self.base_url = (base_url or COZE_BASE_URL).rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        self.timeout = 600  # 10分钟超时
    
    async def run_workflow(self, workflow_id: str, 
                           parameters: Dict[str, Any],
                           is_async: bool = False) -> WorkflowResult:
        """
        运行工作流
        
        Args:
            workflow_id: 工作流ID
            parameters: 输入参数
            is_async: 是否异步执行
        
        Returns:
            WorkflowResult
        """
        start_time = time.time()
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # 发起请求
                response = await client.post(
                    f"{self.base_url}/v1/workflow/run",
                    headers=self.headers,
                    json={
                        "workflow_id": workflow_id,
                        "parameters": parameters,
                        "is_async": is_async
                    }
                )
                
                result = response.json()
                
                if response.status_code != 200:
                    return WorkflowResult(
                        workflow_id=workflow_id,
                        run_id="",
                        status=WorkflowStatus.FAILED,
                        output={},
                        error=f"HTTP {response.status_code}: {result.get('msg', 'Unknown error')}",
                        duration=time.time() - start_time
                    )
                
                # 检查业务错误
                if result.get("code") != 0:
                    return WorkflowResult(
                        workflow_id=workflow_id,
                        run_id=result.get("data", {}).get("execute_id", ""),
                        status=WorkflowStatus.FAILED,
                        output={},
                        error=result.get("msg", "Unknown error"),
                        duration=time.time() - start_time
                    )
                
                data = result.get("data", {})
                
                # 如果是异步执行，返回执行ID
                if is_async:
                    return WorkflowResult(
                        workflow_id=workflow_id,
                        run_id=data.get("execute_id", ""),
                        status=WorkflowStatus.RUNNING,
                        output={},
                        duration=time.time() - start_time
                    )
                
                # 同步执行，直接返回结果
                return WorkflowResult(
                    workflow_id=workflow_id,
                    run_id=data.get("execute_id", ""),
                    status=WorkflowStatus.COMPLETED,
                    output=data.get("output", {}),
                    duration=time.time() - start_time
                )
                
        except httpx.TimeoutException:
            return WorkflowResult(
                workflow_id=workflow_id,
                run_id="",
                status=WorkflowStatus.FAILED,
                output={},
                error="Request timeout",
                duration=time.time() - start_time
            )
        except Exception as e:
            return WorkflowResult(
                workflow_id=workflow_id,
                run_id="",
                status=WorkflowStatus.FAILED,
                output={},
                error=str(e),
                duration=time.time() - start_time
            )
    
    async def get_workflow_status(self, workflow_id: str, 
                                   run_id: str) -> WorkflowResult:
        """
        获取工作流执行状态
        
        Args:
            workflow_id: 工作流ID
            run_id: 执行ID
        
        Returns:
            WorkflowResult
        """
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.get(
                    f"{self.base_url}/v1/workflow/run_histories/{run_id}",
                    headers=self.headers,
                    params={"workflow_id": workflow_id}
                )
                
                result = response.json()
                
                if response.status_code != 200 or result.get("code") != 0:
                    return WorkflowResult(
                        workflow_id=workflow_id,
                        run_id=run_id,
                        status=WorkflowStatus.FAILED,
                        output={},
                        error=result.get("msg", "Unknown error")
                    )
                
                data = result.get("data", {})
                status_map = {
                    "running": WorkflowStatus.RUNNING,
                    "success": WorkflowStatus.COMPLETED,
                    "failed": WorkflowStatus.FAILED
                }
                
                return WorkflowResult(
                    workflow_id=workflow_id,
                    run_id=run_id,
                    status=status_map.get(data.get("status"), WorkflowStatus.PENDING),
                    output=data.get("output", {})
                )
                
        except Exception as e:
            return WorkflowResult(
                workflow_id=workflow_id,
                run_id=run_id,
                status=WorkflowStatus.FAILED,
                output={},
                error=str(e)
            )
    
    async def wait_for_completion(self, workflow_id: str, run_id: str,
                                   poll_interval: int = 5,
                                   max_wait: int = 600) -> WorkflowResult:
        """
        等待工作流完成
        
        Args:
            workflow_id: 工作流ID
            run_id: 执行ID
            poll_interval: 轮询间隔（秒）
            max_wait: 最大等待时间（秒）
        
        Returns:
            WorkflowResult
        """
        start_time = time.time()
        
        while True:
            result = await self.get_workflow_status(workflow_id, run_id)
            
            if result.status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED]:
                result.duration = time.time() - start_time
                return result
            
            if time.time() - start_time > max_wait:
                return WorkflowResult(
                    workflow_id=workflow_id,
                    run_id=run_id,
                    status=WorkflowStatus.FAILED,
                    output={},
                    error="Timeout waiting for workflow completion",
                    duration=time.time() - start_time
                )
            
            await asyncio.sleep(poll_interval)


# ========================================
# Coze Chat API 客户端
# ========================================

class CozeChatClient:
    """Coze Chat API 客户端"""
    
    def __init__(self, token: str = None, base_url: str = None):
        self.token = token or COZE_TOKEN
        self.base_url = (base_url or COZE_BASE_URL).rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
    
    async def chat(self, bot_id: str, user_id: str, 
                   message: str, stream: bool = False) -> Dict:
        """
        发起对话
        
        Args:
            bot_id: Bot ID
            user_id: 用户ID
            message: 消息内容
            stream: 是否流式返回
        
        Returns:
            对话结果
        """
        try:
            async with httpx.AsyncClient(timeout=300) as client:
                response = await client.post(
                    f"{self.base_url}/v3/chat",
                    headers=self.headers,
                    json={
                        "bot_id": bot_id,
                        "user_id": user_id,
                        "stream": stream,
                        "auto_save_history": True,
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
                
                if response.status_code != 200:
                    return {"error": f"HTTP {response.status_code}: {result.get('msg')}"}
                
                if result.get("code") != 0:
                    return {"error": result.get("msg", "Unknown error")}
                
                return result.get("data", {})
                
        except Exception as e:
            return {"error": str(e)}
    
    async def get_chat_messages(self, conversation_id: str, 
                                 chat_id: str) -> List[Dict]:
        """
        获取对话消息
        
        Args:
            conversation_id: 会话ID
            chat_id: 对话ID
        
        Returns:
            消息列表
        """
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
                
                if response.status_code != 200 or result.get("code") != 0:
                    return []
                
                return result.get("data", [])
                
        except Exception as e:
            return []


# ========================================
# 传记生成工作流客户端
# ========================================

class BiographyWorkflowClient:
    """传记生成工作流客户端"""
    
    def __init__(self, token: str = None):
        self.workflow_client = CozeWorkflowClient(token)
        self.chat_client = CozeChatClient(token)
        
        # 工作流/Bot ID（需要在Coze平台创建后填入）
        self.workflow_ids = {
            "info_extract": "",      # 信息提取工作流
            "global_settings": "",   # 全局设定工作流
            "chapter_outline": "",   # 章节大纲工作流
            "section_outline": "",   # 子节大纲工作流
            "content_generate": "",  # 正文生成工作流
            "summary_update": "",    # 摘要更新工作流
            "preface_epilogue": ""   # 序言后记工作流
        }
        
        # Bot ID（从 bots_created.json 读取）
        self.bot_ids = self._load_bot_ids()
    
    def _load_bot_ids(self) -> Dict[str, str]:
        """加载 Bot ID"""
        from pathlib import Path
        
        bots_file = Path(__file__).parent / "bots_created.json"
        if bots_file.exists():
            with open(bots_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    bot["name"].replace("传记_", "").replace("Bot", "").lower(): bot["bot_id"]
                    for bot in data.get("bots", [])
                }
        return {}
    
    async def extract_info(self, interview_text: str, 
                           protagonist_name: str,
                           protagonist_type: str) -> Dict:
        """提取主人公信息"""
        bot_id = self.bot_ids.get("信息提取")
        
        if not bot_id:
            return {"error": "信息提取Bot未配置"}
        
        message = f"""
请分析以下访谈文本，提取主人公信息：

主人公类型：{protagonist_type}
主人公姓名：{protagonist_name}

访谈文本：
{interview_text}
"""
        
        result = await self.chat_client.chat(bot_id, "user_001", message)
        return result
    
    async def generate_section(self, section_info: Dict,
                                context_summary: str) -> Dict:
        """生成子节内容"""
        bot_id = self.bot_ids.get("正文生成")
        
        if not bot_id:
            return {"error": "正文生成Bot未配置"}
        
        message = f"""
请根据以下信息生成传记正文：

章节：第{section_info.get('chapter_num', 1)}章
子节：{section_info.get('title', '')}
时间段：{section_info.get('time_period', '')}
情感基调：{section_info.get('emotional_tone', '')}

上下文摘要：
{context_summary}

请生成5000-6000字的正文内容。
"""
        
        result = await self.chat_client.chat(bot_id, "user_001", message)
        return result
    
    async def generate_full_biography(self, interview_text: str,
                                       protagonist_name: str,
                                       protagonist_type: str,
                                       chapter_count: int = 8,
                                       progress_callback=None) -> Dict:
        """
        生成完整传记
        
        Args:
            interview_text: 访谈文本
            protagonist_name: 主人公姓名
            protagonist_type: 主人公类型
            chapter_count: 章节数
            progress_callback: 进度回调函数
        
        Returns:
            完整传记数据
        """
        def update_progress(progress, stage, message):
            if progress_callback:
                progress_callback(progress, stage, message)
        
        # 1. 信息提取
        update_progress(5, "信息提取", "正在分析访谈文本...")
        info_result = await self.extract_info(interview_text, protagonist_name, protagonist_type)
        
        if "error" in info_result:
            return {"error": info_result["error"]}
        
        protagonist_info = info_result.get("content", "")
        
        # 2. 全局设定
        update_progress(10, "全局设定", "正在生成写作设定...")
        # TODO: 调用全局设定Bot
        
        # 3. 章节大纲
        update_progress(15, "章节大纲", "正在规划章节结构...")
        # TODO: 调用章节大纲Bot
        
        chapters = []
        
        # 4. 逐章节生成
        for chapter_idx in range(chapter_count):
            chapter_num = chapter_idx + 1
            
            # 子节大纲
            update_progress(
                20 + int(chapter_idx / chapter_count * 60),
                f"第{chapter_num}章",
                "生成子节大纲..."
            )
            # TODO: 调用子节大纲Bot
            
            sections = []
            
            # 逐子节生成
            for section_idx in range(10):
                section_num = section_idx + 1
                
                update_progress(
                    20 + int((chapter_idx * 10 + section_idx) / (chapter_count * 10) * 60),
                    f"第{chapter_num}章",
                    f"第{section_num}节..."
                )
                
                section_info = {
                    "chapter_num": chapter_num,
                    "section_num": section_num,
                    "title": f"第{section_num}节",
                    "time_period": "",
                    "emotional_tone": ""
                }
                
                # 生成内容
                content_result = await self.generate_section(section_info, "")
                
                sections.append({
                    "title": section_info["title"],
                    "content": content_result.get("content", ""),
                    "word_count": len(content_result.get("content", ""))
                })
            
            chapters.append({
                "title": f"第{chapter_num}章",
                "sections": sections
            })
        
        # 5. 序言后记
        update_progress(85, "序言后记", "生成序言和后记...")
        # TODO: 调用序言后记Bot
        
        update_progress(100, "完成", "生成完成！")
        
        return {
            "title": "父亲的山河岁月",
            "subtitle": "一个普通人的不平凡人生",
            "protagonist": protagonist_name,
            "chapters": chapters,
            "preface": "",
            "epilogue": "",
            "metadata": {
                "total_chapters": len(chapters),
                "total_sections": sum(len(ch["sections"]) for ch in chapters),
                "total_words": sum(s["word_count"] for ch in chapters for s in ch["sections"])
            }
        }


# ========================================
# 主函数
# ========================================

import asyncio

async def main():
    """测试工作流客户端"""
    print("=" * 50)
    print("Coze 工作流客户端测试")
    print("=" * 50)
    
    # 创建客户端
    client = BiographyWorkflowClient()
    
    # 显示已配置的Bot
    print("\n已配置的 Bot:")
    for name, bot_id in client.bot_ids.items():
        status = "✅" if bot_id else "❌"
        print(f"  {status} {name}: {bot_id or '未配置'}")
    
    print("\n提示：请先在 Coze 平台发布 Bot 后，才能使用完整功能。")


if __name__ == "__main__":
    asyncio.run(main())

