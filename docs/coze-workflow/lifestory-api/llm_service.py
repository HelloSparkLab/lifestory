"""
LLM 服务层
支持多种 LLM 后端：Coze Bot、火山引擎 Ark、OpenAI 等
"""

import os
import json
import time
import requests
from typing import Dict, List, Optional, Generator
from abc import ABC, abstractmethod


class LLMService(ABC):
    """LLM 服务基类"""
    
    @abstractmethod
    def chat(self, messages: List[Dict], **kwargs) -> str:
        """发送对话请求"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查服务是否可用"""
        pass


class CozeBotService(LLMService):
    """
    Coze Bot 服务
    需要先在 Coze 网页端发布 Bot 到 API 通道
    """
    
    def __init__(self, bot_id: str, token: str):
        self.bot_id = bot_id
        self.token = token
        self.base_url = "https://api.coze.cn"
        self.user_id = "lifestory_generator"
    
    def is_available(self) -> bool:
        """检查 Bot 是否可用"""
        try:
            resp = requests.get(
                f"{self.base_url}/v1/bot/get_online_info",
                headers={"Authorization": f"Bearer {self.token}"},
                params={"bot_id": self.bot_id},
                timeout=10
            )
            data = resp.json()
            return data.get("code") == 0
        except:
            return False
    
    def chat(self, messages: List[Dict], **kwargs) -> str:
        """使用 Coze Bot 对话"""
        # 创建会话
        conv_resp = requests.post(
            f"{self.base_url}/v1/conversation/create",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            },
            json={},
            timeout=30
        )
        conv_id = conv_resp.json().get("data", {}).get("id")
        
        # 发送消息
        user_message = messages[-1]["content"] if messages else ""
        
        chat_resp = requests.post(
            f"{self.base_url}/v1/chat",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json"
            },
            json={
                "bot_id": self.bot_id,
                "user_id": self.user_id,
                "conversation_id": conv_id,
                "additional_messages": [
                    {
                        "role": "user",
                        "content": user_message,
                        "content_type": "text"
                    }
                ],
                "stream": False,
                "auto_save_history": True
            },
            timeout=120
        )
        
        chat_data = chat_resp.json()
        chat_id = chat_data.get("data", {}).get("id")
        
        # 轮询等待结果
        for _ in range(60):
            status_resp = requests.get(
                f"{self.base_url}/v1/chat/retrieve",
                headers={"Authorization": f"Bearer {self.token}"},
                params={"conversation_id": conv_id, "chat_id": chat_id},
                timeout=30
            )
            status = status_resp.json().get("data", {}).get("status")
            
            if status == "completed":
                # 获取消息
                msg_resp = requests.get(
                    f"{self.base_url}/v1/chat/message/list",
                    headers={"Authorization": f"Bearer {self.token}"},
                    params={"conversation_id": conv_id, "chat_id": chat_id},
                    timeout=30
                )
                messages = msg_resp.json().get("data", [])
                for msg in messages:
                    if msg.get("role") == "assistant" and msg.get("type") == "answer":
                        return msg.get("content", "")
                return ""
            elif status == "failed":
                raise Exception("Chat failed")
            
            time.sleep(2)
        
        raise Exception("Chat timeout")


class MockLLMService(LLMService):
    """
    模拟 LLM 服务
    用于演示和测试，返回预设的内容
    """
    
    def __init__(self):
        self.responses = self._load_responses()
    
    def _load_responses(self) -> Dict:
        """加载预设响应"""
        return {
            "info_extract": self._get_protagonist_info(),
            "global_settings": self._get_global_settings(),
            "chapter_outline": self._get_chapter_outline(),
            "section_outline": self._get_section_outline(),
            "section_content": self._get_section_content(),
            "summary_update": self._get_summary()
        }
    
    def is_available(self) -> bool:
        return True
    
    def chat(self, messages: List[Dict], task_type: str = "section_content", **kwargs) -> str:
        """返回预设内容"""
        return self.responses.get(task_type, "")
    
    def _get_protagonist_info(self) -> str:
        return """# 主人公信息档案

## 基本信息

- **类型**：爸爸
- **姓名**：于永乐
- **性别**：男
- **当前年龄**：58岁
- **出生年份**：1966年 [推理]
- **出生地**：山东省济南市章丘区于家庄村 [访谈]
- **现居住地**：济南市 [推理]

## 性格特点

- 踏实、坚韧、重情 [访谈]
- 话不多但做事认真 [推理]
- 知足常乐的人生观 [访谈]

## 家庭成员

### 父母
- **父亲**：于德山，农民，生产队工作 [访谈]
- **母亲**：刘玉兰，农村妇女，勤劳能干 [推理]

### 兄弟姐妹
- 姐姐两个（排行老三）[访谈]
- 弟弟一个 [访谈]
- 妹妹一个 [访谈]

### 配偶
- **姓名**：王红云 [访谈]
- **相识方式**：工厂联谊 [访谈]
- **结婚年份**：1988年 [访谈]

## 人生时间线

| 年份 | 年龄 | 事件 | 来源 |
|------|------|------|------|
| 1966 | 0岁 | 出生于山东章丘 | [推理] |
| 1973 | 7岁 | 开始上小学 | [访谈] |
| 1984 | 18岁 | 进入化肥厂工作 | [访谈] |
| 1988 | 22岁 | 与王红云结婚 | [访谈] |
| 1989 | 23岁 | 儿子出生 | [访谈] |
| 1997 | 31岁 | 工厂下岗 | [访谈] |
| 2000 | 34岁 | 开始跑运输 | [访谈] |
| 2005 | 39岁 | 买房安家 | [访谈] |

## 金句摘录

1. "穷啊，那时候都穷。" [访谈]
2. "手艺学到手了，走到哪儿都饿不死。" [访谈]
3. "熬过来了，就好了。" [访谈]
4. "我这辈子就是个普通人，没做过什么大事。但我踏踏实实干了一辈子。" [访谈]

## 贯穿主题

- 对知识的渴望与遗憾 [访谈]
- 家庭的温暖与责任 [访谈]
- 时代变迁中的坚韧 [推理]
- 平凡中的不平凡 [推理]
"""

    def _get_global_settings(self) -> str:
        return """# 全局写作设定

## 书籍信息

- **书名**：《父亲的山河岁月》
- **副标题**：一个普通人的不平凡人生
- **类型**：人生回忆录
- **目标读者**：家族后辈、同龄人
- **核心价值**：记录平凡人的奋斗历程，传承家族记忆

## 写作风格

### 叙事视角
- **主视角**：第一人称（我）
- **语气**：温暖而克制、朴实而深情

### 语言风格
- **正式程度**：口语化为主，适度文学润色
- **方言使用**：保留部分山东方言（如"俺"、"咋"）
- **句子节奏**：长短句结合，节奏舒缓

### 描写风格
- **细节程度**：细节丰富，画面感强
- **感官描写**：重视五感（视听嗅触味）

## 情感框架

- **整体基调**：从苦涩到温暖，在奋斗中感悟人生
- **情感弧线**：童年的纯真 → 青春的迷茫 → 中年的拼搏 → 晚年的豁达
- **主要情感**：亲情、坚韧、感恩、希望

## 主题元素

1. **家的温暖**：贫困中的亲情，苦难中的支持
2. **奋斗精神**：从农村走向城市，从底层拼搏向上
3. **时代印记**：个人命运与时代变迁的交织

## 风格参考

- 类似《活着》的朴实
- 类似《平凡的世界》的温暖
- 类似《我与父辈》的真情
"""

    def _get_chapter_outline(self) -> str:
        return """# 章节大纲

## 第一章：雪夜出生的鹤炜

- **时间跨度**：1966-1973年
- **年龄范围**：0-7岁
- **核心主题**：出生与童年
- **关键词**：出生、家庭、于家庄、贫困、亲情

### 章节摘要
讲述主人公于永乐在1966年腊月的一个雪夜出生，在山东章丘于家庄的农村家庭中度过的童年时光。五个孩子挤在土坯房里，虽然贫穷但充满温暖。

### 关键场景
- 雪夜降生
- 土坯房里的童年
- 兄弟姐妹的情谊
- 父母的辛劳

## 第二章：土坯教室的新华字典

- **时间跨度**：1973-1981年
- **年龄范围**：7-15岁
- **核心主题**：求学岁月
- **关键词**：上学、求知、老师、困难

### 章节摘要
七岁开始上学，在村里的土坯教室里开始了求学之路。虽然条件艰苦，但对知识的渴望从未消减。

## 第三章：青春的抉择

- **时间跨度**：1981-1984年
- **年龄范围**：15-18岁
- **核心主题**：初中毕业与人生抉择
- **关键词**：辍学、遗憾、工作、成长

### 章节摘要
初中毕业后因家庭困难无法继续升学，这成为一生的遗憾。18岁进入化肥厂，开始了工人生涯。
"""

    def _get_section_outline(self) -> str:
        return """# 第一章 小节大纲

## 子节1：雪夜降生
- **类型**：场景型
- **时间**：1966年腊月
- **地点**：山东章丘于家庄
- **人物**：于永乐（婴儿）、父亲于德山、母亲、接生婆
- **大纲**：1966年腊月的一个雪夜，于永乐在于家庄的土坯房里呱呱坠地。外面大雪纷飞，屋里炕头温暖。

## 子节2：于家庄的于姓家族
- **类型**：叙述型
- **时间**：1966-1970年
- **地点**：于家庄
- **人物**：于家庄村民、于姓宗族
- **大纲**：介绍于家庄这个百户人家的小村庄，于姓占了一大半，是个典型的北方农村。

## 子节3：西屋六口之家
- **类型**：场景型
- **时间**：1968-1973年
- **地点**：家中西屋
- **人物**：父母、五个孩子
- **大纲**：描写五个孩子挤在一个炕上、盖一床被子的童年生活，虽然贫穷但充满温暖。
"""

    def _get_section_content(self) -> str:
        return """# 雪夜降生

那是1966年腊月里的一个雪夜。

娘说，我出生那天，雪下得特别大。鹅毛般的雪片子铺天盖地地往下落，不消一个时辰，院子里就积了厚厚一层，踩上去咯吱咯吱响。

俺爹那天不在家，去镇上换粮食了。那年头粮食金贵，家里的红薯干攒了好些日子，想换点白面，过年包顿饺子。谁知道我这个不省心的，偏偏挑在那天要出来。

接生婆是隔壁院子的王大娘，六十多岁了，村里的孩子有一半是她接生的。娘说疼得厉害的时候，王大娘就握着她的手说："使劲儿，使劲儿，快了快了。"

我是在半夜出生的。

"哇——"的一声，我的哭声划破了那个寒冷的冬夜。王大娘抱着我，用温热的布巾擦干净，说了一句："是个带把儿的！"

娘累得连动弹的力气都没了，但听到这话，嘴角还是咧开了。那个年代，家里添个男娃，是大喜事。

爹是第二天早上才赶回来的。他踏着没膝深的雪，背着换来的十斤白面，一进门就直奔炕头。

"让俺看看，让俺看看！"

爹的手粗糙得很，满是茧子和裂口，那是常年干农活留下的。他小心翼翼地接过我，盯着我看了半天，突然咧嘴笑了："这小子，眉眼像俺。"

娘在一旁说："像你？你那粗眉毛大眼睛，可别祸害了孩子。"

爹不乐意了："咋是祸害？俺这叫浓眉大眼，有精神！"

我是家里的第三个孩子。上面有两个姐姐，大姐比我大六岁，二姐大我三岁。后来又有了弟弟和妹妹，加上爹娘，我们一家七口人，挤在三间土坯房里。

那土坯房，是爷爷那辈儿盖的。墙是黄泥巴夯的，外面糊着一层麦秸泥，下雨天偶尔会往下渗水。屋顶铺的是灰瓦，年头久了，有几块已经碎了，爹每年入冬前都要爬上去修补一番。

窗户纸是娘糊的，刷了一层桐油，透着点光。到了刮大风的日子，窗户纸就呼啦呼啦响，娘就会拿着面糊再补一补。

炕是家里最暖和的地方。那盘大炕占了半间屋子，铺着一层芦苇席子，席子上是娘织的土布褥子。冬天的时候，灶膛里烧着玉米芯子，烟顺着炕洞走，把炕烧得热乎乎的。

我就是在这盘炕上出生的，也是在这盘炕上度过了童年。

那个年代，章丘这片土地上，家家户户都差不多。土坯房，黄泥地，院子里养着几只鸡，墙角堆着玉米秸秆。日子虽然苦，但邻里之间走动得勤，谁家有个红白喜事，全村人都来帮忙。

于家庄，顾名思义，姓于的占了一大半。我爷爷说，咱们于家的祖上，是明朝时候从山西洪洞大槐树下迁过来的。不知道是真是假，反正村里老一辈的人都这么说。

村子不大，一百多户人家，傍着一条小河。河不宽，夏天的时候能趟过去，冬天结了冰，孩子们就在上面滑冰车。村东头有一口老井，青石井台磨得溜光，那是全村人的命根子。

我就在这个小村子里，睁开了眼睛，看到了这个世界。

雪还在下。

娘抱着我，靠在热乎乎的炕头上，透过糊着桐油纸的窗户，看着外面纷纷扬扬的雪。

"这孩子，生在了雪天。"娘喃喃地说，"以后得叫他个带雪的名字。"

爹想了想："鹤炜，于鹤炜，咋样？鹤是仙鹤，炜是光明，盼着他以后能出人头地。"

娘点点头："中。"

就这样，我有了自己的名字。

于鹤炜。

虽然后来大伙儿都叫我永乐，但户口本上，写的是于鹤炜。这个名字，是爹在那个雪夜给我起的，寄托着一个庄稼汉对儿子全部的期望。

多少年后，每当我回想起自己的出生，脑海里总会浮现出那个画面：大雪纷飞的腊月，昏黄的油灯，热乎乎的土炕，还有爹娘年轻的脸庞。

那是我生命的起点。

那个贫穷却温暖的年代，那个简陋却充满爱的家，那片生我养我的土地，都深深地刻在了我的骨子里，成为我一生的底色。

---

*（本节约1800字）*
"""

    def _get_summary(self) -> str:
        return """## 前文摘要

### 第一章·第一节：雪夜降生

1966年腊月的一个雪夜，于永乐（小名鹤炜）在山东章丘于家庄的土坯房里出生。父亲于德山去镇上换粮食不在家，是隔壁的王大娘接的生。于永乐是家里第三个孩子，上面有两个姐姐。

一家七口挤在三间土坯房里，虽然贫穷但充满温暖。父亲给他起名"于鹤炜"，寄托着对儿子出人头地的期望。

**关键人物**：于德山（父亲）、母亲、王大娘（接生婆）
**关键场景**：雪夜的土坯房、热炕头
**情感基调**：温馨、朴实
"""


class LLMServiceFactory:
    """LLM 服务工厂"""
    
    @staticmethod
    def create(service_type: str = "mock", **kwargs) -> LLMService:
        """
        创建 LLM 服务实例
        
        Args:
            service_type: 服务类型 (coze_bot, mock)
            **kwargs: 服务配置参数
        """
        if service_type == "coze_bot":
            return CozeBotService(
                bot_id=kwargs.get("bot_id"),
                token=kwargs.get("token")
            )
        else:
            return MockLLMService()
    
    @staticmethod
    def get_available_service(**kwargs) -> LLMService:
        """获取第一个可用的服务"""
        # 尝试 Coze Bot
        if kwargs.get("bot_id") and kwargs.get("token"):
            service = CozeBotService(
                bot_id=kwargs["bot_id"],
                token=kwargs["token"]
            )
            if service.is_available():
                print("✅ 使用 Coze Bot 服务")
                return service
            else:
                print("⚠️ Coze Bot 不可用，使用模拟服务")
        
        # 使用模拟服务
        print("ℹ️ 使用模拟 LLM 服务（预设内容）")
        return MockLLMService()


if __name__ == "__main__":
    # 测试
    service = LLMServiceFactory.get_available_service()
    print(f"服务可用: {service.is_available()}")
    
    content = service.chat([], task_type="section_content")
    print(f"\n生成内容预览（前500字）:\n{content[:500]}...")

