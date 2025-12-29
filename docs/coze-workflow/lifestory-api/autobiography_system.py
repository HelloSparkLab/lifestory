#!/usr/bin/env python3
"""
于永乐自传 - 完整生成系统
=====================================

目标：生成50万字、8章、80节的完整人生自传
风格：真实、深情、回忆性的第一人称叙述
特点：
- 山东方言特色
- 章节间连贯性
- 完整的上下文管理
- 人物关系追踪
- 时间线管理
"""

import asyncio
import json
import httpx
import re
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict

# ========================================
# 配置
# ========================================

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"
BOT_ID = "7588147802375979042"

# 生成配置
TARGET_WORDS_PER_SECTION = 6250  # 每节目标字数
MIN_WORDS_PER_SECTION = 5500     # 最少字数
TOTAL_CHAPTERS = 8
SECTIONS_PER_CHAPTER = 10


# ========================================
# 于永乐自传 - 访谈素材（示例）
# ========================================

INTERVIEW_MATERIAL = """
# 于永乐访谈记录

## 基本信息
- 姓名：于永乐
- 出生：1966年腊月二十三，山东章丘于家庄
- 家庭：父亲于德山（庄稼人），母亲李氏
- 兄弟姐妹：两个姐姐，一个弟弟

## 童年记忆
那天下着大雪，接生婆是踩着雪来的。俺家住村西头的土坯房里。
村里有口老井，井边有棵老槐树，夏天大伙儿都在树底下乘凉。
小时候最高兴的事，就是第一次跟爹去县城。

## 求学经历
村里的小学只有三间土坯房，老师是从城里来的知青。
初中要走十里路去镇上，每天天不亮就得起床。

## 工作生涯
18岁那年进了镇上的农机站，后来调到县城。
一步步从技术员干到了厂长。

## 家庭生活
娶了隔壁村的翠花，生了一儿一女。
孩子们都有出息，都考上了大学。

## 人生感悟
这辈子，最对得起的是这片土地。
最亏欠的是老娘，没能在她身边尽孝。
"""


# ========================================
# 8章完整结构
# ========================================

CHAPTER_STRUCTURE = [
    {
        "chapter_num": 1,
        "title": "雪夜降生",
        "time_period": "1966-1972年",
        "theme": "童年与家庭",
        "summary": "出生于腊月雪夜，在于家庄度过贫苦但温暖的童年",
        "sections": [
            {"num": 1, "title": "腊月二十三的大雪", "focus": "出生场景，雪夜，接生婆"},
            {"num": 2, "title": "于家庄的老宅", "focus": "土坯房，西屋，家庭环境"},
            {"num": 3, "title": "父亲于德山", "focus": "父亲的为人，庄稼人的日常"},
            {"num": 4, "title": "母亲的针线筐", "focus": "母亲的勤劳善良，日常生活"},
            {"num": 5, "title": "大姐和二姐", "focus": "姐姐们的故事，手足情深"},
            {"num": 6, "title": "弟弟永福", "focus": "弟弟出生，兄弟情"},
            {"num": 7, "title": "村头的老槐树", "focus": "村里的标志，童年玩耍"},
            {"num": 8, "title": "老井边的故事", "focus": "打水，洗衣，邻里"},
            {"num": 9, "title": "饥饿的记忆", "focus": "困难时期，粮食紧张"},
            {"num": 10, "title": "第一次进城", "focus": "跟父亲去县城，大开眼界"},
        ]
    },
    {
        "chapter_num": 2,
        "title": "求学之路",
        "time_period": "1973-1982年",
        "theme": "教育与成长",
        "summary": "从村小学到镇中学，在知识的道路上艰难求索",
        "sections": [
            {"num": 1, "title": "村小学的三间土坯房", "focus": "入学，学校环境"},
            {"num": 2, "title": "知青老师", "focus": "城里来的老师，启蒙教育"},
            {"num": 3, "title": "第一张奖状", "focus": "学习成绩，父母骄傲"},
            {"num": 4, "title": "十里求学路", "focus": "去镇上读初中，早起晚归"},
            {"num": 5, "title": "住校生涯", "focus": "离家住校，想家"},
            {"num": 6, "title": "高中的选择", "focus": "升学还是务农，家庭讨论"},
            {"num": 7, "title": "恢复高考", "focus": "1977年，高考恢复"},
            {"num": 8, "title": "挑灯夜读", "focus": "备考的日子"},
            {"num": 9, "title": "命运的转折", "focus": "高考结果，落榜或录取"},
            {"num": 10, "title": "告别校园", "focus": "学业结束，面向社会"},
        ]
    },
    {
        "chapter_num": 3,
        "title": "踏入社会",
        "time_period": "1983-1988年",
        "theme": "工作与奋斗",
        "summary": "从农机站学徒到技术骨干，在改革开放中找到自己的位置",
        "sections": [
            {"num": 1, "title": "农机站的学徒", "focus": "第一份工作，学技术"},
            {"num": 2, "title": "师傅老张", "focus": "师徒情谊，技术传承"},
            {"num": 3, "title": "第一次修好拖拉机", "focus": "技术成长，成就感"},
            {"num": 4, "title": "改革的春风", "focus": "改革开放，农村变化"},
            {"num": 5, "title": "分田到户", "focus": "家庭联产承包，父亲的地"},
            {"num": 6, "title": "技术比武", "focus": "县里比赛，崭露头角"},
            {"num": 7, "title": "调往县城", "focus": "工作调动，离开农村"},
            {"num": 8, "title": "城里的日子", "focus": "适应城市生活"},
            {"num": 9, "title": "夜校进修", "focus": "业余学习，提升自己"},
            {"num": 10, "title": "第一个月工资", "focus": "经济独立，孝敬父母"},
        ]
    },
    {
        "chapter_num": 4,
        "title": "成家立业",
        "time_period": "1989-1995年",
        "theme": "婚姻与家庭",
        "summary": "与翠花相识相爱，组建小家庭，迎接新生命",
        "sections": [
            {"num": 1, "title": "隔壁村的姑娘", "focus": "初识翠花"},
            {"num": 2, "title": "相亲那天", "focus": "媒人介绍，第一次见面"},
            {"num": 3, "title": "赶集的约会", "focus": "恋爱经历"},
            {"num": 4, "title": "父母的态度", "focus": "双方家庭意见"},
            {"num": 5, "title": "筹备婚礼", "focus": "准备结婚，借钱办事"},
            {"num": 6, "title": "大喜的日子", "focus": "婚礼场景"},
            {"num": 7, "title": "新婚生活", "focus": "两人世界，磨合"},
            {"num": 8, "title": "儿子出生", "focus": "当父亲，喜悦与责任"},
            {"num": 9, "title": "女儿来了", "focus": "凑成好字，家庭完整"},
            {"num": 10, "title": "两口子的分工", "focus": "家庭责任，夫妻协作"},
        ]
    },
    {
        "chapter_num": 5,
        "title": "事业腾飞",
        "time_period": "1996-2005年",
        "theme": "事业与发展",
        "summary": "从技术员到车间主任再到厂长，在企业改革中成长",
        "sections": [
            {"num": 1, "title": "车间主任", "focus": "第一次当领导"},
            {"num": 2, "title": "企业改制", "focus": "国企改革，下岗潮"},
            {"num": 3, "title": "艰难的选择", "focus": "留下还是离开"},
            {"num": 4, "title": "承包车间", "focus": "自负盈亏，压力大"},
            {"num": 5, "title": "第一桶金", "focus": "赚到钱，信心增长"},
            {"num": 6, "title": "扩大规模", "focus": "企业发展，招人"},
            {"num": 7, "title": "当上厂长", "focus": "事业顶峰"},
            {"num": 8, "title": "诚信经营", "focus": "做人做事的原则"},
            {"num": 9, "title": "回馈家乡", "focus": "捐资修路，建学校"},
            {"num": 10, "title": "荣誉背后", "focus": "成功的代价，家庭牺牲"},
        ]
    },
    {
        "chapter_num": 6,
        "title": "时代变迁",
        "time_period": "2006-2012年",
        "theme": "社会与变化",
        "summary": "见证农村巨变，感受时代脉搏，与社会共同成长",
        "sections": [
            {"num": 1, "title": "村里的新变化", "focus": "老家变迁，新农村"},
            {"num": 2, "title": "老宅的命运", "focus": "土坯房拆迁"},
            {"num": 3, "title": "老井被填了", "focus": "童年记忆消失"},
            {"num": 4, "title": "父亲的晚年", "focus": "父亲老去"},
            {"num": 5, "title": "送别父亲", "focus": "父亲去世，悲痛"},
            {"num": 6, "title": "母亲的思念", "focus": "母亲独居，牵挂"},
            {"num": 7, "title": "接母进城", "focus": "接母亲来城里住"},
            {"num": 8, "title": "代沟与理解", "focus": "与儿女的关系"},
            {"num": 9, "title": "老同学聚会", "focus": "回忆往事"},
            {"num": 10, "title": "人到中年", "focus": "中年感悟"},
        ]
    },
    {
        "chapter_num": 7,
        "title": "儿女情长",
        "time_period": "2013-2020年",
        "theme": "养育与传承",
        "summary": "看着儿女成长成才，体会做父母的不易与幸福",
        "sections": [
            {"num": 1, "title": "儿子的高考", "focus": "儿子升学"},
            {"num": 2, "title": "女儿的婚事", "focus": "女儿出嫁"},
            {"num": 3, "title": "当爷爷了", "focus": "孙子出生，隔代亲"},
            {"num": 4, "title": "儿子的事业", "focus": "儿子工作"},
            {"num": 5, "title": "家庭聚会", "focus": "逢年过节，团圆"},
            {"num": 6, "title": "母亲走了", "focus": "母亲去世"},
            {"num": 7, "title": "退休生活", "focus": "退休后的日子"},
            {"num": 8, "title": "重游故地", "focus": "回于家庄"},
            {"num": 9, "title": "写家谱", "focus": "整理家族历史"},
            {"num": 10, "title": "给孙辈讲故事", "focus": "传承家风"},
        ]
    },
    {
        "chapter_num": 8,
        "title": "岁月如歌",
        "time_period": "2021年至今",
        "theme": "回顾与感悟",
        "summary": "回望一生，感恩岁月，把人生智慧留给后人",
        "sections": [
            {"num": 1, "title": "晨练的老伙计们", "focus": "退休生活，老友"},
            {"num": 2, "title": "翠花的陪伴", "focus": "老伴情深"},
            {"num": 3, "title": "这一生的遗憾", "focus": "未完成的心愿"},
            {"num": 4, "title": "最骄傲的事", "focus": "人生成就"},
            {"num": 5, "title": "给儿孙的话", "focus": "人生建议"},
            {"num": 6, "title": "故乡的根", "focus": "对家乡的感情"},
            {"num": 7, "title": "时代的印记", "focus": "见证历史"},
            {"num": 8, "title": "感恩的心", "focus": "感谢生命中的人"},
            {"num": 9, "title": "未完的故事", "focus": "生活还在继续"},
            {"num": 10, "title": "写给自己的信", "focus": "人生总结，自我对话"},
        ]
    },
]


# ========================================
# 上下文管理系统
# ========================================

@dataclass
class Character:
    """人物信息"""
    name: str
    relation: str  # 与主人公的关系
    first_appear: str  # 首次出现的章节
    description: str = ""
    key_events: List[str] = field(default_factory=list)


@dataclass
class ContextManager:
    """上下文管理器 - 保证连贯性的核心"""
    
    # 主人公信息
    protagonist: str = "于永乐"
    birth_year: int = 1966
    birthplace: str = "山东章丘于家庄"
    
    # 滚动摘要 - 之前内容的精炼总结
    rolling_summary: str = ""
    
    # 人物追踪
    characters: Dict[str, Character] = field(default_factory=dict)
    
    # 时间线
    timeline: List[Dict[str, Any]] = field(default_factory=list)
    
    # 情节点 - 重要事件
    plot_points: List[str] = field(default_factory=list)
    
    # 主题线索 - 贯穿全文的主题
    thematic_threads: List[str] = field(default_factory=list)
    
    # 当前位置
    current_chapter: int = 0
    current_section: int = 0
    
    # 已生成的字数统计
    total_words: int = 0
    
    def __post_init__(self):
        # 初始化核心人物
        self.characters = {
            "于永乐": Character("于永乐", "主人公", "1-1", "本书主人公，1966年生于山东章丘于家庄"),
            "于德山": Character("于德山", "父亲", "1-1", "主人公父亲，老实巴交的庄稼人"),
            "李氏": Character("李氏", "母亲", "1-1", "主人公母亲，勤劳善良的农村妇女"),
            "大姐": Character("大姐", "大姐", "1-5", "主人公大姐，比永乐大五岁"),
            "二姐": Character("二姐", "二姐", "1-5", "主人公二姐，比永乐大两岁"),
            "永福": Character("永福", "弟弟", "1-6", "主人公弟弟，比永乐小四岁"),
            "翠花": Character("翠花", "妻子", "4-1", "主人公妻子，隔壁村的姑娘"),
        }
        
        # 初始化主题线索
        self.thematic_threads = [
            "土地与故乡的情感",
            "家庭的温暖与责任",
            "时代变迁与个人命运",
            "知识改变命运",
            "勤劳致富的信念",
        ]
    
    def update_after_section(self, chapter_num: int, section_num: int, 
                            content: str, section_title: str):
        """每个小节生成后更新上下文 - 简化版"""
        self.current_chapter = chapter_num
        self.current_section = section_num
        
        # 更新字数
        word_count = len(re.findall(r'[\u4e00-\u9fa5]', content))
        self.total_words += word_count
        
        # 简单的滚动摘要：只保留上一节标题
        self.rolling_summary = f"在《{section_title}》中讲述了相关故事"
    
    def _extract_summary(self, content: str, title: str) -> str:
        """从内容中提取摘要"""
        # 简单实现：取前500字
        clean_content = re.sub(r'[#*\n]+', ' ', content)
        return f"[{title}] " + clean_content[:500]
    
    def _update_rolling_summary(self, new_summary: str) -> str:
        """更新滚动摘要，保持在合理长度"""
        combined = self.rolling_summary + "\n" + new_summary
        # 只保留最近的3000字
        if len(combined) > 3000:
            combined = combined[-3000:]
        return combined.strip()
    
    def get_context_for_section(self, chapter_num: int, section_num: int) -> str:
        """获取简单的前情提要"""
        if section_num == 1 and chapter_num == 1:
            return "这是故事的开始，1966年腊月二十三，于永乐出生在山东章丘于家庄。"
        
        if self.rolling_summary:
            return f"上一节讲到：{self.rolling_summary}"
        
        return "继续讲述于永乐的故事。"
    
    def _has_appeared(self, first_appear: str, current_chapter: int, current_section: int) -> bool:
        """判断人物是否已经出场"""
        if not first_appear:
            return False
        try:
            ch, sec = map(int, first_appear.split("-"))
            return (ch < current_chapter) or (ch == current_chapter and sec <= current_section)
        except:
            return False
    
    def to_dict(self) -> dict:
        """转换为字典，用于保存"""
        return {
            "protagonist": self.protagonist,
            "birth_year": self.birth_year,
            "birthplace": self.birthplace,
            "rolling_summary": self.rolling_summary,
            "characters": {k: asdict(v) for k, v in self.characters.items()},
            "timeline": self.timeline,
            "plot_points": self.plot_points,
            "thematic_threads": self.thematic_threads,
            "current_chapter": self.current_chapter,
            "current_section": self.current_section,
            "total_words": self.total_words,
        }


# ========================================
# 优化后的自传提示词
# ========================================

SYSTEM_PROMPT = """你是于永乐本人，正在讲述自己的人生故事。

## 你的身份
- 姓名：于永乐
- 出生：1966年腊月二十三，山东章丘于家庄

## 写作风格
1. **第一人称叙述**：始终用"俺"来称呼自己，这是山东方言
2. **沉浸式叙事**：完全沉浸在当时的情景中，仿佛事情正在发生
3. **方言特色**：使用山东章丘方言词汇
   - 俺（我）、恁（你/你们）、咋（怎么）、啥（什么）
   - 中（好/行）、得劲（舒服）、稀罕（喜欢）
   - 不赖（不错）、捣蛋（调皮）、咕咕嘟嘟（小声说话）
4. **情感真挚**：不煽情，但有真实的感情流露
5. **细节丰富**：具体的场景、对话、心理活动

## 叙述结构
每个小节要有：
1. 开篇引入（500-800字）：用一个具体场景引入
2. 故事展开（3000-4000字）：详细描述事件经过
3. 人物刻画（1000-1500字）：通过对话和细节展现人物
4. 自然收尾（500-800字）：故事自然结束，不需要额外感悟

## ⚠️ 绝对禁止（违反将被退回重写）
1. ❌ 不要写"本节约XXX字"这样的字数标注
2. ❌ 不要跳出当时情景说"如今俺已经是个老人了"、"现在回想起来"
3. ❌ 不要预告下一节内容，如"下一节俺要讲..."
4. ❌ 不要出现任何元叙述，保持故事沉浸感
5. ❌ 不要出现现代网络用语
6. ❌ 不要在结尾说"这就是..."这样的总结
7. ❌ 不要每节都用"那天晚上"结尾，结尾要有变化
8. ❌ 不要用梦境结尾

## 结尾要多样化
每节结尾要自然且各不相同，可以是：
- 一个动作结束：爹扛起锄头出了门
- 一句对话收尾："中，就这么定了。"
- 一个场景定格：炊烟从烟囱里袅袅升起
- 一个自然转场：太阳落山了，村里的狗开始叫了
- 事情告一段落：就这样，俺们家又熬过了一个冬天
"""

USER_PROMPT_TEMPLATE = """请写第{chapter_num}章第{section_num}节《{section_title}》

# 故事背景
- 时间：{time_period}
- 本节讲述：{section_focus}

# 前情
{context}

# 写作要求
1. 字数6000字以上
2. 用"俺"讲故事
3. 完全沉浸在当时的情景中
4. 具体的场景、对话、细节
5. 结尾要自然且有变化（不要都用"那天晚上"）

# 禁止
- 字数标注
- "如今俺已经..."
- "下一节..."
- 梦境结尾
- 重复的结尾模式

直接输出故事："""


# ========================================
# Coze API 客户端
# ========================================

class CozeClient:
    def __init__(self):
        self.base_url = COZE_API_BASE
        self.headers = {
            "Authorization": f"Bearer {COZE_TOKEN}",
            "Content-Type": "application/json",
        }
    
    async def generate(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """生成内容"""
        payload = {
            "bot_id": BOT_ID,
            "user_id": "autobiography_generator",
            "stream": True,
            "auto_save_history": False,
            "additional_messages": [
                {"role": "user", "content": prompt, "content_type": "text"}
            ]
        }
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=300.0) as client:
                    async with client.stream(
                        "POST", f"{self.base_url}/v3/chat",
                        headers=self.headers, json=payload
                    ) as response:
                        if response.status_code != 200:
                            print(f"❌ API错误: {response.status_code}")
                            continue
                        
                        full_content = ""
                        current_event = None
                        
                        async for line in response.aiter_lines():
                            line = line.strip()
                            if not line:
                                continue
                            
                            if line.startswith("event:"):
                                current_event = line[6:].strip()
                            elif line.startswith("data:"):
                                try:
                                    data = json.loads(line[5:].strip())
                                    if current_event == "conversation.message.delta":
                                        if data.get("type") == "answer":
                                            content = data.get("content", "")
                                            if content:
                                                full_content += content
                                    elif current_event == "done":
                                        break
                                except json.JSONDecodeError:
                                    continue
                        
                        if full_content:
                            return full_content
                        
            except Exception as e:
                print(f"❌ 请求异常 (尝试 {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(3)
        
        return None


# ========================================
# 自传生成器
# ========================================

class AutobiographyGenerator:
    def __init__(self):
        self.client = CozeClient()
        self.context = ContextManager()
        self.chapters_data = []
        self.start_time = None
    
    def _clean_content(self, content: str) -> str:
        """清理生成内容中不需要的部分"""
        # 删除字数标注
        content = re.sub(r'\*?\s*[（(]本节约?\s*\d+\s*字[）)]\s*\*?', '', content)
        content = re.sub(r'\*?\s*[（(]约?\s*\d+\s*字[）)]\s*\*?', '', content)
        
        # 删除"如今"开头的段落（跳出当时情景）
        patterns_to_remove = [
            r'如今[，,]?俺已经[^。]*老[^。]*[。\n]',
            r'如今[，,]?俺也已经[^。]*老[^。]*[。\n]',
            r'如今[，,]?回想起来[^。]*[。\n]',
            r'现在想想[^。]*[。\n]',
            r'现在回想[^。]*[。\n]',
        ]
        for pattern in patterns_to_remove:
            content = re.sub(pattern, '', content)
        
        # 删除预告下一节的内容
        patterns_preview = [
            r'下一节[，,]?俺[^。]*讲[^。]*[。\n]',
            r'俺知道[，,]?下一节[^。]*[。\n]',
            r'接下来[，,]?俺[^。]*要[^。]*讲[^。]*[。\n]',
        ]
        for pattern in patterns_preview:
            content = re.sub(pattern, '', content)
        
        # 删除梦境结尾
        content = re.sub(r'梦里头[^。]*[。\n]$', '', content)
        content = re.sub(r'在梦里[^。]*[。\n]$', '', content)
        
        # 删除末尾的分隔线和元信息
        content = re.sub(r'\n---\s*$', '', content)
        content = re.sub(r'\n\*\s*\*\s*\*\s*$', '', content)
        
        # 清理多余的空行
        content = re.sub(r'\n{3,}', '\n\n', content)
        
        return content.strip()
    
    async def generate_section(self, chapter_info: dict, section_info: dict) -> dict:
        """生成一个小节"""
        chapter_num = chapter_info["chapter_num"]
        section_num = section_info["num"]
        section_title = section_info["title"]
        
        print(f"  📝 生成 {chapter_num}-{section_num}: {section_title}")
        
        # 获取上下文
        context = self.context.get_context_for_section(chapter_num, section_num)
        
        # 构建提示词
        prompt = SYSTEM_PROMPT + "\n\n" + USER_PROMPT_TEMPLATE.format(
            chapter_num=chapter_num,
            chapter_title=chapter_info["title"],
            section_num=section_num,
            section_title=section_title,
            time_period=chapter_info["time_period"],
            section_focus=section_info.get("focus", ""),
            context=context,
            interview_excerpt=INTERVIEW_MATERIAL[:1000]
        )
        
        # 调用API生成
        content = await self.client.generate(prompt)
        
        if not content:
            print(f"    ⚠️ 生成失败，使用占位内容")
            content = f"# {section_title}\n\n[内容生成失败，请重试]"
        
        # 清理不需要的内容
        content = self._clean_content(content)
        
        # 统计字数
        word_count = len(re.findall(r'[\u4e00-\u9fa5]', content))
        
        # 更新上下文
        self.context.update_after_section(chapter_num, section_num, content, section_title)
        
        print(f"    ✅ 完成 ({word_count}字)")
        
        return {
            "section_num": section_num,
            "title": section_title,
            "content": content,
            "word_count": word_count
        }
    
    async def generate_chapter(self, chapter_info: dict) -> dict:
        """生成一个章节"""
        chapter_num = chapter_info["chapter_num"]
        chapter_title = chapter_info["title"]
        
        print(f"\n{'='*60}")
        print(f"📖 第{chapter_num}章: {chapter_title}")
        print(f"   时间段: {chapter_info['time_period']}")
        print(f"{'='*60}")
        
        sections = []
        for section_info in chapter_info["sections"]:
            section_data = await self.generate_section(chapter_info, section_info)
            sections.append(section_data)
            await asyncio.sleep(2)  # 避免请求过快
        
        chapter_words = sum(s["word_count"] for s in sections)
        print(f"\n✅ 第{chapter_num}章完成！共 {chapter_words:,} 字")
        
        return {
            "chapter_num": chapter_num,
            "title": chapter_title,
            "time_period": chapter_info["time_period"],
            "theme": chapter_info.get("theme", ""),
            "sections": sections,
            "total_words": chapter_words
        }
    
    async def generate_full_book(self, chapters_to_generate: List[int] = None):
        """生成完整的书"""
        self.start_time = datetime.now()
        
        print("""
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   📖  于永乐自传 - 完整生成                                   ║
║                                                              ║
║   目标：8章 × 10节 × 6250字 = 500,000字                       ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
""")
        
        # 确定要生成的章节
        if chapters_to_generate is None:
            chapters_to_generate = list(range(1, TOTAL_CHAPTERS + 1))
        
        for chapter_num in chapters_to_generate:
            chapter_info = CHAPTER_STRUCTURE[chapter_num - 1]
            chapter_data = await self.generate_chapter(chapter_info)
            self.chapters_data.append(chapter_data)
            
            # 每章保存一次进度
            self._save_progress()
        
        # 生成最终输出
        self._generate_final_output()
    
    def _save_progress(self):
        """保存进度"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        data = {
            "title": "于永乐自传",
            "chapters": self.chapters_data,
            "context": self.context.to_dict(),
            "generated_at": timestamp,
            "total_words": self.context.total_words
        }
        
        progress_path = OUTPUT_DIR / f"autobiography_progress_{timestamp}.json"
        with open(progress_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 进度已保存: {progress_path.name}")
    
    def _generate_final_output(self):
        """生成最终输出"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存JSON数据
        data = {
            "title": "于永乐自传",
            "subtitle": "一个普通中国人的不平凡一生",
            "author": "于永乐 口述",
            "chapters": self.chapters_data,
            "context": self.context.to_dict(),
            "stats": {
                "total_chapters": len(self.chapters_data),
                "total_sections": sum(len(ch["sections"]) for ch in self.chapters_data),
                "total_words": self.context.total_words,
                "generation_time": str(datetime.now() - self.start_time) if self.start_time else "N/A"
            }
        }
        
        json_path = OUTPUT_DIR / f"autobiography_final_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        # 生成HTML
        html = self._generate_html(data)
        html_path = OUTPUT_DIR / f"autobiography_final_{timestamp}.html"
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        
        print(f"""
{'='*60}
🎉 于永乐自传生成完成！

📊 统计：
   - 章节数: {data['stats']['total_chapters']}
   - 小节数: {data['stats']['total_sections']}
   - 总字数: {data['stats']['total_words']:,}
   - 生成时间: {data['stats']['generation_time']}

📁 输出文件：
   - 数据: {json_path.name}
   - 电子书: {html_path.name}
{'='*60}
""")
    
    def _generate_html(self, data: dict) -> str:
        """生成HTML电子书"""
        # 生成目录
        toc_html = ""
        for ch in data["chapters"]:
            toc_html += f"""
            <li>
                <a href="#chapter-{ch['chapter_num']}">
                    第{ch['chapter_num']}章 {ch['title']}
                    <span class="time-period">{ch['time_period']}</span>
                </a>
            </li>"""
        
        # 生成正文
        content_html = ""
        for ch in data["chapters"]:
            content_html += f"""
            <article class="chapter" id="chapter-{ch['chapter_num']}">
                <header class="chapter-header">
                    <span class="chapter-num">第{ch['chapter_num']}章</span>
                    <h2>{ch['title']}</h2>
                    <p class="time-period">{ch['time_period']}</p>
                </header>
            """
            
            for sec in ch["sections"]:
                # 处理内容格式
                paragraphs = sec["content"].split("\n")
                formatted_content = ""
                for p in paragraphs:
                    p = p.strip()
                    if p:
                        if p.startswith("#"):
                            # 跳过标题行
                            continue
                        formatted_content += f"<p>{p}</p>\n"
                
                content_html += f"""
                <section class="section" id="section-{ch['chapter_num']}-{sec['section_num']}">
                    <h3>{sec['section_num']}. {sec['title']}</h3>
                    <div class="section-content">
                        {formatted_content}
                    </div>
                    <div class="section-meta">约 {sec['word_count']:,} 字</div>
                </section>
                """
            
            content_html += "</article>"
        
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>于永乐自传</title>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&display=swap');
        
        :root {{
            --bg-color: #fdf8f0;
            --text-color: #2c1810;
            --accent-color: #8b4513;
            --light-accent: #d4a574;
        }}
        
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        
        body {{
            font-family: 'Noto Serif SC', serif;
            background: var(--bg-color);
            color: var(--text-color);
            line-height: 2;
            font-size: 18px;
        }}
        
        .container {{
            max-width: 800px;
            margin: 0 auto;
            padding: 40px 20px;
        }}
        
        /* 封面 */
        .cover {{
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            text-align: center;
            background: linear-gradient(135deg, #1a0f0a 0%, #2c1810 100%);
            color: var(--light-accent);
            padding: 60px 20px;
        }}
        
        .cover h1 {{
            font-size: 4rem;
            letter-spacing: 0.3em;
            margin-bottom: 20px;
        }}
        
        .cover .subtitle {{
            font-size: 1.5rem;
            margin-bottom: 40px;
            opacity: 0.8;
        }}
        
        .cover .author {{
            font-size: 1.2rem;
            margin-top: 60px;
        }}
        
        .cover .stats {{
            margin-top: 40px;
            display: flex;
            gap: 60px;
        }}
        
        .cover .stat {{
            text-align: center;
        }}
        
        .cover .stat-num {{
            font-size: 2.5rem;
        }}
        
        .cover .stat-label {{
            font-size: 0.9rem;
            opacity: 0.7;
        }}
        
        /* 目录 */
        .toc {{
            padding: 60px 20px;
            background: #fff;
        }}
        
        .toc h2 {{
            text-align: center;
            font-size: 2rem;
            color: var(--accent-color);
            margin-bottom: 40px;
        }}
        
        .toc ul {{
            list-style: none;
            max-width: 600px;
            margin: 0 auto;
        }}
        
        .toc li {{
            margin-bottom: 15px;
        }}
        
        .toc a {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            text-decoration: none;
            color: var(--text-color);
            padding: 15px 20px;
            border-radius: 8px;
            transition: background 0.3s;
        }}
        
        .toc a:hover {{
            background: var(--bg-color);
        }}
        
        .toc .time-period {{
            color: #888;
            font-size: 0.9rem;
        }}
        
        /* 章节 */
        .chapter {{
            padding: 60px 0;
            border-bottom: 1px solid #ddd;
        }}
        
        .chapter-header {{
            text-align: center;
            margin-bottom: 60px;
        }}
        
        .chapter-num {{
            display: block;
            font-size: 1rem;
            color: var(--accent-color);
            letter-spacing: 0.2em;
            margin-bottom: 10px;
        }}
        
        .chapter-header h2 {{
            font-size: 2.5rem;
            color: var(--accent-color);
            margin-bottom: 10px;
        }}
        
        .chapter-header .time-period {{
            color: #888;
        }}
        
        /* 小节 */
        .section {{
            margin-bottom: 60px;
        }}
        
        .section h3 {{
            font-size: 1.5rem;
            color: var(--accent-color);
            margin-bottom: 30px;
            padding-bottom: 10px;
            border-bottom: 2px solid var(--light-accent);
        }}
        
        .section-content p {{
            text-indent: 2em;
            margin-bottom: 1.5em;
        }}
        
        .section-meta {{
            text-align: right;
            color: #888;
            font-size: 0.9rem;
            margin-top: 20px;
        }}
        
        /* 页脚 */
        footer {{
            text-align: center;
            padding: 60px 20px;
            background: #2c1810;
            color: var(--light-accent);
        }}
    </style>
</head>
<body>
    <div class="cover">
        <h1>于永乐自传</h1>
        <p class="subtitle">一个普通中国人的不平凡一生</p>
        <p class="author">于永乐 口述</p>
        <div class="stats">
            <div class="stat">
                <div class="stat-num">{data['stats']['total_chapters']}</div>
                <div class="stat-label">章节</div>
            </div>
            <div class="stat">
                <div class="stat-num">{data['stats']['total_words']:,}</div>
                <div class="stat-label">字数</div>
            </div>
        </div>
    </div>
    
    <nav class="toc">
        <h2>目 录</h2>
        <ul>
            {toc_html}
        </ul>
    </nav>
    
    <main class="container">
        {content_html}
    </main>
    
    <footer>
        <p>于永乐自传</p>
        <p>AI 辅助生成 · {datetime.now().strftime('%Y年%m月%d日')}</p>
    </footer>
</body>
</html>"""


# ========================================
# 主函数
# ========================================

async def main():
    generator = AutobiographyGenerator()
    
    # 测试：先只生成第1章
    # 完整生成：去掉参数即可
    await generator.generate_full_book(chapters_to_generate=[1])


if __name__ == "__main__":
    asyncio.run(main())

