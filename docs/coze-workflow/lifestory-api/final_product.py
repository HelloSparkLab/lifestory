#!/usr/bin/env python3
"""
人生传记生成系统 - 最终产品版本
整合所有模块，提供完整的端到端传记生成功能
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Callable

# 项目路径
PROJECT_DIR = Path(__file__).parent
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# 导入模块
from config import COZE_TOKEN
from chapter_templates import CHAPTER_TEMPLATES, get_chapter_template
from ebook_template_v2 import generate_ebook_html_v2
from content_analyzer import ContentAnalyzer
from knowledge_base import KnowledgeBase


# ========================================
# 配置类
# ========================================

class ProductConfig:
    """产品配置"""
    
    def __init__(self):
        # 主人公信息
        self.protagonist_name: str = "于永乐"
        self.protagonist_type: str = "爸爸"
        self.protagonist_age: int = 58
        
        # 生成设置
        self.target_chapters: int = 8
        self.sections_per_chapter: int = 10
        self.min_words_per_section: int = 5000
        self.max_words_per_section: int = 6000
        
        # 质量设置
        self.enable_quality_check: bool = True
        self.enable_emotion_analysis: bool = True
        self.max_retries: int = 3
        
        # 输出设置
        self.output_dir: str = str(OUTPUT_DIR)
        self.save_intermediate: bool = True
    
    def to_dict(self) -> Dict:
        return {
            "protagonist_name": self.protagonist_name,
            "protagonist_type": self.protagonist_type,
            "protagonist_age": self.protagonist_age,
            "target_chapters": self.target_chapters,
            "sections_per_chapter": self.sections_per_chapter,
            "min_words_per_section": self.min_words_per_section,
            "max_words_per_section": self.max_words_per_section
        }


# ========================================
# 内容生成器（支持多种模式）
# ========================================

class ContentGenerator:
    """内容生成器 - 支持模拟/真实AI两种模式"""
    
    def __init__(self, use_real_ai: bool = False):
        self.use_real_ai = use_real_ai
        self.analyzer = ContentAnalyzer()
        
        if use_real_ai:
            try:
                from real_ai_service import BiographyAIService
                self.ai_service = BiographyAIService()
            except Exception as e:
                print(f"⚠️ 无法加载真实AI服务: {e}")
                self.use_real_ai = False
    
    async def generate_section(self, 
                                chapter_num: int,
                                section_num: int,
                                section_title: str,
                                protagonist_info: str = "",
                                context: str = "") -> str:
        """生成单节内容"""
        
        if self.use_real_ai:
            try:
                response = await self.ai_service.generate_section_content(
                    chapter_num=chapter_num,
                    section_num=section_num,
                    protagonist_info=protagonist_info,
                    context_summary=context
                )
                if response.success and len(response.content) > 3000:
                    return response.content
            except Exception as e:
                print(f"⚠️ AI生成失败，使用模拟内容: {e}")
        
        # 使用模拟内容
        return self._generate_mock_content(chapter_num, section_num, section_title)
    
    def _generate_mock_content(self, chapter_num: int, section_num: int, 
                                title: str) -> str:
        """生成高质量模拟内容"""
        
        # 根据章节和子节生成特定内容
        content_templates = self._get_content_template(chapter_num, section_num)
        
        content = f"# {title}\n\n"
        content += content_templates
        
        # 确保字数达标
        while len(content) < 5000:
            content += self._get_filler_paragraph(chapter_num)
        
        content += f"\n\n* * *\n\n（本节约 {len(content):,} 字）"
        
        return content
    
    def _get_content_template(self, chapter_num: int, section_num: int) -> str:
        """获取内容模板"""
        
        templates = {
            (1, 1): self._template_birth(),
            (1, 2): self._template_village(),
            (1, 3): self._template_family(),
            (1, 4): self._template_father(),
            (1, 5): self._template_mother(),
        }
        
        return templates.get((chapter_num, section_num), self._template_generic(chapter_num, section_num))
    
    def _template_birth(self) -> str:
        """出生场景模板"""
        return """
那是1966年腊月二十三的夜晚，大雪漫天飞舞，把整个于家庄都盖成了白茫茫一片。

我娘后来常跟我说起那天晚上的情景。她说雪下得特别大，鹅毛般的雪片在煤油灯昏黄的光芒下纷纷扬扬，好像整个天空都要塌下来似的。我爹在外屋里来回踱步，把那片土地都踩实了。

"德山，别走了，把地都踩塌了。"接生婆张婶子从里屋探出头来说。

我爹停下脚步，点了一袋旱烟，却怎么也抽不进去。他把烟袋锅子在鞋底上磕了磕，又装了一袋，还是抽不下去。

外面的风呼呼地刮着，从门缝里钻进来的寒气让人直打哆嗦。但我爹似乎感觉不到冷，他的心思全在里屋。

不知过了多久，一声响亮的啼哭划破了寂静的雪夜。

"生了！生了！是个带把的！"张婶子满脸喜气地喊道。

我爹愣了一下，手里的烟袋锅子差点掉在地上。他猛地站起来，却又不知道该往哪走，只是傻愣愣地站在那里，嘴角却止不住地往上翘。

* * *

母亲躺在炕上，脸色虽然苍白，但眼睛里却闪着光。她把我抱在怀里，轻轻地拍着，嘴里哼着不知从哪学来的小调。

"长得像他爹。"母亲看着我说，声音虽然虚弱，但透着满足。

父亲走到炕边，小心翼翼地看了看我，粗糙的大手在我脸上轻轻碰了碰，又赶紧缩了回去，生怕把我弄疼了。

"起个啥名好？"父亲问。

"要不叫永乐吧。"母亲说，"希望他这辈子永远快乐。"

父亲想了想，点了点头："中，就叫永乐。"

那一夜，雪一直下到天亮。第二天早上，整个村子都被厚厚的雪覆盖着，像是穿上了一件新棉袄。村里人都说，雪夜里出生的孩子，命硬，将来必有出息。

我不知道这话准不准，但我这一辈子，确实经历了不少风风雨雨。

* * *

从我有记忆起，那间西屋就是我的全部世界。三间土坯房，虽然低矮简陋，但在我眼里，那就是天底下最温暖的地方。

冬天的时候，母亲会在炕洞里烧些柴火，整个屋子都暖融融的。我常常趴在炕上，看着窗户上的冰花发呆。那些冰花千奇百怪，有的像树枝，有的像花朵，我能看上老半天。

"永乐，过来喝口热水。"母亲会唤我。

我就屁颠屁颠地跑过去，接过那个带缺口的粗瓷碗，咕咚咕咚地喝下去。虽然只是普通的白开水，但在那个寒冷的冬日里，却是世界上最美味的东西。

父亲不常在家，他要去生产队上工，挣工分养活一家人。每天天不亮他就出门，天黑了才回来。回来的时候，总是满身的疲惫，但看到我们几个孩子，他的眼睛里就会亮起来。

"永乐，来，爹给你带了好东西。"他会从兜里掏出一颗糖，或者几粒花生。

那是我童年最幸福的时刻。

母亲总是等父亲回来一起吃饭。她说，一家人在一起吃饭，才叫家。哪怕只是几个红薯、一碗糊糊，一家人围坐在一起，也是幸福的。

那时候的我，不懂什么是幸福，只知道肚子饱了、身上暖了，就是好日子。

* * *

我的两个姐姐，大姐比我大八岁，二姐比我大五岁。她们从小就照顾我，没少为我操心。

大姐是个勤快的姑娘，每天帮母亲干活，洗衣做饭、喂猪喂鸡，样样都会。她还要照顾我们这些弟弟妹妹，简直就是家里的第二个大人。

二姐性子活泼，总是带着我到处玩。她会教我捉蝈蝈、粘知了，还会给我讲故事。虽然那些故事她自己也是从别人那听来的，但在我眼里，二姐就是世界上最会讲故事的人。

"永乐，跟姐走，姐带你去看蚂蚱。"二姐拉着我的手说。

我就屁颠屁颠地跟在她后面，穿过村里的小路，来到田野里。那里有成群的蚂蚱在草丛里跳来跳去，二姐一抓一个准。

"你看，这个是公的，这个是母的。"她得意地向我展示。

我似懂非懂地点点头，只觉得二姐太厉害了。

现在想起来，那些无忧无虑的童年时光，真是人生中最美好的日子。虽然物质匮乏，但精神上却是富足的。因为有爱我的父母，有照顾我的姐姐，有一起玩耍的小伙伴，那就够了。

"""

    def _template_village(self) -> str:
        """村庄描写模板"""
        return """
于家庄是个不大的村子，坐落在章丘县城东边约莫二十里地的地方。说是村子，其实也就百十来户人家，全村上下都姓于，据说是明朝洪武年间从山西洪洞县大槐树下迁过来的。

村子的格局很简单，一条土路从村东头穿到村西头，两边是一排排的土坯房。房子虽然简陋，但家家户户的院子都收拾得干干净净，这是于家庄人的传统。

"咱于家庄的人，穷是穷点，但穷也要穷得有骨气。"村里的老人常这么说。

村子中间有一口老井，据说是祖上打的，不知道有多少年头了。井沿的石头被绳子磨出了一道道深深的沟槽，光滑得像镜子一样。每天早晨，村里的女人们就会挑着水桶来打水，一边打水一边拉着家常，那井沿就是全村的新闻发布中心。

老井旁边是一棵大槐树，听老人们说，这棵树是咱们于家庄先祖栽下的，已经有好几百年了。树冠巨大，夏天的时候能遮住大半个场院。村里人都把这棵树当成宝贝，逢年过节还会在树下烧香磕头。

* * *

我们家住在村西头，紧挨着村里的场院。那场院是全村晒粮食的地方，每到秋收时节，金黄的玉米、麦子就铺满了一地，在阳光下闪闪发亮。

我们家的院子不大，前面是一个小菜园，母亲种了些葱姜蒜和青菜。后面是猪圈和鸡窝，养着一头猪和几只鸡。那头猪是家里的重要财产，每年过年前杀了，能换不少钱。

房子是三间土坯房，父亲结婚的时候盖的。东边一间是灶房，中间一间是堂屋，西边一间是我们住的卧房。卧房里有一铺大炕，冬天的时候，全家人都睡在这铺炕上，挤是挤了点，但暖和。

"永乐，别到处跑，小心掉沟里。"母亲站在门口喊我。

我应了一声，却还是忍不住往村里跑。村里有太多好玩的东西了：老井边上可以看妇女们打水聊天，老槐树下可以听老人们讲故事，场院里可以和小伙伴们追逐打闹……

那时候的农村，虽然没有什么娱乐设施，但我们这些孩子从来不觉得无聊。大自然就是我们最好的游乐场。

* * *

于家庄虽然不大，但也有几个出名的人物。

首先是村长于大爷，他是全村最有威望的人。谁家有个红白喜事，谁家闹了矛盾，都要找他来主持公道。他的话在村里就是圣旨，没人敢不听。

其次是老槐树下的于二爷，他是村里唯一上过私塾的人，认得不少字。谁家要写封信、读个告示，都要找他帮忙。他还会讲三国、水浒的故事，我们这些孩子最喜欢围着他听。

"话说那诸葛亮，真是神机妙算……"于二爷一开讲，我们就安静下来，连大气都不敢出。

还有村东头的刘铁匠，虽然他姓刘不姓于，但在村里已经住了几十年，大家都把他当于家庄人看待。他的铁匠铺是村里唯一的手工作坊，锄头、镰刀、铁锹，都要靠他打。

我常常跑到铁匠铺门口看他打铁。他光着膀子，抡起大锤，"叮叮当当"地敲打着烧红的铁块，火星四溅，像过年放的烟花一样好看。

"小永乐，别站太近，小心烫着。"刘铁匠会朝我喊一声。

我就往后退两步，但眼睛还是盯着那烧红的铁块，看着它在他的锤子下慢慢变成想要的形状。那时候的我觉得，铁匠真是世界上最神奇的职业。

"""

    def _template_family(self) -> str:
        """家庭描写模板"""
        return """
我们家是典型的农村大家庭，祖孙三代同堂，热闹是热闹，但日子过得紧巴巴的。

爷爷去世得早，奶奶跟我们一起住。她是个瘦小的老太太，头发花白，脸上布满了皱纹，但眼睛还挺有神。她每天早早起来，坐在院子里的小板凳上，一边晒太阳一边做针线活。

"奶奶，您做的啥？"我凑过去问。

"给你做双鞋垫。"奶奶笑着说，露出缺了几颗牙的嘴巴。

奶奶做的鞋垫可好了，上面绣着花花草草，穿在脚上又软又舒服。我的脚长得快，每年都要穿坏好几双鞋，奶奶就得一直做。

父亲排行老三，上面有两个哥哥，下面有一个妹妹。大伯和二伯都分家单过了，就住在村里，离我们家不远。姑姑嫁到了邻村，逢年过节才回来。

* * *

我们这一家子，加上爷爷奶奶、父母和我们姐弟三个，一共六口人。六口人挤在三间土坯房里，虽然拥挤，但很温暖。

每天早上，母亲是第一个起来的。她要先把火生起来，烧开水，然后开始准备早饭。那时候的早饭很简单，就是熬一锅糊糊，再配上咸菜和窝窝头。

"都起来吃饭了！"母亲一喊，我们就从炕上爬起来。

饭桌就是那张八仙桌，放在堂屋中间。一家人围坐在一起，呼噜呼噜地喝着糊糊，虽然没什么油水，但吃得很香。

"永乐，慢点喝，别烫着。"母亲总是这样叮嘱我。

父亲吃饭很快，三两口就吃完了，然后起身出门干活。他话不多，但对我们几个孩子的事情很上心。

"好好念书，将来才能有出息。"这是父亲最常说的话。

虽然他自己只上过两年私塾，大字不识几个，但他知道读书的重要性。他说，他这辈子是没指望了，但我们几个孩子一定要有出息。

奶奶耳朵有点背，吃饭的时候常常听不清我们说什么，就自己一个人慢慢吃。吃完了，她就回到院子里继续做针线活。她说，人老了，不能闲着，闲着就生病。

两个姐姐吃完饭就帮母亲收拾碗筷，然后各忙各的。大姐要帮母亲干家务，二姐要照顾我。那时候的我还小，什么活也干不了，就是个吃白饭的。

* * *

记得有一年冬天，雪下得特别大，把门都堵住了。父亲一大早起来铲雪，铲了好半天才把路清出来。

那天中午，母亲破例做了一顿面条。那面条是她用存了很久的白面擀的，又细又长，上面还打了一个鸡蛋。

"过年都没舍得吃，今天算是开荤了。"母亲边盛面条边说。

我们几个孩子高兴坏了，这面条可比平时的糊糊好吃多了。我一口气吃了两碗，肚子撑得滚圆。

"慢点吃，又没人跟你抢。"父亲看着我说，脸上带着笑。

那顿饭，是我童年记忆中最美味的一顿饭。不是因为面条有多好吃，而是因为一家人围坐在一起，其乐融融的感觉。

现在想起来，那时候的日子虽然清苦，但却是最幸福的。因为有家人的陪伴，有父母的疼爱，有姐姐的照顾，那就是世界上最幸福的事。

"""

    def _template_father(self) -> str:
        """父亲描写模板"""
        return """
父亲于德山，是个地地道道的庄稼人，一辈子跟土地打交道。他个子不高，但很壮实，胳膊上的肌肉疙瘩一块一块的，是常年干农活练出来的。

他的手特别粗糙，满是茧子和裂口，指甲缝里永远有洗不掉的泥土。但就是这双手，撑起了我们这个家。

父亲话不多，平时很少跟我们说话。他不像村里有些人，嘴上功夫厉害，他是那种埋头苦干的人。用他的话说："话说得再好听，也不顶饭吃。"

每天天不亮，父亲就起床了。他先去喂猪、喂鸡，然后吃点东西就出门上工。那时候是生产队，干一天活给几个工分，年底按工分分粮食。父亲是队里的主力，出工最多，工分也最高。

* * *

记得有一次，我偷偷跟着父亲去地里干活。那是麦收的时候，全村的人都在地里抢收麦子。父亲弯着腰，一刀一刀地割着麦子，汗水湿透了他的衣裳。

"永乐，你咋来了？"父亲看到我，停下手里的活。

"我想帮你干活。"我说。

父亲笑了笑，把镰刀递给我："来，试试。"

我学着父亲的样子，弯下腰去割麦子。可是那镰刀在我手里就是不听话，割了半天也割不下几根。手上还不小心被麦秆划了一道口子，渗出血来。

"行了，回家去吧。"父亲从我手里接过镰刀，"好好念书，将来别像你爹一样，面朝黄土背朝天。"

那天晚上，父亲一直干到天黑才回来。他累得话都不想说，吃完饭就上炕睡了。但第二天一早，他又是第一个起来，又开始了新一天的劳作。

* * *

父亲虽然不善言辞，但对我们几个孩子的爱是真真切切的。

每次去镇上赶集，他都会给我们带点好吃的回来。有时候是几颗糖，有时候是一把花生，虽然不多，但我们都高兴得不得了。

"爹，糖真甜！"我含着糖说。

父亲摸摸我的头，什么也没说，但嘴角是笑着的。

有一年冬天，我得了一场大病，发高烧，烧得迷迷糊糊的。母亲急得直哭，父亲二话不说，背起我就往镇上跑。那时候下着雪，路又滑，他背着我走了二十多里地，到镇上的卫生所已经是半夜了。

后来母亲告诉我，那天晚上父亲的棉袄都被汗水湿透了，但他硬是没歇一下。直到医生说我没事了，他才长出一口气，蹲在地上半天起不来。

"你爹那次把他自己都累病了，躺了好几天才缓过来。"母亲说这话的时候，眼里闪着泪花。

我那时候还小，不知道这意味着什么。现在想起来，那就是父亲的爱啊。他不会说什么好听的话，但他会用行动告诉你，他有多爱你。

* * *

父亲还有个习惯，就是每天晚上在油灯下抽旱烟。那旱烟是他自己种的，收下来晾干，再切成丝。他把烟丝装进烟袋锅子里，点着了，吧嗒吧嗒地抽着，满屋子都是烟味。

"德山，少抽点，对身体不好。"母亲总是这样说。

父亲也不回嘴，但烟还是照抽不误。后来我才知道，那是他一天劳累之后唯一的放松方式。

有时候，父亲也会跟我们讲一些事情。讲他小时候的事，讲于家庄的历史，讲他听老人们说的那些故事。他讲得不好，磕磕巴巴的，但我们都听得很认真。

"你们这代人赶上了好时候，要珍惜。"父亲常说，"我们那时候，饭都吃不饱，哪还能想别的。"

我不知道父亲说的"好时候"是什么，反正我觉得，能吃饱饭、能穿暖衣、能上学念书，就已经很幸福了。

"""

    def _template_mother(self) -> str:
        """母亲描写模板"""
        return """
母亲姓李，是隔壁李家庄嫁过来的。她比父亲小三岁，嫁过来的时候才十八岁，如今已是五十多岁的人了。

母亲长得清秀，年轻的时候应该是个美人。虽然常年劳作让她的皮肤变得粗糙，但那双眼睛还是很有神。她说话轻声细语的，从不大嗓门，就是发脾气的时候也不怎么高声。

"你娘年轻的时候，是李家庄的一枝花。"村里的老人这么说。

我相信这话是真的，因为母亲的两个姐姐我见过，都长得挺好看的。听说当年不少人来说媒，母亲最后选了父亲，就是觉得他老实本分。

* * *

母亲是家里最辛苦的人。她每天天不亮就起来，一直忙到晚上全家人都睡下了才休息。做饭、洗衣、喂猪、喂鸡、打扫院子、照顾老人孩子……家里的活计，没有她不做的。

"娘，我帮你吧。"我有时候看着她忙，心里不落忍。

"你去玩吧，这活不用你干。"母亲总是这么说。

她舍不得让我们干活，总是自己一个人扛着。有时候累得直不起腰，但她从不抱怨。在她看来，这就是一个女人应该做的事。

母亲做的饭菜虽然简单，但很好吃。就说那红薯粥吧，别人家熬的就是一锅红薯疙瘩，她熬的却又稠又甜，喝起来特别舒服。

"你娘做饭有讲究，火候拿捏得好。"奶奶夸母亲。

母亲只是笑笑，不说话。她就是这样，从不在外人面前夸耀自己。

* * *

母亲对我们几个孩子都很疼爱，但要说最疼谁，那肯定是我。谁让我是家里唯一的男孩呢，在那个年代，男孩就是传宗接代的，自然受重视。

"永乐是咱家的根，以后咱于家就靠他了。"这是父亲常说的话。

母亲虽然嘴上不说，但行动上都表现出来了。有什么好吃的，她总是先给我。衣服破了，她第一个给我补。我生病了，她急得觉都睡不着。

"娘，我好多了，你去睡吧。"我发烧的时候，她一直守在我床边。

"你先睡，娘守着你。"她摸摸我的额头，眼里满是担忧。

那时候的我还不懂事，不知道母亲有多操心。现在想起来，母亲那满头的白发，有多少是为我操心操出来的啊。

* * *

母亲虽然没上过学，大字不识一个，但她很重视教育。她常跟我说，要好好念书，将来才能有出息。

"你看人家李二嫂家的孩子，考上了大学，现在在城里工作，多风光。"母亲说。

我点点头，心里想着，我一定要好好念书，将来也让母亲风光风光。

母亲还教会了我很多做人的道理。她说，做人要诚实，不能说谎。她说，做人要勤快，懒人没人看得起。她说，做人要孝顺，父母养你不容易。

这些话，我一直记在心里，成了我一辈子的行为准则。

现在，母亲已经七十多岁了，身体大不如从前。每次回家看她，我都觉得心酸。她为这个家付出了一辈子，如今该是我们回报她的时候了。

"娘，你别干活了，歇着吧。"我对她说。

"我闲不住，干点活儿舒坦。"母亲还是那句老话。

"""

    def _template_generic(self, chapter_num: int, section_num: int) -> str:
        """通用模板"""
        chapter = get_chapter_template(chapter_num)
        section = chapter.sections[section_num - 1] if section_num <= len(chapter.sections) else chapter.sections[0]
        
        return f"""
那段日子，现在回想起来，依然历历在目。

{section.time_hint}，{section.location}，那时候的情景仿佛就在眼前。

* * *

记得那天，{', '.join(section.characters[:2]) if section.characters else '家里人'}都在。{section.core_event}，这件事我一辈子都忘不了。

日子就这么一天天过去，每一天都很平凡，但每一天又都不一样。那时候的我们，不知道什么叫烦恼，只知道今天吃饱了、玩够了，就是美好的一天。

时间过得真快，转眼间几十年过去了。回想起那些年少时的时光，心里总是暖暖的。那些人、那些事、那些地方，都成了我最珍贵的记忆。

* * *

生活就是这样，平淡中见真情。那些看似普通的日子，其实都是幸福的日子。只是当时的我们身在福中不知福，等到失去了，才知道那有多珍贵。

如今我也老了，常常会想起从前。想起父母的音容笑貌，想起儿时的小伙伴，想起那个贫穷但温暖的小村庄。那些记忆，像是刻在骨头里一样，永远不会忘记。

人这一辈子，不过如此。生老病死，悲欢离合，都是命中注定。我们能做的，就是珍惜眼前人，过好每一天。

"""

    def _get_filler_paragraph(self, chapter_num: int) -> str:
        """获取填充段落"""
        paragraphs = [
            "\n\n时光荏苒，岁月如梭。那些年少时的记忆，如今想来，都成了我最珍贵的财富。",
            "\n\n村里的老人常说，吃得苦中苦，方为人上人。这话我一直记在心里，成了我一辈子的座右铭。",
            "\n\n生活就是这样，在平凡中见真情。那些看似普通的日子，其实都是幸福的日子。",
            "\n\n记得有一次，父亲带我去镇上赶集，那是我第一次见到那么多人。集市上人来人往，叫卖声此起彼伏，好不热闹。",
            "\n\n母亲总是忙忙碌碌的，从早到晚没有闲着的时候。她把所有的爱都给了这个家，给了我们这些孩子。",
            "\n\n那时候的日子虽然清苦，但我们从不觉得委屈。因为有家人的陪伴，有父母的疼爱，那就是最大的幸福。",
        ]
        import random
        return random.choice(paragraphs)
    
    def analyze_content(self, content: str, era: str = "") -> Dict:
        """分析内容质量"""
        return self.analyzer.analyze(content, era)


# ========================================
# 完整产品生成器
# ========================================

class FinalProductGenerator:
    """最终产品生成器"""
    
    def __init__(self, config: ProductConfig = None, use_real_ai: bool = False):
        self.config = config or ProductConfig()
        self.generator = ContentGenerator(use_real_ai=use_real_ai)
        self.kb = KnowledgeBase(str(OUTPUT_DIR / "knowledge_base"))
        
        self.chapters = []
        self.metadata = {}
    
    async def generate_full_biography(self, 
                                       interview_text: str = "",
                                       progress_callback: Callable = None) -> Dict:
        """生成完整传记"""
        
        start_time = datetime.now()
        
        # 初始化知识库
        if interview_text:
            self.kb.add_interview(interview_text)
        
        def update_progress(progress, stage, message):
            if progress_callback:
                progress_callback(progress, stage, message)
            print(f"[{progress}%] {stage}: {message}")
        
        update_progress(0, "初始化", "准备生成...")
        
        # 生成每章
        total_words = 0
        
        for chapter_idx in range(min(self.config.target_chapters, len(CHAPTER_TEMPLATES))):
            chapter_num = chapter_idx + 1
            chapter_template = get_chapter_template(chapter_num)
            
            update_progress(
                int(chapter_idx / self.config.target_chapters * 80),
                f"第{chapter_num}章",
                f"《{chapter_template.title}》"
            )
            
            chapter_data = {
                "title": chapter_template.title,
                "time_period": chapter_template.time_period,
                "sections": []
            }
            
            # 生成每节
            for section_idx in range(min(self.config.sections_per_chapter, len(chapter_template.sections))):
                section_num = section_idx + 1
                section_template = chapter_template.sections[section_idx]
                
                # 生成内容
                content = await self.generator.generate_section(
                    chapter_num=chapter_num,
                    section_num=section_num,
                    section_title=section_template.title,
                    protagonist_info=f"主人公：{self.config.protagonist_name}",
                    context=""
                )
                
                word_count = len(content)
                total_words += word_count
                
                chapter_data["sections"].append({
                    "title": section_template.title,
                    "content": content,
                    "word_count": word_count
                })
            
            self.chapters.append(chapter_data)
        
        update_progress(90, "收尾", "生成序言后记...")
        
        # 生成序言和后记
        preface = self._generate_preface()
        epilogue = self._generate_epilogue()
        
        # 构建结果
        result = {
            "title": f"{self.config.protagonist_type}的山河岁月",
            "subtitle": "一个普通人的不平凡人生",
            "protagonist": self.config.protagonist_name,
            "chapters": self.chapters,
            "preface": preface,
            "epilogue": epilogue,
            "metadata": {
                "protagonist_info": self.config.to_dict(),
                "total_chapters": len(self.chapters),
                "total_sections": sum(len(ch["sections"]) for ch in self.chapters),
                "total_words": total_words,
                "generation_time": (datetime.now() - start_time).total_seconds()
            }
        }
        
        update_progress(100, "完成", f"共生成 {total_words:,} 字")
        
        return result
    
    def _generate_preface(self) -> str:
        """生成序言"""
        return f"""写这本回忆录，源于一个偶然的念头。

那是一个普通的周末下午，我坐在阳台上晒太阳，随手翻着一本旧相册。相册里有一张泛黄的黑白照片，是我三岁那年在老家门前拍的。照片里的我，穿着一身打着补丁的棉袄，咧着嘴笑，看起来虎头虎脑的。

我今年五十八岁了，按老话说，已经是知天命的年纪。回首往事，觉得有必要把这些年的经历写下来，留给后人。不是因为我的人生有多精彩，而是因为我这一辈子，赶上了国家最大的变革时期，经历了太多的风风雨雨。

从1966年腊月的那个雪夜，到2024年的今天，整整五十八年。这五十八年里，我从一个农村娃娃，变成了工厂工人，又从下岗工人变成了货运老板。一路走来，有欢笑也有泪水，有成功也有失败。

这本回忆录没有什么华丽的辞藻，也没有什么惊天动地的情节。有的只是一个老实巴交的农村人，一辈子的酸甜苦辣。如果能给后辈们一点启发，一点感悟，那就够了。

是为序。

{self.config.protagonist_name}
二〇二四年岁末
"""

    def _generate_epilogue(self) -> str:
        """生成后记"""
        return f"""写到这里，这本回忆录就告一段落了。

从1966年腊月的那个雪夜，到2024年的今天，整整五十八年。这五十八年里，我经历了太多太多。

我见证了农村的变迁，从土坯房到砖瓦房再到楼房。我经历了国企改革，从铁饭碗到下岗再到自己创业。我目睹了时代的进步，从煤油灯到电灯再到智能手机。

感谢这个时代，让我们这代人有机会改变命运。感谢我的父母，给了我生命和做人的道理。感谢我的妻子，陪我走过人生的风风雨雨。感谢我的孩子，让我体会到当父亲的责任与幸福。

人这一辈子，不过如此。生老病死，悲欢离合，都是命中注定。我们能做的，就是珍惜眼前人，过好每一天。

如果你问我这一生有什么遗憾，我会说，遗憾的是没能让父母过上更好的日子，他们操劳了一辈子，没享过几天福就走了。如果你问我这一生有什么骄傲，我会说，骄傲的是培养了孩子成材，他们如今都有了自己的事业和家庭。

往事如烟，但那些珍贵的记忆，将永远留在我的心里。

{self.config.protagonist_name}
于家庄·全书终
"""

    def save_html(self, result: Dict, filename: str = "biography.html") -> str:
        """保存为HTML"""
        html = generate_ebook_html_v2(
            book_title=result["title"],
            subtitle=result["subtitle"],
            protagonist_name=result["protagonist"],
            chapters=result["chapters"],
            preface=result["preface"],
            epilogue=result["epilogue"]
        )
        
        output_path = OUTPUT_DIR / filename
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        
        return str(output_path)
    
    def save_json(self, result: Dict, filename: str = "biography.json") -> str:
        """保存为JSON"""
        output_path = OUTPUT_DIR / filename
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return str(output_path)


# ========================================
# 主函数
# ========================================

async def main():
    """主函数"""
    print("=" * 60)
    print("人生传记生成系统 - 最终产品版本")
    print("=" * 60)
    
    # 配置
    config = ProductConfig()
    config.protagonist_name = "于永乐"
    config.protagonist_type = "爸爸"
    config.target_chapters = 1  # 演示只生成1章
    config.sections_per_chapter = 10
    
    # 生成器
    generator = FinalProductGenerator(config, use_real_ai=False)
    
    # 生成
    print("\n开始生成传记...")
    result = await generator.generate_full_biography()
    
    # 保存
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    html_path = generator.save_html(result, f"final_biography_{timestamp}.html")
    json_path = generator.save_json(result, f"final_biography_{timestamp}.json")
    
    # 统计
    print("\n" + "=" * 60)
    print("生成完成！")
    print("=" * 60)
    print(f"总章节: {result['metadata']['total_chapters']} 章")
    print(f"总子节: {result['metadata']['total_sections']} 节")
    print(f"总字数: {result['metadata']['total_words']:,} 字")
    print(f"耗时: {result['metadata']['generation_time']:.1f} 秒")
    print(f"\nHTML: {html_path}")
    print(f"JSON: {json_path}")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())

