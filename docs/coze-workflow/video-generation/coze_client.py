"""
Coze API 客户端
支持工作流、Bot对话、图像/视频生成等功能
"""

import json
import time
import requests
import logging
from typing import Optional, Dict, Any, List, Generator
from dataclasses import dataclass
from enum import Enum

from config import (
    COZE_API_BASE, 
    COZE_API_TOKEN, 
    API_ENDPOINTS,
    WORKFLOW_IDS,
    BOT_IDS,
)

logger = logging.getLogger(__name__)


class ChatStatus(Enum):
    """对话状态"""
    CREATED = "created"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    REQUIRES_ACTION = "requires_action"


class CozeAPIError(Exception):
    """Coze API 错误"""
    
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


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
        
        # 运行工作流
        result = client.run_workflow(
            workflow_id="your_workflow_id",
            parameters={"input": "test"}
        )
        
        # 与Bot对话
        response = client.chat(
            bot_id="your_bot_id",
            message="你好"
        )
    """
    
    def __init__(
        self, 
        token: str = None, 
        base_url: str = None,
        timeout: int = 120
    ):
        """
        初始化客户端
        
        Args:
            token: API Token，默认使用配置文件
            base_url: API基础URL，默认使用配置文件
            timeout: 请求超时时间
        """
        self.token = token or COZE_API_TOKEN
        self.base_url = (base_url or COZE_API_BASE).rstrip('/')
        self.timeout = timeout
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
        stream: bool = False,
        files: Dict = None
    ) -> Dict[str, Any]:
        """
        发送API请求
        
        Args:
            method: HTTP方法
            endpoint: API端点
            data: 请求体数据
            params: URL参数
            stream: 是否流式响应
            files: 文件上传
            
        Returns:
            API响应数据
        """
        url = f"{self.base_url}{endpoint}"
        
        try:
            if files:
                # 文件上传使用multipart/form-data
                headers = {"Authorization": f"Bearer {self.token}"}
                response = self.session.request(
                    method=method,
                    url=url,
                    data=data,
                    files=files,
                    headers=headers,
                    timeout=self.timeout
                )
            else:
                response = self.session.request(
                    method=method,
                    url=url,
                    json=data,
                    params=params,
                    stream=stream,
                    timeout=self.timeout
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
            logger.error(f"API请求失败: {e}")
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
        
        logger.info(f"运行工作流: {workflow_id}")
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
    
    # ============ Bot对话相关 API ============
    
    def chat(
        self,
        bot_id: str,
        message: str,
        user_id: str = "default_user",
        conversation_id: str = None,
        stream: bool = False,
        custom_variables: Dict = None
    ) -> Dict:
        """
        与Bot对话
        
        Args:
            bot_id: Bot ID
            message: 用户消息
            user_id: 用户ID
            conversation_id: 会话ID（可选）
            stream: 是否流式返回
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
            "auto_save_history": True
        }
        
        if conversation_id:
            data["conversation_id"] = conversation_id
        
        if custom_variables:
            data["custom_variables"] = custom_variables
        
        logger.info(f"与Bot对话: {bot_id}")
        
        if stream:
            return self._request("POST", API_ENDPOINTS["chat"], data=data, stream=True)
        else:
            return self._request("POST", API_ENDPOINTS["chat"], data=data)
    
    def chat_and_wait(
        self,
        bot_id: str,
        message: str,
        user_id: str = "default_user",
        conversation_id: str = None,
        custom_variables: Dict = None,
        timeout: int = 300,
        poll_interval: int = 2
    ) -> Dict:
        """
        发送消息并等待完成
        
        Args:
            bot_id: Bot ID
            message: 用户消息
            user_id: 用户ID
            conversation_id: 会话ID
            custom_variables: 自定义变量
            timeout: 超时时间（秒）
            poll_interval: 轮询间隔（秒）
            
        Returns:
            完整的对话结果
        """
        # 发起对话
        chat_result = self.chat(
            bot_id=bot_id,
            message=message,
            user_id=user_id,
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
    
    # ============ 文件相关 API ============
    
    def upload_file(self, file_path: str) -> Dict:
        """
        上传文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件信息，包含file_id
        """
        with open(file_path, 'rb') as f:
            files = {'file': f}
            return self._request(
                "POST",
                API_ENDPOINTS["file_upload"],
                files=files
            )
    
    def get_file_info(self, file_id: str) -> Dict:
        """获取文件信息"""
        return self._request(
            "GET",
            API_ENDPOINTS["file_retrieve"],
            params={"file_id": file_id}
        )
    
    # ============ 便捷方法 ============
    
    def generate_storyboard(
        self,
        interview_text: str,
        protagonist_info: Dict,
        custom_params: Dict = None
    ) -> Dict:
        """
        生成分镜脚本
        
        Args:
            interview_text: 访谈文本
            protagonist_info: 主角信息
            custom_params: 自定义参数
            
        Returns:
            分镜脚本JSON
        """
        workflow_id = WORKFLOW_IDS.get("storyboard_generation")
        if not workflow_id:
            raise CozeAPIError(code=-4, message="未配置分镜生成工作流ID")
        
        parameters = {
            "interview_text": interview_text,
            **protagonist_info,
            **(custom_params or {})
        }
        
        return self.run_workflow(workflow_id, parameters)
    
    def generate_image(
        self,
        prompt: str,
        reference_image: str = None,
        style: str = "cinematic",
        aspect_ratio: str = "16:9"
    ) -> Dict:
        """
        生成图像
        
        Args:
            prompt: 图像提示词
            reference_image: 参考图像URL
            style: 风格
            aspect_ratio: 宽高比
            
        Returns:
            图像生成结果
        """
        workflow_id = WORKFLOW_IDS.get("image_generation")
        if not workflow_id:
            raise CozeAPIError(code=-4, message="未配置图像生成工作流ID")
        
        parameters = {
            "prompt": prompt,
            "style": style,
            "aspect_ratio": aspect_ratio
        }
        
        if reference_image:
            parameters["reference_image"] = reference_image
        
        return self.run_workflow(workflow_id, parameters)
    
    def generate_video(
        self,
        image_url: str,
        video_prompt: str,
        duration: int = 5,
        motion_intensity: str = "medium"
    ) -> Dict:
        """
        生成视频（图生视频）
        
        Args:
            image_url: 起始图像URL
            video_prompt: 视频运动提示词
            duration: 视频时长
            motion_intensity: 运动强度
            
        Returns:
            视频生成结果
        """
        workflow_id = WORKFLOW_IDS.get("video_generation")
        if not workflow_id:
            raise CozeAPIError(code=-4, message="未配置视频生成工作流ID")
        
        parameters = {
            "image_url": image_url,
            "video_prompt": video_prompt,
            "duration": duration,
            "motion_intensity": motion_intensity
        }
        
        return self.run_workflow(workflow_id, parameters)


def create_client(token: str = None) -> CozeClient:
    """创建客户端实例"""
    return CozeClient(token=token)


if __name__ == "__main__":
    # 测试代码
    client = CozeClient()
    print("Coze Client initialized successfully!")
    print(f"API Base: {client.base_url}")
    print(f"Token configured: {'Yes' if client.token else 'No'}")

