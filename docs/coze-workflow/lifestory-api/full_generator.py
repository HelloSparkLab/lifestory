#!/usr/bin/env python3
"""
完整的传记生成器
连接所有 Coze Bot，生成完整的人生传记
"""

import json
import time
import requests
from typing import Dict, List, Optional
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass

from config import COZE_TOKEN
from ebook_template import generate_ebook_html


# Bot ID 配置（从 bots_created.json 加载）
BOT_IDS = {
    "info_extract": "7588148844845400107",
    "global_settings": "7588148664242520083",
    "chapter_outline": "7588148783465316379",
    "section_outline": "7588148687755837483",
    "content_generate": "7588147802375979042",
    "summary_update": "7588148687755886635",
    "preface_epilogue": "7588148333752582178"
}

BASE_URL = "https://api.coze.cn"


@dataclass
class GenerationConfig:
    """生成配置"""
    protagonist_type: str = "爸爸"
    protagonist_name: str = "于永乐"
    protagonist_age: int = 58
    target_chapters: int = 8
    sections_per_chapter: int = 10
    words_per_section: int = 5500
    use_mock: bool = True  # 是否使用模拟数据


class CozeAPIClient:
    """Coze API 客户端"""
    
    def __init__(self, token: str):
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    
    def check_bot_available(self, bot_id: str) -> bool:
        """检查 Bot 是否可用"""
        try:
            resp = requests.get(
                f"{BASE_URL}/v1/bot/get_online_info",
                headers=self.headers,
                params={"bot_id": bot_id},
                timeout=30
            )
            return resp.json().get("code") == 0
        except:
            return False
    
    def chat(self, bot_id: str, message: str, timeout: int = 120) -> str:
        """
        与 Bot 对话
        
        Args:
            bot_id: Bot ID
            message: 用户消息
            timeout: 超时时间
        
        Returns:
            Bot 回复内容
        """
        # 创建会话
        conv_resp = requests.post(
            f"{BASE_URL}/v1/conversation/create",
            headers=self.headers,
            json={},
            timeout=30
        )
        conv_id = conv_resp.json().get("data", {}).get("id")
        
        # 发送消息
        chat_resp = requests.post(
            f"{BASE_URL}/v1/chat",
            headers=self.headers,
            json={
                "bot_id": bot_id,
                "user_id": "lifestory_generator",
                "conversation_id": conv_id,
                "additional_messages": [
                    {
                        "role": "user",
                        "content": message,
                        "content_type": "text"
                    }
                ],
                "stream": False,
                "auto_save_history": True
            },
            timeout=timeout
        )
        
        chat_data = chat_resp.json()
        if chat_data.get("code") != 0:
            raise Exception(f"Chat error: {chat_data.get('msg')}")
        
        chat_id = chat_data.get("data", {}).get("id")
        
        # 轮询等待结果
        for _ in range(60):
            status_resp = requests.get(
                f"{BASE_URL}/v1/chat/retrieve",
                headers=self.headers,
                params={"conversation_id": conv_id, "chat_id": chat_id},
                timeout=30
            )
            status = status_resp.json().get("data", {}).get("status")
            
            if status == "completed":
                # 获取消息
                msg_resp = requests.get(
                    f"{BASE_URL}/v1/chat/message/list",
                    headers=self.headers,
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


class LifeStoryGenerator:
    """人生传记生成器"""
    
    def __init__(self, config: GenerationConfig):
        self.config = config
        self.client = CozeAPIClient(COZE_TOKEN)
        self.interview_text = ""
        self.protagonist_info = ""
        self.global_settings = ""
        self.chapter_outline = ""
        self.chapters = []
        self.preface = ""
        self.epilogue = ""
        
        # 检查 Bot 可用性
        self._check_bots()
    
    def _check_bots(self):
        """检查所有 Bot 是否可用"""
        print("检查 Bot 可用性...")
        
        all_available = True
        for name, bot_id in BOT_IDS.items():
            available = self.client.check_bot_available(bot_id)
            status = "✅" if available else "❌"
            print(f"  {status} {name}: {bot_id}")
            if not available:
                all_available = False
        
        if not all_available:
            print("\n⚠️ 部分 Bot 不可用，将使用模拟数据")
            self.config.use_mock = True
        else:
            print("\n✅ 所有 Bot 可用")
            self.config.use_mock = False
    
    def load_interview(self, file_path: str):
        """加载访谈文本"""
        with open(file_path, "r", encoding="utf-8") as f:
            self.interview_text = f.read()
        print(f"✅ 已加载访谈文本: {len(self.interview_text)} 字")
    
    def generate_full_biography(self) -> Dict:
        """生成完整传记"""
        print("\n" + "=" * 60)
        print("开始生成人生传记")
        print("=" * 60)
        
        # 阶段1: 信息提取
        print("\n[1/7] 提取主人公信息...")
        self.protagonist_info = self._extract_info()
        
        # 阶段2: 全局设定
        print("[2/7] 生成全局写作设定...")
        self.global_settings = self._generate_global_settings()
        
        # 阶段3: 章节大纲
        print("[3/7] 规划章节大纲...")
        self.chapter_outline = self._generate_chapter_outline()
        
        # 阶段4-5: 生成各章节内容
        print("[4/7] 生成章节内容...")
        self._generate_all_chapters()
        
        # 阶段6: 序言后记
        print("[6/7] 生成序言和后记...")
        self._generate_preface_epilogue()
        
        # 阶段7: 整合输出
        print("[7/7] 整合输出...")
        result = self._compile_book()
        
        print("\n" + "=" * 60)
        print("✅ 传记生成完成！")
        print("=" * 60)
        
        return result
    
    def _extract_info(self) -> str:
        """提取主人公信息"""
        if self.config.use_mock:
            return self._mock_extract_info()
        
        prompt = f"""请根据以下访谈文本，提取主人公的完整信息：

类型: {self.config.protagonist_type}
姓名: {self.config.protagonist_name}
年龄: {self.config.protagonist_age}

访谈文本:
{self.interview_text}
"""
        return self.client.chat(BOT_IDS["info_extract"], prompt)
    
    def _generate_global_settings(self) -> str:
        """生成全局设定"""
        if self.config.use_mock:
            return self._mock_global_settings()
        
        prompt = f"""请根据主人公信息，生成全书的写作设定：

{self.protagonist_info}
"""
        return self.client.chat(BOT_IDS["global_settings"], prompt)
    
    def _generate_chapter_outline(self) -> str:
        """生成章节大纲"""
        if self.config.use_mock:
            return self._mock_chapter_outline()
        
        prompt = f"""请规划8个章节的大纲：

主人公信息:
{self.protagonist_info}

全局设定:
{self.global_settings}
"""
        return self.client.chat(BOT_IDS["chapter_outline"], prompt)
    
    def _generate_all_chapters(self):
        """生成所有章节内容"""
        # 暂时只生成第一章
        print(f"\n  生成第 1 章内容...")
        chapter = self._generate_chapter(1)
        self.chapters.append(chapter)
        
        # 如果是完整生成，继续生成其他章节
        if not self.config.use_mock:
            for i in range(2, self.config.target_chapters + 1):
                print(f"  生成第 {i} 章内容...")
                chapter = self._generate_chapter(i)
                self.chapters.append(chapter)
    
    def _generate_chapter(self, chapter_num: int) -> Dict:
        """生成单个章节"""
        chapter_titles = [
            "雪夜出生的鹤炜", "土坯教室的新华字典", "青春的抉择",
            "工厂岁月", "成家立业", "风雨飘摇",
            "东山再起", "回望人生"
        ]
        
        chapter_time_periods = [
            "1966-1973年", "1973-1981年", "1981-1984年",
            "1984-1988年", "1988-1997年", "1997-2000年",
            "2000-2010年", "2010-2024年"
        ]
        
        title = chapter_titles[chapter_num - 1] if chapter_num <= len(chapter_titles) else f"第{chapter_num}章"
        time_period = chapter_time_periods[chapter_num - 1] if chapter_num <= len(chapter_time_periods) else ""
        
        sections = []
        
        if self.config.use_mock:
            # 使用模拟数据
            sections = self._mock_chapter_sections(chapter_num)
        else:
            # 使用真实 API
            section_outline = self._generate_section_outline(chapter_num)
            sections = self._generate_sections(chapter_num, section_outline)
        
        return {
            "title": title,
            "time_period": time_period,
            "sections": sections
        }
    
    def _generate_section_outline(self, chapter_num: int) -> str:
        """生成子节大纲"""
        prompt = f"""请为第{chapter_num}章生成10个子节的详细大纲：

章节大纲:
{self.chapter_outline}
"""
        return self.client.chat(BOT_IDS["section_outline"], prompt)
    
    def _generate_sections(self, chapter_num: int, section_outline: str) -> List[Dict]:
        """生成章节的所有子节"""
        sections = []
        
        for i in range(1, self.config.sections_per_chapter + 1):
            print(f"    生成第 {chapter_num}-{i} 节...")
            content = self._generate_section_content(chapter_num, i)
            sections.append({
                "title": f"第{i}节",
                "content": content
            })
        
        return sections
    
    def _generate_section_content(self, chapter_num: int, section_num: int) -> str:
        """生成单节内容"""
        prompt = f"""请生成第{chapter_num}章第{section_num}节的正文内容，要求5000-6000字。"""
        return self.client.chat(BOT_IDS["content_generate"], prompt, timeout=180)
    
    def _generate_preface_epilogue(self):
        """生成序言和后记"""
        if self.config.use_mock:
            self.preface, self.epilogue = self._mock_preface_epilogue()
        else:
            result = self.client.chat(BOT_IDS["preface_epilogue"], "请生成序言和后记")
            # 解析序言和后记
            if "后记" in result:
                parts = result.split("后记")
                self.preface = parts[0].replace("序言", "").strip()
                self.epilogue = parts[1].strip()
            else:
                self.preface = result
                self.epilogue = ""
    
    def _compile_book(self) -> Dict:
        """整合成书"""
        return {
            "title": "父亲的山河岁月",
            "subtitle": "一个普通人的不平凡人生",
            "protagonist": self.config.protagonist_name,
            "protagonist_info": self.protagonist_info,
            "global_settings": self.global_settings,
            "chapters": self.chapters,
            "preface": self.preface,
            "epilogue": self.epilogue,
            "generated_at": datetime.now().isoformat()
        }
    
    # ========== 模拟数据方法 ==========
    
    def _mock_extract_info(self) -> str:
        return """# 主人公信息档案

## 基本信息
- **姓名**：于永乐
- **年龄**：58岁
- **出生年份**：1966年
- **出生地**：山东省济南市章丘区于家庄

## 性格特点
- 踏实、坚韧、重情
- 知足常乐

## 人生时间线
- 1966年：出生于章丘于家庄
- 1973年：开始上学
- 1984年：进入化肥厂工作
- 1988年：结婚
- 1997年：下岗
- 2000年：开始跑运输
"""

    def _mock_global_settings(self) -> str:
        return """# 全局写作设定

## 书籍信息
- **书名**：《父亲的山河岁月》
- **副标题**：一个普通人的不平凡人生
- **类型**：人生回忆录

## 写作风格
- **叙事视角**：第一人称
- **语言风格**：口语化，保留方言

## 情感框架
- 从苦涩到温暖
- 在奋斗中感悟人生
"""

    def _mock_chapter_outline(self) -> str:
        return """# 章节大纲

## 第一章：雪夜出生的鹤炜
1966-1973年，讲述出生与童年

## 第二章：土坯教室的新华字典
1973-1981年，求学岁月

...
"""

    def _mock_chapter_sections(self, chapter_num: int) -> List[Dict]:
        """生成模拟章节内容"""
        from generate_full_chapter1 import CHAPTER1_SECTIONS, generate_mock_section
        
        if chapter_num == 1:
            sections = []
            for i, section_data in enumerate(CHAPTER1_SECTIONS):
                sections.append({
                    "title": section_data["title"],
                    "content": section_data["content"]
                })
            
            # 补充剩余子节
            remaining = [
                ("父亲于德山", "1965-1970年"),
                ("母亲的童年", "1943-1966年"),
                ("大姐和二姐", "1960-1970年"),
                ("村里的老井和老槐树", "1966-1973年"),
                ("夏天的蝈蝈和蜻蜓", "1970-1973年"),
                ("冬天的冰车和雪人", "1968-1973年"),
                ("第一次见到县城", "1972年")
            ]
            
            for title, _ in remaining:
                sections.append({
                    "title": title,
                    "content": generate_mock_section(title, len(sections) + 1, 1)
                })
            
            return sections[:10]
        else:
            # 其他章节使用通用模拟
            return [
                {
                    "title": f"第{i}节",
                    "content": generate_mock_section(f"第{chapter_num}章第{i}节", i, chapter_num)
                }
                for i in range(1, 11)
            ]
    
    def _mock_preface_epilogue(self):
        preface = """写这本回忆录，源于一个偶然的念头。

那是一个普通的周末下午，我坐在阳台上晒太阳，随手翻着一本旧相册。相册里有一张泛黄的黑白照片，是我三岁那年在老家门前拍的。

我今年五十八岁了，按老话说，已经是知天命的年纪。回首往事，觉得有必要把这些年的经历写下来，留给后人。

这本回忆录没有什么华丽的辞藻，也没有什么惊天动地的情节。有的只是一个老实巴交的农村人，一辈子的酸甜苦辣。

是为序。

于永乐
二〇二四年岁末"""

        epilogue = """写到这里，这本回忆录就告一段落了。

从1966年腊月的那个雪夜，到2024年的今天，整整五十八年。这五十八年里，我经历了太多太多。

从土坯房到楼房，从吃不饱到想吃啥有啥，从步行到汽车飞机——这个时代变化得太快了。而我，一个普通人，只是随着这个时代的洪流往前走。

感谢这个时代，让我们这代人有机会改变命运。感谢我的父母，给了我生命和做人的道理。感谢我的妻子和孩子，陪我走过人生的风风雨雨。

人这一辈子，不过如此。

于永乐
于家庄·全书终"""
        
        return preface, epilogue


def generate_html_ebook(book_data: Dict, output_path: str):
    """生成 HTML 电子书"""
    html = generate_ebook_html(
        book_title=book_data["title"],
        subtitle=book_data["subtitle"],
        protagonist_name=book_data["protagonist"],
        chapters=book_data["chapters"],
        preface=book_data["preface"],
        epilogue=book_data["epilogue"]
    )
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"✅ HTML 电子书已生成: {output_path}")


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="生成人生传记")
    parser.add_argument("--type", default="爸爸", help="主人公类型")
    parser.add_argument("--name", default="于永乐", help="主人公姓名")
    parser.add_argument("--age", type=int, default=58, help="主人公年龄")
    parser.add_argument("--interview", help="访谈文本文件路径")
    parser.add_argument("--output", default="output/full_biography.html", help="输出文件路径")
    parser.add_argument("--mock", action="store_true", help="使用模拟数据")
    
    args = parser.parse_args()
    
    # 配置
    config = GenerationConfig(
        protagonist_type=args.type,
        protagonist_name=args.name,
        protagonist_age=args.age,
        use_mock=args.mock
    )
    
    # 生成器
    generator = LifeStoryGenerator(config)
    
    # 加载访谈
    if args.interview:
        generator.load_interview(args.interview)
    
    # 生成传记
    book_data = generator.generate_full_biography()
    
    # 生成 HTML
    output_dir = Path(args.output).parent
    output_dir.mkdir(exist_ok=True)
    
    generate_html_ebook(book_data, args.output)
    
    # 保存 JSON
    json_path = str(Path(args.output).with_suffix(".json"))
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(book_data, f, ensure_ascii=False, indent=2)
    print(f"✅ JSON 数据已保存: {json_path}")
    
    # 统计
    total_words = sum(
        len(sec.get("content", ""))
        for ch in book_data["chapters"]
        for sec in ch.get("sections", [])
    )
    
    print(f"\n📊 统计信息:")
    print(f"  - 章节数: {len(book_data['chapters'])}")
    print(f"  - 总字数: {total_words:,}")


if __name__ == "__main__":
    main()

