"""
Coze API 客户端封装
支持对话、工作流、Bot管理等功能
"""

import json
import time
import requests
from typing import Optional, Dict, Any, List, Generator
from dataclasses import dataclass
from enum import Enum

from config import COZE_API_BASE, COZE_TOKEN, API_ENDPOINTS


class MessageRole(Enum):
    """消息角色"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatStatus(Enum):
    """对话状态"""
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    REQUIRES_ACTION = "requires_action"


@dataclass
class Message:
    """消息对象"""
    role: str
    content: str
    content_type: str = "text"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role,
            "content": self.content,
            "content_type": self.content_type
        }


class CozeClient:
    """
    Coze API 客户端
    
    使用示例:
        client = CozeClient()
        
        # 创建对话
        conv = client.create_conversation()
        
        # 发送消息
        response = client.chat(
            bot_id="your_bot_id",
            conversation_id=conv["id"],
            message="你好"
        )
        
        # 运行工作流
        result = client.run_workflow(
            workflow_id="your_workflow_id",
            parameters={"input": "test"}
        )
    """
    
    def __init__(self, token: str = None, base_url: str = None):
        """
        初始化客户端
        
        Args:
            token: API Token，默认使用配置文件
            base_url: API基础URL，默认使用配置文件
        """
        self.token = token or COZE_TOKEN
        self.base_url = (base_url or COZE_API_BASE).rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        })
    
    def _request(
        self, 
        method: str, 
        endpoint: str, 
        data: Dict = None,
        params: Dict = None,
        stream: bool = False
    ) -> Dict[str, Any]:
        """
        发送API请求
        
        Args:
            method: HTTP方法
            endpoint: API端点
            data: 请求体数据
            params: URL参数
            stream: 是否流式响应
            
        Returns:
            API响应数据
        """
        url = f"{self.base_url}{endpoint}"
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                json=data,
                params=params,
                stream=stream,
                timeout=120
            )
            
            if stream:
                return self._handle_stream_response(response)
            
            response.raise_for_status()
            result = response.json()
            
            # 检查业务错误
            if result.get("code") and result.get("code") != 0:
                raise CozeAPIError(
                    code=result.get("code"),
                    message=result.get("msg", "Unknown error")
                )
            
            return result.get("data", result)
            
        except requests.exceptions.RequestException as e:
            raise CozeAPIError(code=-1, message=str(e))
    
    def _handle_stream_response(self, response) -> Generator[Dict, None, None]:
        """处理流式响应"""
        for line in response.iter_lines():
            if line:
                line = line.decode('utf-8')
                if line.startswith('data:'):
                    data = line[5:].strip()
                    if data and data != '[DONE]':
                        try:
                            yield json.loads(data)
                        except json.JSONDecodeError:
                            continue
    
    # ============ Bot 相关 API ============
    
    def list_bots(self, space_id: str, page: int = 1, page_size: int = 20) -> Dict:
        """
        获取Bot列表
        
        Args:
            space_id: 空间ID
            page: 页码
            page_size: 每页数量
        """
        return self._request(
            "GET",
            API_ENDPOINTS["bot_list"],
            params={
                "space_id": space_id,
                "page_index": page,
                "page_size": page_size
            }
        )
    
    def get_bot_info(self, bot_id: str) -> Dict:
        """
        获取Bot信息
        
        Args:
            bot_id: Bot ID
        """
        return self._request(
            "GET",
            API_ENDPOINTS["bot_info"],
            params={"bot_id": bot_id}
        )
    
    # ============ 对话相关 API ============
    
    def create_conversation(self, messages: List[Message] = None) -> Dict:
        """
        创建会话
        
        Args:
            messages: 初始消息列表
            
        Returns:
            会话信息，包含conversation_id
        """
        data = {}
        if messages:
            data["messages"] = [m.to_dict() for m in messages]
        
        return self._request(
            "POST",
            API_ENDPOINTS["conversation_create"],
            data=data
        )
    
    def get_conversation(self, conversation_id: str) -> Dict:
        """获取会话信息"""
        return self._request(
            "GET",
            API_ENDPOINTS["conversation_retrieve"],
            params={"conversation_id": conversation_id}
        )
    
    # ============ 聊天相关 API ============
    
    def chat(
        self,
        bot_id: str,
        user_id: str,
        message: str,
        conversation_id: str = None,
        stream: bool = False,
        auto_save: bool = True,
        custom_variables: Dict = None
    ) -> Dict:
        """
        与Bot对话
        
        Args:
            bot_id: Bot ID
            user_id: 用户ID
            message: 用户消息
            conversation_id: 会话ID（可选，不传则创建新会话）
            stream: 是否流式返回
            auto_save: 是否自动保存到会话历史
            custom_variables: 自定义变量
            
        Returns:
            对话结果
        """
        data = {
            "bot_id": bot_id,
            "user_id": user_id,
            "additional_messages": [
                {
                    "role": "user",
                    "content": message,
                    "content_type": "text"
                }
            ],
            "stream": stream,
            "auto_save_history": auto_save
        }
        
        if conversation_id:
            data["conversation_id"] = conversation_id
        
        if custom_variables:
            data["custom_variables"] = custom_variables
        
        if stream:
            return self._request("POST", API_ENDPOINTS["chat"], data=data, stream=True)
        else:
            return self._request("POST", API_ENDPOINTS["chat"], data=data)
    
    def chat_and_wait(
        self,
        bot_id: str,
        user_id: str,
        message: str,
        conversation_id: str = None,
        custom_variables: Dict = None,
        timeout: int = 300,
        poll_interval: int = 2
    ) -> Dict:
        """
        发送消息并等待完成
        
        Args:
            bot_id: Bot ID
            user_id: 用户ID
            message: 用户消息
            conversation_id: 会话ID
            custom_variables: 自定义变量
            timeout: 超时时间（秒）
            poll_interval: 轮询间隔（秒）
            
        Returns:
            完整的对话结果，包含助手回复
        """
        # 发起对话
        chat_result = self.chat(
            bot_id=bot_id,
            user_id=user_id,
            message=message,
            conversation_id=conversation_id,
            stream=False,
            custom_variables=custom_variables
        )
        
        chat_id = chat_result.get("id")
        conv_id = chat_result.get("conversation_id")
        
        # 轮询等待完成
        start_time = time.time()
        while time.time() - start_time < timeout:
            status_result = self.get_chat_status(conversation_id=conv_id, chat_id=chat_id)
            status = status_result.get("status")
            
            if status == ChatStatus.COMPLETED.value:
                # 获取消息列表
                messages = self.list_chat_messages(conversation_id=conv_id, chat_id=chat_id)
                return {
                    "chat_id": chat_id,
                    "conversation_id": conv_id,
                    "status": status,
                    "messages": messages
                }
            elif status == ChatStatus.FAILED.value:
                raise CozeAPIError(
                    code=-2,
                    message=f"Chat failed: {status_result.get('last_error', {})}"
                )
            
            time.sleep(poll_interval)
        
        raise CozeAPIError(code=-3, message="Chat timeout")
    
    def get_chat_status(self, conversation_id: str, chat_id: str) -> Dict:
        """获取对话状态"""
        return self._request(
            "GET",
            API_ENDPOINTS["chat_retrieve"],
            params={
                "conversation_id": conversation_id,
                "chat_id": chat_id
            }
        )
    
    def list_chat_messages(self, conversation_id: str, chat_id: str) -> List[Dict]:
        """获取对话消息列表"""
        return self._request(
            "GET",
            API_ENDPOINTS["chat_message_list"],
            params={
                "conversation_id": conversation_id,
                "chat_id": chat_id
            }
        )
    
    # ============ 工作流相关 API ============
    
    def run_workflow(
        self,
        workflow_id: str,
        parameters: Dict = None,
        bot_id: str = None,
        is_async: bool = False
    ) -> Dict:
        """
        运行工作流
        
        Args:
            workflow_id: 工作流ID
            parameters: 输入参数
            bot_id: 关联的Bot ID（可选）
            is_async: 是否异步执行
            
        Returns:
            工作流执行结果
        """
        endpoint = API_ENDPOINTS["workflow_run_async"] if is_async else API_ENDPOINTS["workflow_run"]
        
        data = {
            "workflow_id": workflow_id,
            "parameters": parameters or {}
        }
        
        if bot_id:
            data["bot_id"] = bot_id
        
        return self._request("POST", endpoint, data=data)
    
    def run_workflow_stream(
        self,
        workflow_id: str,
        parameters: Dict = None,
        bot_id: str = None
    ) -> Generator[Dict, None, None]:
        """
        流式运行工作流
        
        Args:
            workflow_id: 工作流ID
            parameters: 输入参数
            bot_id: 关联的Bot ID
            
        Yields:
            工作流输出的数据块
        """
        data = {
            "workflow_id": workflow_id,
            "parameters": parameters or {}
        }
        
        if bot_id:
            data["bot_id"] = bot_id
        
        return self._request("POST", API_ENDPOINTS["workflow_run"], data=data, stream=True)
    
    def get_workflow_history(
        self,
        workflow_id: str,
        execute_id: str
    ) -> Dict:
        """获取工作流执行历史"""
        return self._request(
            "GET",
            API_ENDPOINTS["workflow_history"],
            params={
                "workflow_id": workflow_id,
                "execute_id": execute_id
            }
        )
    
    # ============ 消息相关 API ============
    
    def create_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        content_type: str = "text"
    ) -> Dict:
        """
        在会话中创建消息
        
        Args:
            conversation_id: 会话ID
            role: 消息角色 (user/assistant)
            content: 消息内容
            content_type: 内容类型
        """
        return self._request(
            "POST",
            API_ENDPOINTS["message_create"],
            data={
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
                "content_type": content_type
            }
        )
    
    def list_messages(
        self,
        conversation_id: str,
        limit: int = 50,
        order: str = "desc"
    ) -> List[Dict]:
        """
        获取会话消息列表
        
        Args:
            conversation_id: 会话ID
            limit: 返回数量限制
            order: 排序方式 (asc/desc)
        """
        return self._request(
            "GET",
            API_ENDPOINTS["message_list"],
            params={
                "conversation_id": conversation_id,
                "limit": limit,
                "order": order
            }
        )


class CozeAPIError(Exception):
    """Coze API 错误"""
    
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


# 便捷函数
def create_client(token: str = None) -> CozeClient:
    """创建客户端实例"""
    return CozeClient(token=token)


if __name__ == "__main__":
    # 测试代码
    client = CozeClient()
    print("Coze Client initialized successfully!")
    print(f"API Base: {client.base_url}")

