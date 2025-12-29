#!/usr/bin/env python3
"""
多智能体协作框架
基于 StorySage 论文思路，实现多角色协作的传记生成系统

参考: StorySage: Conversational Autobiography Writing Powered by a Multi-Agent Framework
https://arxiv.org/abs/2506.14159
"""

import json
import asyncio
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from abc import ABC, abstractmethod


# ========================================
# 智能体角色定义
# ========================================

class AgentRole(Enum):
    """智能体角色"""
    INTERVIEWER = "interviewer"         # 访谈者 - 引导对话收集记忆
    MEMORY_CURATOR = "memory_curator"   # 记忆管理者 - 整理和组织记忆
    PLANNER = "planner"                 # 规划者 - 制定写作计划
    WRITER = "writer"                   # 撰写者 - 生成正文内容
    EDITOR = "editor"                   # 编辑者 - 审核和润色
    COORDINATOR = "coordinator"         # 协调者 - 协调各智能体


@dataclass
class AgentMessage:
    """智能体消息"""
    sender: AgentRole
    receiver: AgentRole
    content: Any
    message_type: str = "task"  # task, result, query, feedback
    timestamp: datetime = field(default_factory=datetime.now)
    priority: int = 0
    
    def to_dict(self) -> Dict:
        return {
            "sender": self.sender.value,
            "receiver": self.receiver.value,
            "content": self.content,
            "message_type": self.message_type,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority
        }


@dataclass
class Memory:
    """记忆单元"""
    id: str
    content: str
    time_period: str = ""
    location: str = ""
    characters: List[str] = field(default_factory=list)
    emotions: List[str] = field(default_factory=list)
    importance: int = 5  # 1-10
    is_used: bool = False
    source: str = "interview"  # interview, inference, supplement


@dataclass
class WritingPlan:
    """写作计划"""
    chapter_num: int
    chapter_title: str
    sections: List[Dict]
    time_period: str
    theme: str
    emotional_arc: str
    key_memories: List[str]


# ========================================
# 基础智能体类
# ========================================

class BaseAgent(ABC):
    """智能体基类"""
    
    def __init__(self, role: AgentRole, llm_client: Any = None):
        self.role = role
        self.llm_client = llm_client
        self.message_queue: List[AgentMessage] = []
        self.state: Dict = {}
    
    @abstractmethod
    async def process(self, message: AgentMessage) -> Optional[AgentMessage]:
        """处理消息"""
        pass
    
    def receive_message(self, message: AgentMessage):
        """接收消息"""
        self.message_queue.append(message)
    
    def send_message(self, receiver: AgentRole, content: Any, 
                     message_type: str = "task") -> AgentMessage:
        """发送消息"""
        return AgentMessage(
            sender=self.role,
            receiver=receiver,
            content=content,
            message_type=message_type
        )


# ========================================
# 具体智能体实现
# ========================================

class InterviewerAgent(BaseAgent):
    """访谈者智能体 - 引导对话收集记忆"""
    
    def __init__(self, llm_client=None):
        super().__init__(AgentRole.INTERVIEWER, llm_client)
        self.interview_topics = [
            "童年记忆", "求学经历", "工作生涯", "家庭生活",
            "重要转折", "人生感悟", "难忘的人", "遗憾与骄傲"
        ]
        self.current_topic_idx = 0
    
    async def process(self, message: AgentMessage) -> Optional[AgentMessage]:
        """处理消息 - 提取记忆片段"""
        if message.message_type == "task":
            # 从访谈文本中提取记忆
            interview_text = message.content.get("interview_text", "")
            memories = await self._extract_memories(interview_text)
            
            return self.send_message(
                receiver=AgentRole.MEMORY_CURATOR,
                content={"memories": memories},
                message_type="result"
            )
        return None
    
    async def _extract_memories(self, text: str) -> List[Memory]:
        """提取记忆片段"""
        # 模拟记忆提取
        memories = []
        
        # 按段落分割
        paragraphs = text.split("\n\n")
        
        for i, para in enumerate(paragraphs):
            if len(para) > 50:
                memory = Memory(
                    id=f"mem_{i+1}",
                    content=para.strip(),
                    importance=5
                )
                memories.append(memory)
        
        return memories
    
    def generate_follow_up_question(self, memories: List[Memory]) -> str:
        """生成追问问题"""
        if self.current_topic_idx < len(self.interview_topics):
            topic = self.interview_topics[self.current_topic_idx]
            self.current_topic_idx += 1
            return f"能详细说说您的{topic}吗？"
        return ""


class MemoryCuratorAgent(BaseAgent):
    """记忆管理者智能体 - 整理和组织记忆"""
    
    def __init__(self, llm_client=None):
        super().__init__(AgentRole.MEMORY_CURATOR, llm_client)
        self.memory_bank: List[Memory] = []
        self.timeline: Dict[str, List[Memory]] = {}
    
    async def process(self, message: AgentMessage) -> Optional[AgentMessage]:
        """处理消息 - 整理记忆"""
        if message.message_type == "result":
            memories = message.content.get("memories", [])
            organized = await self._organize_memories(memories)
            
            return self.send_message(
                receiver=AgentRole.PLANNER,
                content=organized,
                message_type="result"
            )
        return None
    
    async def _organize_memories(self, memories: List[Memory]) -> Dict:
        """组织记忆"""
        # 添加到记忆库
        self.memory_bank.extend(memories)
        
        # 按时间分组
        timeline = {}
        for mem in self.memory_bank:
            period = mem.time_period or "unknown"
            if period not in timeline:
                timeline[period] = []
            timeline[period].append(mem)
        
        # 按重要性排序
        for period in timeline:
            timeline[period].sort(key=lambda m: m.importance, reverse=True)
        
        return {
            "memories": [m.__dict__ for m in self.memory_bank],
            "timeline": timeline,
            "total_count": len(self.memory_bank)
        }
    
    def get_memories_for_chapter(self, chapter_num: int, 
                                  time_period: str) -> List[Memory]:
        """获取章节相关记忆"""
        return [m for m in self.memory_bank 
                if m.time_period == time_period and not m.is_used]


class PlannerAgent(BaseAgent):
    """规划者智能体 - 制定写作计划"""
    
    def __init__(self, llm_client=None):
        super().__init__(AgentRole.PLANNER, llm_client)
        self.chapter_plans: List[WritingPlan] = []
    
    async def process(self, message: AgentMessage) -> Optional[AgentMessage]:
        """处理消息 - 创建写作计划"""
        if message.message_type == "result":
            memories_data = message.content
            plan = await self._create_plan(memories_data)
            
            return self.send_message(
                receiver=AgentRole.COORDINATOR,
                content={"plan": plan},
                message_type="result"
            )
        return None
    
    async def _create_plan(self, memories_data: Dict) -> Dict:
        """创建写作计划"""
        # 生成8章计划
        chapter_templates = [
            ("雪夜出生的鹤炜", "1966-1973年", "童年", "从出生到入学"),
            ("土坯教室的新华字典", "1973-1981年", "求学", "艰苦求学"),
            ("青春的抉择", "1981-1984年", "成长", "迷茫与选择"),
            ("工厂岁月", "1984-1988年", "奋斗", "初入社会"),
            ("成家立业", "1988-1997年", "责任", "结婚生子"),
            ("风雨飘摇", "1997-2000年", "困境", "下岗风波"),
            ("东山再起", "2000-2010年", "重生", "创业奋斗"),
            ("回望人生", "2010-2024年", "感悟", "人生总结")
        ]
        
        chapters = []
        for i, (title, period, theme, arc) in enumerate(chapter_templates, 1):
            chapters.append({
                "chapter_num": i,
                "title": title,
                "time_period": period,
                "theme": theme,
                "emotional_arc": arc,
                "sections": self._plan_sections(i, theme)
            })
        
        return {"chapters": chapters}
    
    def _plan_sections(self, chapter_num: int, theme: str) -> List[Dict]:
        """规划子节"""
        section_templates = {
            1: ["雪夜降生", "于家庄的于姓家族", "西屋六口之家", "父亲于德山",
                "母亲的童年", "大姐和二姐", "村里的老井和老槐树", 
                "夏天的蝈蝈和蜻蜓", "冬天的冰车和雪人", "第一次见到县城"],
            2: ["入学第一天", "老师李先生", "新华字典的故事", "放学路上",
                "农忙时节", "冬天的早读", "考试的日子", 
                "同学们", "毕业那天", "升学的希望"],
            3: ["初中岁月", "高中生活", "关于未来的迷茫", "工作还是继续读书",
                "父亲的意见", "母亲的期望", "最终的决定",
                "离开村庄", "进入工厂", "新的开始"],
            4: ["化肥厂的第一天", "师傅们", "技术学习", "工友情谊",
                "第一份工资", "给家里寄钱", "工厂的生活",
                "业余时间", "认识她", "爱情萌芽"],
            5: ["相亲的日子", "恋爱时光", "双方父母", "婚礼准备",
                "新婚生活", "怀孕的喜悦", "孩子出生",
                "三口之家", "育儿艰辛", "幸福时刻"],
            6: ["工厂效益下滑", "裁员风波", "下岗通知", "迷茫的日子",
                "妻子的支持", "四处找工作", "碰壁的经历",
                "转机出现", "艰难抉择", "重新出发"],
            7: ["创业初期", "第一辆货车", "跑运输的日子", "生意渐起",
                "扩大规模", "雇佣员工", "行业变化",
                "稳定发展", "子女教育", "事业有成"],
            8: ["退居二线", "含饴弄孙", "回顾往事", "时代变迁",
                "故人重逢", "家族传承", "人生感悟",
                "给后辈的话", "晚年生活", "此生无憾"]
        }
        
        sections = section_templates.get(chapter_num, [f"第{i}节" for i in range(1, 11)])
        return [{"num": i+1, "title": title} for i, title in enumerate(sections)]


class WriterAgent(BaseAgent):
    """撰写者智能体 - 生成正文内容"""
    
    def __init__(self, llm_client=None):
        super().__init__(AgentRole.WRITER, llm_client)
        self.writing_style = {
            "perspective": "first_person",  # 第一人称
            "tone": "warm_restrained",      # 温暖克制
            "language": "colloquial"        # 口语化
        }
    
    async def process(self, message: AgentMessage) -> Optional[AgentMessage]:
        """处理消息 - 生成内容"""
        if message.message_type == "task":
            section_info = message.content
            content = await self._write_section(section_info)
            
            return self.send_message(
                receiver=AgentRole.EDITOR,
                content={"section": section_info, "content": content},
                message_type="result"
            )
        return None
    
    async def _write_section(self, section_info: Dict) -> str:
        """生成一节内容"""
        # 这里应该调用LLM生成内容
        # 目前使用模板
        title = section_info.get("title", "")
        chapter_num = section_info.get("chapter_num", 1)
        
        return self._generate_mock_content(chapter_num, title)
    
    def _generate_mock_content(self, chapter_num: int, title: str) -> str:
        """生成模拟内容"""
        # 模拟5000字内容
        paragraphs = []
        
        # 开头
        paragraphs.append(f"# {title}\n")
        paragraphs.append("那是很久以前的事了，现在回想起来，依然历历在目。")
        
        # 发展（多个段落）
        for i in range(25):
            paragraphs.append(
                f"那时候的日子虽然清苦，却也有别样的温馨。" +
                "村里的老人常说，吃得苦中苦，方为人上人。" +
                "这话我一直记在心里，成了我一辈子的座右铭。" +
                "记得有一次，父亲带我去镇上赶集，那是我第一次见到那么多人。" +
                "集市上人来人往，叫卖声此起彼伏，好不热闹。" +
                "父亲给我买了一根糖葫芦，那甜蜜的滋味，我至今难忘。" +
                "回家的路上，父亲语重心长地对我说：'娃啊，好好念书，将来走出这个小村子。'"
            )
        
        # 结尾
        paragraphs.append("* * *")
        paragraphs.append("时光荏苒，岁月如梭。那些年少时的记忆，如今想来，都成了我最珍贵的财富。")
        
        return "\n\n".join(paragraphs)


class EditorAgent(BaseAgent):
    """编辑者智能体 - 审核和润色"""
    
    def __init__(self, llm_client=None):
        super().__init__(AgentRole.EDITOR, llm_client)
        self.quality_standards = {
            "min_words": 5000,
            "max_words": 6000,
            "min_dialogues": 10,
            "forbidden_phrases": ["热泪盈眶", "心情无比", "激动万分"]
        }
    
    async def process(self, message: AgentMessage) -> Optional[AgentMessage]:
        """处理消息 - 审核内容"""
        if message.message_type == "result":
            section_data = message.content
            review = await self._review_content(section_data)
            
            return self.send_message(
                receiver=AgentRole.COORDINATOR,
                content={"section": section_data["section"], 
                        "content": section_data["content"],
                        "review": review},
                message_type="result"
            )
        return None
    
    async def _review_content(self, section_data: Dict) -> Dict:
        """审核内容"""
        content = section_data.get("content", "")
        
        issues = []
        word_count = len(content)
        
        # 字数检查
        if word_count < self.quality_standards["min_words"]:
            issues.append({
                "type": "word_count",
                "severity": "error",
                "message": f"字数不足: {word_count} < {self.quality_standards['min_words']}"
            })
        
        # 对话检查
        dialogue_count = content.count('"') + content.count('"')
        if dialogue_count < self.quality_standards["min_dialogues"] * 2:
            issues.append({
                "type": "dialogue",
                "severity": "warning",
                "message": f"对话较少: {dialogue_count // 2} 处"
            })
        
        # 禁止词检查
        for phrase in self.quality_standards["forbidden_phrases"]:
            if phrase in content:
                issues.append({
                    "type": "style",
                    "severity": "warning",
                    "message": f"包含禁止表达: '{phrase}'"
                })
        
        return {
            "passed": len([i for i in issues if i["severity"] == "error"]) == 0,
            "word_count": word_count,
            "issues": issues
        }


class CoordinatorAgent(BaseAgent):
    """协调者智能体 - 协调各智能体"""
    
    def __init__(self, llm_client=None):
        super().__init__(AgentRole.COORDINATOR, llm_client)
        self.agents: Dict[AgentRole, BaseAgent] = {}
        self.completed_sections: List[Dict] = []
        self.current_chapter = 1
        self.current_section = 1
    
    async def process(self, message: AgentMessage) -> Optional[AgentMessage]:
        """处理消息 - 协调各智能体"""
        # 协调者主要通过 orchestrate 方法工作
        return None
    
    def register_agent(self, agent: BaseAgent):
        """注册智能体"""
        self.agents[agent.role] = agent
    
    async def orchestrate(self, interview_text: str) -> Dict:
        """协调整个生成流程"""
        # 1. 访谈者提取记忆
        interviewer = self.agents.get(AgentRole.INTERVIEWER)
        if interviewer:
            msg = AgentMessage(
                sender=AgentRole.COORDINATOR,
                receiver=AgentRole.INTERVIEWER,
                content={"interview_text": interview_text},
                message_type="task"
            )
            result = await interviewer.process(msg)
            
            # 2. 记忆管理者整理
            curator = self.agents.get(AgentRole.MEMORY_CURATOR)
            if curator and result:
                result = await curator.process(result)
            
            # 3. 规划者制定计划
            planner = self.agents.get(AgentRole.PLANNER)
            if planner and result:
                result = await planner.process(result)
        
        # 4. 获取计划
        plan = result.content if result else {"plan": {"chapters": []}}
        chapters = plan.get("plan", {}).get("chapters", [])
        
        # 5. 逐章逐节生成
        writer = self.agents.get(AgentRole.WRITER)
        editor = self.agents.get(AgentRole.EDITOR)
        
        generated_chapters = []
        
        for chapter in chapters[:1]:  # 演示只生成第一章
            chapter_data = {
                "title": chapter["title"],
                "time_period": chapter["time_period"],
                "sections": []
            }
            
            for section in chapter["sections"]:
                section_info = {
                    "chapter_num": chapter["chapter_num"],
                    "section_num": section["num"],
                    "title": section["title"],
                    "theme": chapter["theme"]
                }
                
                # 撰写者生成
                if writer:
                    msg = AgentMessage(
                        sender=AgentRole.COORDINATOR,
                        receiver=AgentRole.WRITER,
                        content=section_info,
                        message_type="task"
                    )
                    result = await writer.process(msg)
                    
                    # 编辑者审核
                    if editor and result:
                        result = await editor.process(result)
                    
                    if result:
                        chapter_data["sections"].append({
                            "title": section["title"],
                            "content": result.content.get("content", ""),
                            "review": result.content.get("review", {})
                        })
            
            generated_chapters.append(chapter_data)
        
        return {
            "title": "父亲的山河岁月",
            "subtitle": "一个普通人的不平凡人生",
            "chapters": generated_chapters
        }


# ========================================
# 多智能体系统
# ========================================

class MultiAgentSystem:
    """多智能体系统"""
    
    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.coordinator = CoordinatorAgent(llm_client)
        
        # 创建并注册所有智能体
        agents = [
            InterviewerAgent(llm_client),
            MemoryCuratorAgent(llm_client),
            PlannerAgent(llm_client),
            WriterAgent(llm_client),
            EditorAgent(llm_client)
        ]
        
        for agent in agents:
            self.coordinator.register_agent(agent)
    
    async def generate_biography(self, interview_text: str) -> Dict:
        """生成传记"""
        return await self.coordinator.orchestrate(interview_text)


# ========================================
# 主函数
# ========================================

async def main():
    """主函数"""
    print("=" * 60)
    print("多智能体协作框架 - 人生传记生成")
    print("=" * 60)
    
    # 模拟访谈文本
    interview_text = """
    我叫于永乐，1966年腊月二十三出生在山东章丘于家庄。
    那天晚上下大雪，我娘生我的时候，外面雪下得正紧。
    我爹在外面屋子里等着，心里着急得很。
    等听到我的哭声，他才放下心来。
    
    于家庄是个小村子，全村都姓于。
    我们家住在村西头，是三间土坯房。
    我爹叫于德山，是个老实巴交的庄稼人。
    我娘姓李，是隔壁村嫁过来的。
    
    我还有两个姐姐，大姐比我大八岁，二姐比我大五岁。
    从小她们就照顾我，没少操心。
    """
    
    # 创建多智能体系统
    system = MultiAgentSystem()
    
    # 生成传记
    print("\n开始生成...")
    result = await system.generate_biography(interview_text)
    
    # 输出结果
    print(f"\n✅ 生成完成！")
    print(f"书名: {result['title']}")
    print(f"章节数: {len(result['chapters'])}")
    
    for chapter in result["chapters"]:
        print(f"\n第{result['chapters'].index(chapter)+1}章: {chapter['title']}")
        print(f"子节数: {len(chapter['sections'])}")
        
        total_words = sum(len(s["content"]) for s in chapter["sections"])
        print(f"总字数: {total_words:,}")


if __name__ == "__main__":
    asyncio.run(main())

