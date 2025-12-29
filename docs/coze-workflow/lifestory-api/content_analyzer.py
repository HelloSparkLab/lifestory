#!/usr/bin/env python3
"""
内容分析模块
包含情感分析、风格检查、质量评估等功能
"""

import re
from typing import Dict, List, Tuple
from dataclasses import dataclass, field
from collections import Counter


# ========================================
# 情感分析
# ========================================

@dataclass
class EmotionResult:
    """情感分析结果"""
    primary_emotion: str
    emotion_scores: Dict[str, float]
    emotional_intensity: float  # 0-1
    emotional_arc: List[str]


class EmotionAnalyzer:
    """情感分析器"""
    
    def __init__(self):
        # 情感词典
        self.emotion_words = {
            "joy": ["高兴", "快乐", "开心", "欢喜", "喜悦", "兴奋", "幸福", "甜蜜", 
                   "温馨", "温暖", "欣慰", "满足", "骄傲", "自豪"],
            "sadness": ["悲伤", "难过", "伤心", "痛苦", "悲痛", "惋惜", "遗憾", 
                       "惆怅", "忧伤", "凄凉", "孤独", "寂寞", "失落"],
            "anger": ["愤怒", "生气", "恼火", "气愤", "愤恨", "不满", "恼怒"],
            "fear": ["害怕", "恐惧", "担心", "忧虑", "焦虑", "紧张", "不安"],
            "surprise": ["惊讶", "吃惊", "意外", "震惊", "诧异", "出乎意料"],
            "nostalgia": ["怀念", "回忆", "想念", "思念", "追忆", "眷恋", "留恋"],
            "gratitude": ["感激", "感谢", "感恩", "感动", "铭记"],
            "hope": ["希望", "期待", "盼望", "憧憬", "向往"]
        }
        
        # 情感强度词
        self.intensifiers = ["非常", "特别", "十分", "极其", "无比", "格外", "尤其"]
        self.diminishers = ["有点", "稍微", "略微", "些许", "一点"]
    
    def analyze(self, text: str) -> EmotionResult:
        """分析文本情感"""
        emotion_counts = {emotion: 0 for emotion in self.emotion_words}
        
        # 统计情感词
        for emotion, words in self.emotion_words.items():
            for word in words:
                count = text.count(word)
                emotion_counts[emotion] += count
        
        # 计算总数
        total = sum(emotion_counts.values())
        if total == 0:
            return EmotionResult(
                primary_emotion="neutral",
                emotion_scores={e: 0 for e in self.emotion_words},
                emotional_intensity=0,
                emotional_arc=[]
            )
        
        # 计算比例
        emotion_scores = {e: c / total for e, c in emotion_counts.items()}
        
        # 主要情感
        primary_emotion = max(emotion_scores, key=emotion_scores.get)
        
        # 情感强度
        intensity = self._calculate_intensity(text, total)
        
        # 情感弧线（按段落分析）
        emotional_arc = self._analyze_arc(text)
        
        return EmotionResult(
            primary_emotion=primary_emotion,
            emotion_scores=emotion_scores,
            emotional_intensity=intensity,
            emotional_arc=emotional_arc
        )
    
    def _calculate_intensity(self, text: str, emotion_count: int) -> float:
        """计算情感强度"""
        # 基础强度
        base_intensity = min(emotion_count / 100, 0.5)
        
        # 强化词加成
        intensifier_count = sum(text.count(word) for word in self.intensifiers)
        intensifier_bonus = min(intensifier_count * 0.05, 0.3)
        
        # 弱化词减成
        diminisher_count = sum(text.count(word) for word in self.diminishers)
        diminisher_penalty = min(diminisher_count * 0.03, 0.2)
        
        return min(base_intensity + intensifier_bonus - diminisher_penalty, 1.0)
    
    def _analyze_arc(self, text: str) -> List[str]:
        """分析情感弧线"""
        paragraphs = text.split("\n\n")
        arc = []
        
        for para in paragraphs[:10]:  # 只分析前10段
            para_emotions = Counter()
            for emotion, words in self.emotion_words.items():
                for word in words:
                    if word in para:
                        para_emotions[emotion] += 1
            
            if para_emotions:
                dominant = para_emotions.most_common(1)[0][0]
                arc.append(dominant)
            else:
                arc.append("neutral")
        
        return arc


# ========================================
# 风格检查
# ========================================

@dataclass
class StyleCheckResult:
    """风格检查结果"""
    overall_score: float  # 0-100
    issues: List[Dict]
    suggestions: List[str]
    statistics: Dict


class StyleChecker:
    """风格检查器"""
    
    def __init__(self):
        # 禁止的表达
        self.forbidden_phrases = [
            "热泪盈眶", "心情无比激动", "激动万分", "感动得热泪盈眶",
            "我认为", "我觉得", "综上所述", "总之",
            "首先...其次...最后", "众所周知"
        ]
        
        # 现代网络用语（需要避免）
        self.modern_slang = [
            "666", "yyds", "绝绝子", "无语子", "芭比Q", "笑死",
            "破防", "emo", "躺平", "内卷", "凡尔赛"
        ]
        
        # 推荐的方言词
        self.dialect_words = [
            "俺", "咋", "中", "得劲", "稀罕", "待见", "咱",
            "老爷们儿", "老娘们儿", "晌午", "黑下"
        ]
        
        # 五感描写关键词
        self.sensory_words = {
            "visual": ["看", "望", "瞧", "眼", "颜色", "光", "影", "红", "绿", "蓝", "白", "黑"],
            "auditory": ["听", "声", "音", "响", "叫", "喊", "唱", "静", "默"],
            "olfactory": ["闻", "香", "臭", "味道", "气味"],
            "tactile": ["摸", "触", "冷", "热", "温", "凉", "粗糙", "光滑", "疼"],
            "gustatory": ["尝", "甜", "苦", "辣", "咸", "酸", "吃", "喝"]
        }
    
    def check(self, text: str) -> StyleCheckResult:
        """检查文本风格"""
        issues = []
        suggestions = []
        
        # 1. 检查禁止表达
        for phrase in self.forbidden_phrases:
            if phrase in text:
                issues.append({
                    "type": "forbidden_phrase",
                    "severity": "warning",
                    "message": f"包含禁止表达: '{phrase}'",
                    "suggestion": "改用更克制的表达方式"
                })
        
        # 2. 检查现代网络用语
        for slang in self.modern_slang:
            if slang in text:
                issues.append({
                    "type": "modern_slang",
                    "severity": "error",
                    "message": f"包含现代网络用语: '{slang}'",
                    "suggestion": "使用符合时代背景的表达"
                })
        
        # 3. 检查五感描写
        sensory_coverage = self._check_sensory(text)
        missing_senses = [s for s, found in sensory_coverage.items() if not found]
        if missing_senses:
            suggestions.append(f"建议添加{'/'.join(missing_senses)}描写")
        
        # 4. 检查对话占比
        dialogue_ratio = self._calculate_dialogue_ratio(text)
        if dialogue_ratio < 0.2:
            issues.append({
                "type": "low_dialogue",
                "severity": "warning",
                "message": f"对话占比过低: {dialogue_ratio:.1%}",
                "suggestion": "增加人物对话，让文章更生动"
            })
        elif dialogue_ratio > 0.5:
            issues.append({
                "type": "high_dialogue",
                "severity": "info",
                "message": f"对话占比较高: {dialogue_ratio:.1%}",
                "suggestion": "可适当增加叙述和描写"
            })
        
        # 5. 检查段落长度
        paragraph_issues = self._check_paragraphs(text)
        issues.extend(paragraph_issues)
        
        # 6. 方言使用检查
        dialect_count = sum(1 for word in self.dialect_words if word in text)
        if dialect_count == 0:
            suggestions.append("可适当加入方言词汇增加地方特色")
        
        # 统计信息
        statistics = {
            "word_count": len(text),
            "paragraph_count": len([p for p in text.split("\n\n") if p.strip()]),
            "dialogue_ratio": dialogue_ratio,
            "sensory_coverage": sensory_coverage,
            "dialect_words_count": dialect_count
        }
        
        # 计算总分
        error_count = len([i for i in issues if i["severity"] == "error"])
        warning_count = len([i for i in issues if i["severity"] == "warning"])
        overall_score = max(100 - error_count * 10 - warning_count * 3, 0)
        
        return StyleCheckResult(
            overall_score=overall_score,
            issues=issues,
            suggestions=suggestions,
            statistics=statistics
        )
    
    def _check_sensory(self, text: str) -> Dict[str, bool]:
        """检查五感描写"""
        coverage = {}
        for sense, words in self.sensory_words.items():
            coverage[sense] = any(word in text for word in words)
        return coverage
    
    def _calculate_dialogue_ratio(self, text: str) -> float:
        """计算对话占比"""
        # 匹配引号内的内容
        dialogue_pattern = r'[""「」]([^""「」]*)[""「」]'
        dialogues = re.findall(dialogue_pattern, text)
        dialogue_length = sum(len(d) for d in dialogues)
        return dialogue_length / len(text) if text else 0
    
    def _check_paragraphs(self, text: str) -> List[Dict]:
        """检查段落"""
        issues = []
        paragraphs = [p for p in text.split("\n\n") if p.strip()]
        
        for i, para in enumerate(paragraphs):
            if len(para) > 500:
                issues.append({
                    "type": "long_paragraph",
                    "severity": "info",
                    "message": f"第{i+1}段过长: {len(para)}字",
                    "suggestion": "考虑分割成多个段落"
                })
            elif len(para) < 50 and not any(c in para for c in ['"', '"', '「', '」', '*', '—']):
                issues.append({
                    "type": "short_paragraph",
                    "severity": "info",
                    "message": f"第{i+1}段过短: {len(para)}字",
                    "suggestion": "考虑与相邻段落合并"
                })
        
        return issues


# ========================================
# 时代一致性检查
# ========================================

class EraConsistencyChecker:
    """时代一致性检查器"""
    
    def __init__(self):
        # 不同年代的物品
        self.era_items = {
            "1960s": ["煤油灯", "土坯房", "收音机", "自行车", "手电筒"],
            "1970s": ["生产队", "工分", "知青", "大字报", "样板戏"],
            "1980s": ["黑白电视", "录音机", "喇叭裤", "蛤蟆镜", "万元户"],
            "1990s": ["彩电", "BP机", "下岗", "打工潮", "绿皮火车"],
            "2000s": ["手机", "网吧", "QQ", "私家车", "商品房"],
            "2010s": ["智能手机", "微信", "网购", "高铁", "移动支付"]
        }
        
        # 需要避免的穿越词汇
        self.anachronisms = {
            "pre_1980": ["手机", "电脑", "网络", "上网", "微信", "支付宝", "淘宝"],
            "pre_1990": ["互联网", "笔记本电脑", "数码", "APP"],
            "pre_2000": ["智能手机", "微博", "微信", "抖音", "快递"]
        }
    
    def check(self, text: str, era: str) -> List[Dict]:
        """检查时代一致性"""
        issues = []
        
        # 确定年代
        era_year = self._parse_era(era)
        if era_year is None:
            return issues
        
        # 检查穿越词汇
        if era_year < 1980:
            for word in self.anachronisms["pre_1980"]:
                if word in text:
                    issues.append({
                        "type": "anachronism",
                        "severity": "error",
                        "message": f"'{word}' 在{era}年代不存在",
                        "suggestion": f"使用符合{era}年代的表达"
                    })
        
        if era_year < 1990:
            for word in self.anachronisms["pre_1990"]:
                if word in text:
                    issues.append({
                        "type": "anachronism",
                        "severity": "error",
                        "message": f"'{word}' 在{era}年代不常见"
                    })
        
        if era_year < 2000:
            for word in self.anachronisms["pre_2000"]:
                if word in text:
                    issues.append({
                        "type": "anachronism",
                        "severity": "error",
                        "message": f"'{word}' 在{era}年代不存在"
                    })
        
        return issues
    
    def _parse_era(self, era: str) -> int:
        """解析年代"""
        # 匹配年份
        match = re.search(r'(\d{4})', era)
        if match:
            return int(match.group(1))
        
        # 匹配年代描述
        if "六十年代" in era or "60年代" in era:
            return 1960
        elif "七十年代" in era or "70年代" in era:
            return 1970
        elif "八十年代" in era or "80年代" in era:
            return 1980
        elif "九十年代" in era or "90年代" in era:
            return 1990
        
        return None
    
    def get_era_suggestions(self, era: str) -> List[str]:
        """获取年代相关的写作建议"""
        era_year = self._parse_era(era)
        if era_year is None:
            return []
        
        suggestions = []
        decade = f"{era_year // 10 * 10}s"
        
        if decade in self.era_items:
            items = self.era_items[decade]
            suggestions.append(f"可使用的时代物品: {', '.join(items)}")
        
        return suggestions


# ========================================
# 综合内容分析器
# ========================================

class ContentAnalyzer:
    """综合内容分析器"""
    
    def __init__(self):
        self.emotion_analyzer = EmotionAnalyzer()
        self.style_checker = StyleChecker()
        self.era_checker = EraConsistencyChecker()
    
    def analyze(self, text: str, era: str = "") -> Dict:
        """综合分析"""
        # 情感分析
        emotion_result = self.emotion_analyzer.analyze(text)
        
        # 风格检查
        style_result = self.style_checker.check(text)
        
        # 时代一致性
        era_issues = self.era_checker.check(text, era) if era else []
        era_suggestions = self.era_checker.get_era_suggestions(era) if era else []
        
        # 合并所有问题
        all_issues = style_result.issues + era_issues
        all_suggestions = style_result.suggestions + era_suggestions
        
        # 计算总分
        error_count = len([i for i in all_issues if i["severity"] == "error"])
        warning_count = len([i for i in all_issues if i["severity"] == "warning"])
        overall_score = max(100 - error_count * 15 - warning_count * 5, 0)
        
        return {
            "overall_score": overall_score,
            "emotion": {
                "primary": emotion_result.primary_emotion,
                "scores": emotion_result.emotion_scores,
                "intensity": emotion_result.emotional_intensity,
                "arc": emotion_result.emotional_arc
            },
            "style": {
                "score": style_result.overall_score,
                "statistics": style_result.statistics
            },
            "issues": all_issues,
            "suggestions": all_suggestions
        }
    
    def generate_report(self, text: str, era: str = "") -> str:
        """生成分析报告"""
        result = self.analyze(text, era)
        
        report = []
        report.append("=" * 50)
        report.append("内容分析报告")
        report.append("=" * 50)
        
        # 总分
        score = result["overall_score"]
        grade = "优秀" if score >= 80 else "良好" if score >= 60 else "需改进"
        report.append(f"\n总体评分: {score}/100 ({grade})")
        
        # 情感分析
        report.append(f"\n--- 情感分析 ---")
        report.append(f"主要情感: {result['emotion']['primary']}")
        report.append(f"情感强度: {result['emotion']['intensity']:.1%}")
        
        # 风格统计
        report.append(f"\n--- 风格统计 ---")
        stats = result["style"]["statistics"]
        report.append(f"字数: {stats['word_count']:,}")
        report.append(f"段落数: {stats['paragraph_count']}")
        report.append(f"对话占比: {stats['dialogue_ratio']:.1%}")
        
        # 问题
        if result["issues"]:
            report.append(f"\n--- 发现问题 ({len(result['issues'])}) ---")
            for issue in result["issues"]:
                icon = "❌" if issue["severity"] == "error" else "⚠️"
                report.append(f"{icon} {issue['message']}")
        
        # 建议
        if result["suggestions"]:
            report.append(f"\n--- 改进建议 ---")
            for suggestion in result["suggestions"]:
                report.append(f"💡 {suggestion}")
        
        report.append("\n" + "=" * 50)
        
        return "\n".join(report)


# ========================================
# 主函数
# ========================================

def main():
    """测试内容分析功能"""
    
    test_text = """
    那是1966年腊月的一个雪夜，我降生在于家庄村西头的那三间土坯房里。
    
    我娘后来常说，那天晚上雪下得特别大，鹅毛般的雪片漫天飞舞，
    把整个村子都盖成了白茫茫一片。我爹在外屋里等着，心里急得不行，
    来来回回地踱步，地上都被他踩出了一条深深的印子。
    
    "哇——"等听到我的第一声啼哭，我爹才长长地舒了一口气。
    他推开门，一股寒风裹着雪花涌了进来。
    
    "是个小子！"接生婆从里屋探出头来喊道，脸上带着笑。
    
    我爹愣了一下，然后激动得手都有些发抖。他从怀里掏出一包烟，
    要给接生婆，手忙脚乱的，差点把烟都洒了一地。
    
    "德山啊，你这当爹的，咋还紧张成这样！"接生婆打趣道。
    
    村里的老人都说，雪夜出生的孩子，命硬。
    我不知道这话准不准，但我这一辈子，确实经历了不少风风雨雨。
    
    那时候的日子虽然苦，但也有别样的温馨。
    煤油灯昏黄的光芒下，一家人围坐在炕头上，
    外面是呼啸的北风和漫天的飞雪，屋里却暖融融的。
    """
    
    analyzer = ContentAnalyzer()
    
    # 生成报告
    report = analyzer.generate_report(test_text, "1966年")
    print(report)


if __name__ == "__main__":
    main()

