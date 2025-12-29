#!/usr/bin/env python3
"""
8章完整内容模板
为每章提供详细的结构模板和示例内容
"""

from typing import Dict, List
from dataclasses import dataclass, field


@dataclass
class SectionTemplate:
    """子节模板"""
    title: str
    type: str  # scene/narrative/dialogue/mixed
    time_hint: str
    location: str
    characters: List[str]
    core_event: str
    emotional_tone: str
    word_count: int = 5500
    key_points: List[str] = field(default_factory=list)
    sensory_details: Dict[str, str] = field(default_factory=dict)


@dataclass
class ChapterTemplate:
    """章节模板"""
    chapter_num: int
    title: str
    time_period: str
    age_range: str
    theme: str
    emotional_arc: str
    summary: str
    sections: List[SectionTemplate] = field(default_factory=list)


# ========================================
# 8章完整模板
# ========================================

CHAPTER_TEMPLATES = [
    # 第一章：童年
    ChapterTemplate(
        chapter_num=1,
        title="雪夜出生的鹤炜",
        time_period="1966-1973年",
        age_range="0-7岁",
        theme="童年",
        emotional_arc="温馨→纯真→好奇→期待",
        summary="从出生到入学前的童年时光，在于家庄村西头的土坯房里，与父母姐姐一起度过的最初记忆。",
        sections=[
            SectionTemplate(
                title="雪夜降生",
                type="scene",
                time_hint="1966年腊月二十三夜",
                location="于家庄西头土坯房",
                characters=["父亲于德山", "母亲李氏", "接生婆"],
                core_event="大雪夜出生",
                emotional_tone="温馨紧张",
                key_points=["大雪", "父亲焦急", "第一声啼哭", "取名鹤炜"],
                sensory_details={
                    "visual": "鹅毛大雪、煤油灯昏黄光芒",
                    "auditory": "婴儿啼哭、风雪呼啸",
                    "tactile": "寒冷、温暖的炕"
                }
            ),
            SectionTemplate(
                title="于家庄的于姓家族",
                type="narrative",
                time_hint="追溯家族历史",
                location="于家庄全村",
                characters=["祖辈", "族人"],
                core_event="介绍家族背景",
                emotional_tone="平实",
                key_points=["村名由来", "家族谱系", "村庄布局"]
            ),
            SectionTemplate(
                title="西屋六口之家",
                type="scene",
                time_hint="童年日常",
                location="自家土坯房",
                characters=["父亲", "母亲", "大姐", "二姐"],
                core_event="家庭日常生活",
                emotional_tone="温馨",
                key_points=["三间土坯房", "六口人", "拥挤但温暖"]
            ),
            SectionTemplate(
                title="父亲于德山",
                type="mixed",
                time_hint="童年视角",
                location="家中、田间",
                characters=["父亲于德山"],
                core_event="描写父亲形象",
                emotional_tone="敬爱",
                key_points=["老实巴交", "勤劳", "沉默寡言", "严厉但爱护"]
            ),
            SectionTemplate(
                title="母亲的童年",
                type="narrative",
                time_hint="母亲讲述",
                location="家中炕上",
                characters=["母亲李氏"],
                core_event="母亲的故事",
                emotional_tone="怀念",
                key_points=["外婆家", "嫁到于家庄", "持家有道"]
            ),
            SectionTemplate(
                title="大姐和二姐",
                type="scene",
                time_hint="童年日常",
                location="家中、村里",
                characters=["大姐", "二姐"],
                core_event="姐弟情深",
                emotional_tone="温暖",
                key_points=["年龄差距", "照顾弟弟", "姐弟互动"]
            ),
            SectionTemplate(
                title="村里的老井和老槐树",
                type="scene",
                time_hint="夏日傍晚",
                location="村中老井、老槐树下",
                characters=["村民", "孩子们"],
                core_event="村庄记忆",
                emotional_tone="悠闲",
                key_points=["打水", "乘凉", "听故事"]
            ),
            SectionTemplate(
                title="夏天的蝈蝈和蜻蜓",
                type="scene",
                time_hint="夏日",
                location="田野、河边",
                characters=["小伙伴们"],
                core_event="童年游戏",
                emotional_tone="欢乐",
                key_points=["捉蝈蝈", "抓蜻蜓", "下河摸鱼"]
            ),
            SectionTemplate(
                title="冬天的冰车和雪人",
                type="scene",
                time_hint="冬日",
                location="村里池塘、院子",
                characters=["小伙伴们"],
                core_event="冬季玩耍",
                emotional_tone="快乐",
                key_points=["滑冰车", "堆雪人", "烤红薯"]
            ),
            SectionTemplate(
                title="第一次见到县城",
                type="scene",
                time_hint="六七岁",
                location="县城集市",
                characters=["父亲"],
                core_event="随父赶集",
                emotional_tone="新奇兴奋",
                key_points=["人山人海", "糖葫芦", "父亲的期望"]
            )
        ]
    ),
    
    # 第二章：求学
    ChapterTemplate(
        chapter_num=2,
        title="土坯教室的新华字典",
        time_period="1973-1981年",
        age_range="7-15岁",
        theme="求学",
        emotional_arc="渴望→艰辛→坚持→成长",
        summary="从入学到初中毕业，在简陋的土坯教室里求知若渴，一本破旧的新华字典成为最珍贵的宝贝。",
        sections=[
            SectionTemplate(
                title="入学第一天",
                type="scene",
                time_hint="1973年秋",
                location="村小学",
                characters=["老师", "同学"],
                core_event="第一天上学",
                emotional_tone="紧张期待",
                key_points=["新书包", "土坯教室", "第一课"]
            ),
            SectionTemplate(
                title="老师李先生",
                type="mixed",
                time_hint="求学期间",
                location="学校",
                characters=["李老师"],
                core_event="恩师形象",
                emotional_tone="尊敬感激",
                key_points=["严厉", "关爱", "影响一生"]
            ),
            SectionTemplate(
                title="新华字典的故事",
                type="scene",
                time_hint="小学三年级",
                location="家中、学校",
                characters=["父亲", "李老师"],
                core_event="得到字典",
                emotional_tone="珍惜感动",
                key_points=["省吃俭用", "父亲买书", "如获至宝"]
            ),
            SectionTemplate(
                title="放学路上",
                type="scene",
                time_hint="日常",
                location="村间小路",
                characters=["同学们"],
                core_event="放学时光",
                emotional_tone="轻松",
                key_points=["田间小路", "嬉戏打闹", "季节变化"]
            ),
            SectionTemplate(
                title="农忙时节",
                type="scene",
                time_hint="夏秋收获季",
                location="田间",
                characters=["家人"],
                core_event="农忙帮工",
                emotional_tone="辛苦",
                key_points=["半工半读", "割麦子", "晒粮食"]
            ),
            SectionTemplate(
                title="冬天的早读",
                type="scene",
                time_hint="冬日清晨",
                location="土坯教室",
                characters=["同学们"],
                core_event="寒冬苦读",
                emotional_tone="艰辛坚持",
                key_points=["天不亮出门", "冻僵的手", "朗朗书声"]
            ),
            SectionTemplate(
                title="考试的日子",
                type="scene",
                time_hint="考试季",
                location="学校",
                characters=["老师", "同学"],
                core_event="考试经历",
                emotional_tone="紧张期待",
                key_points=["备考", "紧张", "成绩公布"]
            ),
            SectionTemplate(
                title="同学们",
                type="narrative",
                time_hint="求学期间",
                location="学校",
                characters=["铁蛋", "二狗", "小芳"],
                core_event="同窗情谊",
                emotional_tone="怀念",
                key_points=["同学情", "一起玩耍", "互帮互助"]
            ),
            SectionTemplate(
                title="毕业那天",
                type="scene",
                time_hint="初中毕业",
                location="学校",
                characters=["老师", "同学", "家人"],
                core_event="初中毕业",
                emotional_tone="感伤期待",
                key_points=["离别", "合影", "未来迷茫"]
            ),
            SectionTemplate(
                title="升学的希望",
                type="mixed",
                time_hint="毕业后",
                location="家中",
                characters=["父母"],
                core_event="关于未来的讨论",
                emotional_tone="迷茫希望",
                key_points=["升学还是工作", "家庭困难", "权衡取舍"]
            )
        ]
    ),
    
    # 第三章：青春抉择
    ChapterTemplate(
        chapter_num=3,
        title="青春的抉择",
        time_period="1981-1984年",
        age_range="15-18岁",
        theme="成长与选择",
        emotional_arc="迷茫→挣扎→坚定→出发",
        summary="初中毕业后面临人生第一个重大抉择：继续读书还是参加工作？在家庭与个人之间权衡，最终走向化肥厂。",
        sections=[
            SectionTemplate(title="初中岁月", type="narrative", time_hint="回顾", location="学校", 
                           characters=["同学"], core_event="初中生活回顾", emotional_tone="怀念",
                           key_points=["学业", "友情", "青涩"]),
            SectionTemplate(title="高中生活", type="scene", time_hint="1981-1982", location="县高中",
                           characters=["新同学", "老师"], core_event="短暂的高中", emotional_tone="向往",
                           key_points=["新环境", "住校", "学费压力"]),
            SectionTemplate(title="关于未来的迷茫", type="mixed", time_hint="夜晚", location="家中",
                           characters=["自己"], core_event="内心挣扎", emotional_tone="迷茫",
                           key_points=["想继续读书", "家庭困难", "前途未卜"]),
            SectionTemplate(title="工作还是继续读书", type="dialogue", time_hint="某天", location="家中",
                           characters=["父母"], core_event="家庭讨论", emotional_tone="沉重",
                           key_points=["父亲的沉默", "母亲的叹息", "现实压力"]),
            SectionTemplate(title="父亲的意见", type="scene", time_hint="田间", location="田头",
                           characters=["父亲"], core_event="父亲的话", emotional_tone="复杂",
                           key_points=["父亲的期望", "无奈的选择", "男子汉担当"]),
            SectionTemplate(title="母亲的期望", type="scene", time_hint="夜晚", location="炕头",
                           characters=["母亲"], core_event="母亲的心事", emotional_tone="心酸",
                           key_points=["母亲的眼泪", "暗中支持", "省下的钱"]),
            SectionTemplate(title="最终的决定", type="mixed", time_hint="某天清晨", location="家门口",
                           characters=["自己"], core_event="做出决定", emotional_tone="坚定",
                           key_points=["先工作", "不放弃学习", "承担责任"]),
            SectionTemplate(title="离开村庄", type="scene", time_hint="出发那天", location="村口",
                           characters=["家人", "邻居"], core_event="离家", emotional_tone="感伤",
                           key_points=["行李", "送别", "回望村庄"]),
            SectionTemplate(title="进入工厂", type="scene", time_hint="第一天", location="化肥厂",
                           characters=["工友"], core_event="初到工厂", emotional_tone="新奇紧张",
                           key_points=["厂区大门", "陌生环境", "分配宿舍"]),
            SectionTemplate(title="新的开始", type="mixed", time_hint="夜晚", location="宿舍",
                           characters=["室友"], core_event="新生活开始", emotional_tone="期待",
                           key_points=["新环境适应", "对未来的憧憬", "给家里写信"])
        ]
    ),
    
    # 第四章：工厂岁月
    ChapterTemplate(
        chapter_num=4,
        title="工厂岁月",
        time_period="1984-1988年",
        age_range="18-22岁",
        theme="奋斗",
        emotional_arc="适应→成长→收获→萌芽",
        summary="在化肥厂的四年，从学徒到技术骨干，在挥洒汗水中成长，也遇见了一生的另一半。",
        sections=[
            SectionTemplate(title="化肥厂的第一天", type="scene", time_hint="1984年", location="化肥厂",
                           characters=["厂长", "工友"], core_event="第一天上班", emotional_tone="紧张",
                           key_points=["报到", "领工装", "认识工友"]),
            SectionTemplate(title="师傅们", type="mixed", time_hint="学徒期", location="车间",
                           characters=["张师傅", "王师傅"], core_event="拜师学艺", emotional_tone="尊敬",
                           key_points=["师傅严厉", "技术传授", "师徒情谊"]),
            SectionTemplate(title="技术学习", type="scene", time_hint="学徒期", location="车间",
                           characters=["师傅"], core_event="学习技术", emotional_tone="专注",
                           key_points=["勤学苦练", "犯错挨批", "逐渐熟练"]),
            SectionTemplate(title="工友情谊", type="scene", time_hint="日常", location="宿舍、食堂",
                           characters=["工友们"], core_event="工友生活", emotional_tone="欢乐",
                           key_points=["下班后的时光", "打牌聊天", "互帮互助"]),
            SectionTemplate(title="第一份工资", type="scene", time_hint="发工资日", location="厂财务室",
                           characters=["财务"], core_event="领工资", emotional_tone="激动",
                           key_points=["拿到工资", "数了又数", "寄回家里"]),
            SectionTemplate(title="给家里寄钱", type="scene", time_hint="某天", location="邮局",
                           characters=["自己"], core_event="汇款", emotional_tone="自豪",
                           key_points=["去邮局", "填汇款单", "想象家人收到"]),
            SectionTemplate(title="工厂的生活", type="narrative", time_hint="日常", location="厂区",
                           characters=["工友"], core_event="工厂日常", emotional_tone="平实",
                           key_points=["三班倒", "食堂饭菜", "业余生活"]),
            SectionTemplate(title="业余时间", type="scene", time_hint="周末", location="厂区、县城",
                           characters=["工友"], core_event="业余活动", emotional_tone="轻松",
                           key_points=["看电影", "逛街", "写信回家"]),
            SectionTemplate(title="认识她", type="scene", time_hint="某次活动", location="厂礼堂",
                           characters=["未来妻子"], core_event="初次相识", emotional_tone="悸动",
                           key_points=["厂里联谊", "一见钟情", "心跳加速"]),
            SectionTemplate(title="爱情萌芽", type="mixed", time_hint="认识后", location="厂区",
                           characters=["未来妻子"], core_event="恋爱初期", emotional_tone="甜蜜",
                           key_points=["偷偷见面", "送礼物", "书信往来"])
        ]
    ),
    
    # 第五章：成家立业
    ChapterTemplate(
        chapter_num=5,
        title="成家立业",
        time_period="1988-1997年",
        age_range="22-31岁",
        theme="责任",
        emotional_arc="甜蜜→责任→艰辛→幸福",
        summary="从恋爱到结婚，从二人世界到三口之家，在平凡的日子里扛起家庭的重担。",
        sections=[
            SectionTemplate(title="相亲的日子", type="scene", time_hint="恋爱期", location="双方家",
                           characters=["双方父母"], core_event="见家长", emotional_tone="紧张",
                           key_points=["上门提亲", "过彩礼", "定下婚期"]),
            SectionTemplate(title="恋爱时光", type="scene", time_hint="订婚后", location="县城",
                           characters=["未婚妻"], core_event="恋爱日常", emotional_tone="甜蜜",
                           key_points=["约会", "看电影", "憧憬未来"]),
            SectionTemplate(title="双方父母", type="mixed", time_hint="婚前", location="两家",
                           characters=["双方父母"], core_event="介绍父母", emotional_tone="温馨",
                           key_points=["两家来往", "筹备婚礼", "传统习俗"]),
            SectionTemplate(title="婚礼准备", type="scene", time_hint="婚礼前", location="村里",
                           characters=["家人", "邻居"], core_event="筹备婚礼", emotional_tone="忙碌",
                           key_points=["置办家具", "准备酒席", "婚房布置"]),
            SectionTemplate(title="新婚生活", type="scene", time_hint="婚后", location="新房",
                           characters=["妻子"], core_event="婚后生活", emotional_tone="幸福",
                           key_points=["小两口", "锅碗瓢盆", "柴米油盐"]),
            SectionTemplate(title="怀孕的喜悦", type="scene", time_hint="婚后一年", location="家中",
                           characters=["妻子"], core_event="怀孕消息", emotional_tone="惊喜",
                           key_points=["测出怀孕", "告诉家人", "全家欢喜"]),
            SectionTemplate(title="孩子出生", type="scene", time_hint="分娩日", location="医院",
                           characters=["妻子", "孩子"], core_event="迎接新生命", emotional_tone="激动",
                           key_points=["产房外等待", "婴儿啼哭", "初为人父"]),
            SectionTemplate(title="三口之家", type="scene", time_hint="孩子出生后", location="家中",
                           characters=["妻子", "孩子"], core_event="养育孩子", emotional_tone="温馨",
                           key_points=["夜里喂奶", "换尿布", "第一声叫爸"]),
            SectionTemplate(title="育儿艰辛", type="mixed", time_hint="孩子幼年", location="家中",
                           characters=["妻子", "孩子"], core_event="养育的辛苦", emotional_tone="辛苦",
                           key_points=["孩子生病", "夜不能寐", "经济压力"]),
            SectionTemplate(title="幸福时刻", type="scene", time_hint="某个傍晚", location="家门口",
                           characters=["妻子", "孩子"], core_event="家庭温馨时刻", emotional_tone="幸福",
                           key_points=["一家三口", "夕阳西下", "满足感"])
        ]
    ),
    
    # 第六章：风雨飘摇
    ChapterTemplate(
        chapter_num=6,
        title="风雨飘摇",
        time_period="1997-2000年",
        age_range="31-34岁",
        theme="困境",
        emotional_arc="震惊→迷茫→挣扎→希望",
        summary="国企改革浪潮袭来，突如其来的下岗通知让生活陷入困境，但家人的支持让他没有放弃。",
        sections=[
            SectionTemplate(title="工厂效益下滑", type="narrative", time_hint="1997年", location="工厂",
                           characters=["工友"], core_event="工厂衰落", emotional_tone="担忧",
                           key_points=["效益不好", "工资拖欠", "人心惶惶"]),
            SectionTemplate(title="裁员风波", type="scene", time_hint="某天", location="工厂",
                           characters=["工友", "领导"], core_event="裁员消息", emotional_tone="恐慌",
                           key_points=["开会通知", "裁员名单", "人心惶惶"]),
            SectionTemplate(title="下岗通知", type="scene", time_hint="某天", location="办公室",
                           characters=["领导"], core_event="收到通知", emotional_tone="震惊",
                           key_points=["叫去谈话", "下岗通知", "如晴天霹雳"]),
            SectionTemplate(title="迷茫的日子", type="mixed", time_hint="下岗后", location="家中",
                           characters=["自己"], core_event="下岗后的迷茫", emotional_tone="沮丧",
                           key_points=["不敢告诉家人", "整日发呆", "失眠"]),
            SectionTemplate(title="妻子的支持", type="scene", time_hint="某天夜晚", location="家中",
                           characters=["妻子"], core_event="妻子得知", emotional_tone="感动",
                           key_points=["妻子发现", "没有责怪", "鼓励支持"]),
            SectionTemplate(title="四处找工作", type="scene", time_hint="下岗后", location="各处",
                           characters=["雇主"], core_event="求职经历", emotional_tone="辛酸",
                           key_points=["投简历", "面试碰壁", "年龄尴尬"]),
            SectionTemplate(title="碰壁的经历", type="mixed", time_hint="求职期", location="各处",
                           characters=["雇主"], core_event="屡屡受挫", emotional_tone="沮丧",
                           key_points=["被拒绝", "年龄大", "学历低"]),
            SectionTemplate(title="转机出现", type="scene", time_hint="某天", location="老友家",
                           characters=["老朋友"], core_event="朋友介绍机会", emotional_tone="希望",
                           key_points=["偶遇老友", "介绍机会", "跑运输"]),
            SectionTemplate(title="艰难抉择", type="mixed", time_hint="某天夜晚", location="家中",
                           characters=["妻子"], core_event="决定创业", emotional_tone="纠结",
                           key_points=["需要本钱", "风险大", "妻子支持"]),
            SectionTemplate(title="重新出发", type="scene", time_hint="决定后", location="家门口",
                           characters=["妻子", "孩子"], core_event="踏上新路", emotional_tone="坚定",
                           key_points=["借钱买车", "告别家人", "重新上路"])
        ]
    ),
    
    # 第七章：东山再起
    ChapterTemplate(
        chapter_num=7,
        title="东山再起",
        time_period="2000-2010年",
        age_range="34-44岁",
        theme="重生与奋斗",
        emotional_arc="艰难→坚持→收获→感恩",
        summary="从一辆二手货车开始，在公路上日夜奔波，凭着吃苦耐劳的精神，终于重新站了起来。",
        sections=[
            SectionTemplate(title="创业初期", type="scene", time_hint="2000年", location="路上",
                           characters=["自己"], core_event="开始跑运输", emotional_tone="艰辛",
                           key_points=["二手货车", "起早贪黑", "省吃俭用"]),
            SectionTemplate(title="第一辆货车", type="scene", time_hint="买车那天", location="二手车市场",
                           characters=["车主"], core_event="买车", emotional_tone="激动",
                           key_points=["借钱凑齐", "验车", "开回家"]),
            SectionTemplate(title="跑运输的日子", type="mixed", time_hint="日常", location="公路上",
                           characters=["货主"], core_event="运输生活", emotional_tone="辛苦",
                           key_points=["日夜奔波", "风餐露宿", "危险路段"]),
            SectionTemplate(title="生意渐起", type="narrative", time_hint="几年后", location="各地",
                           characters=["客户"], core_event="生意好转", emotional_tone="欣慰",
                           key_points=["口碑积累", "回头客增多", "收入稳定"]),
            SectionTemplate(title="扩大规模", type="scene", time_hint="2005年", location="家中",
                           characters=["妻子"], core_event="买第二辆车", emotional_tone="骄傲",
                           key_points=["全款买车", "雇司机", "规模扩大"]),
            SectionTemplate(title="雇佣员工", type="scene", time_hint="扩大后", location="公司",
                           characters=["员工"], core_event="当老板", emotional_tone="责任",
                           key_points=["招聘司机", "管理困难", "用人之道"]),
            SectionTemplate(title="行业变化", type="narrative", time_hint="2008年左右", location="行业",
                           characters=["同行"], core_event="行业发展", emotional_tone="感慨",
                           key_points=["竞争加剧", "适应变化", "转型升级"]),
            SectionTemplate(title="稳定发展", type="mixed", time_hint="2010年前后", location="公司",
                           characters=["员工", "客户"], core_event="事业稳定", emotional_tone="满足",
                           key_points=["收入稳定", "买房买车", "生活改善"]),
            SectionTemplate(title="子女教育", type="scene", time_hint="孩子上学", location="学校",
                           characters=["孩子"], core_event="重视教育", emotional_tone="期望",
                           key_points=["送孩子上学", "教育投资", "寄予厚望"]),
            SectionTemplate(title="事业有成", type="mixed", time_hint="2010年", location="家中",
                           characters=["家人"], core_event="事业回顾", emotional_tone="感恩",
                           key_points=["从无到有", "家人支持", "不忘初心"])
        ]
    ),
    
    # 第八章：回望人生
    ChapterTemplate(
        chapter_num=8,
        title="回望人生",
        time_period="2010-2024年",
        age_range="44-58岁",
        theme="感悟",
        emotional_arc="释然→感恩→传承→期望",
        summary="从事业巅峰到逐渐退居二线，含饴弄孙之余回望这一生的风雨历程，留下人生的感悟与期望。",
        sections=[
            SectionTemplate(title="退居二线", type="scene", time_hint="2015年左右", location="公司",
                           characters=["儿子"], core_event="交接班", emotional_tone="释然",
                           key_points=["让年轻人来", "当顾问", "不舍但释然"]),
            SectionTemplate(title="含饴弄孙", type="scene", time_hint="孙子出生后", location="家中",
                           characters=["孙子", "孙女"], core_event="天伦之乐", emotional_tone="幸福",
                           key_points=["抱孙子", "讲故事", "隔代亲"]),
            SectionTemplate(title="回顾往事", type="narrative", time_hint="闲暇时", location="老家",
                           characters=["老友"], core_event="忆往事", emotional_tone="感慨",
                           key_points=["回老家", "物是人非", "往事如烟"]),
            SectionTemplate(title="时代变迁", type="mixed", time_hint="近年", location="各处",
                           characters=["年轻人"], core_event="感受变化", emotional_tone="感慨",
                           key_points=["科技发展", "生活变化", "新旧对比"]),
            SectionTemplate(title="故人重逢", type="scene", time_hint="某次聚会", location="老同学家",
                           characters=["老同学"], core_event="同学聚会", emotional_tone="怀念",
                           key_points=["阔别重逢", "青春回忆", "各自人生"]),
            SectionTemplate(title="家族传承", type="mixed", time_hint="家族活动", location="老家",
                           characters=["家族成员"], core_event="家族聚会", emotional_tone="责任",
                           key_points=["族谱", "家风", "传承"]),
            SectionTemplate(title="人生感悟", type="narrative", time_hint="回顾一生", location="书房",
                           characters=["自己"], core_event="人生总结", emotional_tone="豁达",
                           key_points=["得与失", "对与错", "无怨无悔"]),
            SectionTemplate(title="给后辈的话", type="dialogue", time_hint="某天", location="家中",
                           characters=["儿子", "孙子"], core_event="家训", emotional_tone="期望",
                           key_points=["做人道理", "吃苦耐劳", "诚实守信"]),
            SectionTemplate(title="晚年生活", type="scene", time_hint="现在", location="家中",
                           characters=["妻子"], core_event="晚年日常", emotional_tone="平和",
                           key_points=["晨练", "下棋", "老两口"]),
            SectionTemplate(title="此生无憾", type="mixed", time_hint="撰写回忆录时", location="书房",
                           characters=["自己"], core_event="收尾", emotional_tone="满足",
                           key_points=["回望一生", "感恩所有", "此生无憾"])
        ]
    )
]


# ========================================
# 辅助函数
# ========================================

def get_chapter_template(chapter_num: int) -> ChapterTemplate:
    """获取章节模板"""
    for template in CHAPTER_TEMPLATES:
        if template.chapter_num == chapter_num:
            return template
    return CHAPTER_TEMPLATES[0]


def get_section_template(chapter_num: int, section_num: int) -> SectionTemplate:
    """获取子节模板"""
    chapter = get_chapter_template(chapter_num)
    if 0 < section_num <= len(chapter.sections):
        return chapter.sections[section_num - 1]
    return chapter.sections[0]


def get_all_templates() -> List[ChapterTemplate]:
    """获取所有章节模板"""
    return CHAPTER_TEMPLATES


def print_outline():
    """打印大纲"""
    print("=" * 60)
    print("人生传记大纲（8章80节）")
    print("=" * 60)
    
    for chapter in CHAPTER_TEMPLATES:
        print(f"\n第{chapter.chapter_num}章：{chapter.title}")
        print(f"  时间：{chapter.time_period} | 年龄：{chapter.age_range}")
        print(f"  主题：{chapter.theme} | 情感：{chapter.emotional_arc}")
        print(f"  简介：{chapter.summary}")
        print("  子节：")
        for i, section in enumerate(chapter.sections, 1):
            print(f"    {i}. {section.title} [{section.type}] - {section.emotional_tone}")


if __name__ == "__main__":
    print_outline()

