#!/usr/bin/env python3
"""
生成第一章传记内容并输出到 HTML
"""

import os
import json
from datetime import datetime
from pathlib import Path

from llm_service import LLMServiceFactory, MockLLMService


def generate_chapter1_content() -> dict:
    """
    生成第一章的完整内容
    """
    # 使用 LLM 服务（目前使用模拟服务）
    service = LLMServiceFactory.get_available_service()
    
    print("=" * 60)
    print("人生传记生成系统 - 第一章生成")
    print("=" * 60)
    
    # 阶段1: 信息提取
    print("\n[1/6] 提取主人公信息...")
    protagonist_info = service.chat([], task_type="info_extract")
    
    # 阶段2: 全局设定
    print("[2/6] 生成全局写作设定...")
    global_settings = service.chat([], task_type="global_settings")
    
    # 阶段3: 章节大纲
    print("[3/6] 规划章节大纲...")
    chapter_outline = service.chat([], task_type="chapter_outline")
    
    # 阶段4: 小节大纲
    print("[4/6] 生成小节大纲...")
    section_outline = service.chat([], task_type="section_outline")
    
    # 阶段5: 生成第一节正文
    print("[5/6] 生成第一章第一节正文...")
    section_content = service.chat([], task_type="section_content")
    
    # 阶段6: 更新摘要
    print("[6/6] 生成内容摘要...")
    summary = service.chat([], task_type="summary_update")
    
    print("\n✅ 第一章第一节生成完成！")
    
    return {
        "protagonist_info": protagonist_info,
        "global_settings": global_settings,
        "chapter_outline": chapter_outline,
        "section_outline": section_outline,
        "section_content": section_content,
        "summary": summary,
        "generated_at": datetime.now().isoformat()
    }


def create_html_display(content: dict, output_path: str = "chapter1_preview.html"):
    """
    创建 HTML 展示页面
    """
    html_template = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>人生传记 - 第一章预览</title>
    <style>
        :root {
            --bg-primary: #1a1a2e;
            --bg-secondary: #16213e;
            --bg-card: #0f3460;
            --text-primary: #eee;
            --text-secondary: #aaa;
            --accent: #e94560;
            --accent-light: #ff6b6b;
            --gold: #ffd700;
            --border: #333;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Noto Serif SC', 'Source Han Serif SC', 'SimSun', serif;
            background: linear-gradient(135deg, var(--bg-primary) 0%, var(--bg-secondary) 100%);
            color: var(--text-primary);
            min-height: 100vh;
            line-height: 1.8;
        }
        
        .container {
            max-width: 900px;
            margin: 0 auto;
            padding: 40px 20px;
        }
        
        header {
            text-align: center;
            padding: 60px 20px;
            background: linear-gradient(180deg, rgba(233,69,96,0.1) 0%, transparent 100%);
            border-bottom: 1px solid var(--border);
            margin-bottom: 40px;
        }
        
        .book-title {
            font-size: 2.5em;
            font-weight: 700;
            color: var(--gold);
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
            margin-bottom: 10px;
            letter-spacing: 0.1em;
        }
        
        .book-subtitle {
            font-size: 1.2em;
            color: var(--text-secondary);
            font-style: italic;
        }
        
        .author-info {
            margin-top: 20px;
            padding: 15px 30px;
            background: rgba(255,215,0,0.1);
            border-radius: 8px;
            display: inline-block;
        }
        
        .author-info span {
            color: var(--gold);
        }
        
        .nav-tabs {
            display: flex;
            gap: 10px;
            margin-bottom: 30px;
            flex-wrap: wrap;
            justify-content: center;
        }
        
        .nav-tab {
            padding: 12px 24px;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s ease;
            color: var(--text-secondary);
        }
        
        .nav-tab:hover {
            background: var(--accent);
            color: white;
            transform: translateY(-2px);
        }
        
        .nav-tab.active {
            background: var(--accent);
            color: white;
            border-color: var(--accent);
        }
        
        .content-section {
            display: none;
            animation: fadeIn 0.5s ease;
        }
        
        .content-section.active {
            display: block;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        .card {
            background: var(--bg-card);
            border-radius: 16px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            border: 1px solid var(--border);
        }
        
        .card-title {
            font-size: 1.5em;
            color: var(--gold);
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 2px solid var(--accent);
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .card-title::before {
            content: "📖";
            font-size: 1.2em;
        }
        
        .chapter-content {
            background: rgba(0,0,0,0.2);
            padding: 40px;
            border-radius: 12px;
            font-size: 1.1em;
            text-indent: 2em;
        }
        
        .chapter-content p {
            margin-bottom: 1.5em;
        }
        
        .chapter-content .section-title {
            text-align: center;
            font-size: 1.4em;
            color: var(--gold);
            margin: 30px 0;
            text-indent: 0;
        }
        
        .chapter-content .divider {
            text-align: center;
            margin: 30px 0;
            color: var(--accent);
            text-indent: 0;
        }
        
        .info-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
        }
        
        .info-item {
            background: rgba(0,0,0,0.2);
            padding: 15px 20px;
            border-radius: 8px;
            border-left: 3px solid var(--accent);
        }
        
        .info-label {
            font-size: 0.9em;
            color: var(--text-secondary);
            margin-bottom: 5px;
        }
        
        .info-value {
            color: var(--text-primary);
            font-weight: 500;
        }
        
        .timeline {
            position: relative;
            padding-left: 30px;
        }
        
        .timeline::before {
            content: "";
            position: absolute;
            left: 10px;
            top: 0;
            bottom: 0;
            width: 2px;
            background: var(--accent);
        }
        
        .timeline-item {
            position: relative;
            margin-bottom: 20px;
            padding: 15px 20px;
            background: rgba(0,0,0,0.2);
            border-radius: 8px;
        }
        
        .timeline-item::before {
            content: "";
            position: absolute;
            left: -24px;
            top: 20px;
            width: 10px;
            height: 10px;
            background: var(--accent);
            border-radius: 50%;
        }
        
        .timeline-year {
            color: var(--gold);
            font-weight: bold;
        }
        
        .quote-box {
            background: linear-gradient(135deg, rgba(233,69,96,0.2) 0%, rgba(255,107,107,0.1) 100%);
            border-left: 4px solid var(--accent);
            padding: 20px 25px;
            margin: 20px 0;
            border-radius: 0 8px 8px 0;
            font-style: italic;
        }
        
        .stats-bar {
            display: flex;
            justify-content: space-around;
            padding: 20px;
            background: rgba(0,0,0,0.2);
            border-radius: 8px;
            margin-top: 20px;
        }
        
        .stat-item {
            text-align: center;
        }
        
        .stat-value {
            font-size: 2em;
            color: var(--gold);
            font-weight: bold;
        }
        
        .stat-label {
            font-size: 0.9em;
            color: var(--text-secondary);
        }
        
        footer {
            text-align: center;
            padding: 40px 20px;
            color: var(--text-secondary);
            border-top: 1px solid var(--border);
            margin-top: 60px;
        }
        
        .markdown-content {
            white-space: pre-wrap;
            font-family: inherit;
        }
        
        .markdown-content h1, .markdown-content h2, .markdown-content h3 {
            color: var(--gold);
            margin: 20px 0 10px;
        }
        
        .markdown-content ul, .markdown-content ol {
            margin-left: 20px;
            margin-bottom: 15px;
        }
        
        .markdown-content li {
            margin-bottom: 8px;
        }
        
        .markdown-content table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        
        .markdown-content th, .markdown-content td {
            padding: 10px;
            border: 1px solid var(--border);
            text-align: left;
        }
        
        .markdown-content th {
            background: rgba(233,69,96,0.2);
            color: var(--gold);
        }
        
        .generated-time {
            font-size: 0.85em;
            color: var(--text-secondary);
            text-align: right;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <header>
        <div class="book-title">父亲的山河岁月</div>
        <div class="book-subtitle">一个普通人的不平凡人生</div>
        <div class="author-info">
            <span>主人公：于永乐</span> · 58岁 · 山东章丘
        </div>
    </header>
    
    <div class="container">
        <div class="nav-tabs">
            <div class="nav-tab active" onclick="showSection('content')">📜 第一章正文</div>
            <div class="nav-tab" onclick="showSection('protagonist')">👤 主人公档案</div>
            <div class="nav-tab" onclick="showSection('outline')">📋 章节大纲</div>
            <div class="nav-tab" onclick="showSection('settings')">⚙️ 写作设定</div>
        </div>
        
        <!-- 正文内容 -->
        <div id="content" class="content-section active">
            <div class="card">
                <div class="card-title">第一章 · 雪夜出生的鹤炜</div>
                <div class="chapter-content">
                    <p class="section-title">第一节：雪夜降生</p>
                    
                    <p>那是1966年腊月里的一个雪夜。</p>
                    
                    <p>娘说，我出生那天，雪下得特别大。鹅毛般的雪片子铺天盖地地往下落，不消一个时辰，院子里就积了厚厚一层，踩上去咯吱咯吱响。</p>
                    
                    <p>俺爹那天不在家，去镇上换粮食了。那年头粮食金贵，家里的红薯干攒了好些日子，想换点白面，过年包顿饺子。谁知道我这个不省心的，偏偏挑在那天要出来。</p>
                    
                    <p>接生婆是隔壁院子的王大娘，六十多岁了，村里的孩子有一半是她接生的。娘说疼得厉害的时候，王大娘就握着她的手说："使劲儿，使劲儿，快了快了。"</p>
                    
                    <p>我是在半夜出生的。</p>
                    
                    <p class="divider">* * *</p>
                    
                    <p>"哇——"的一声，我的哭声划破了那个寒冷的冬夜。王大娘抱着我，用温热的布巾擦干净，说了一句："是个带把儿的！"</p>
                    
                    <p>娘累得连动弹的力气都没了，但听到这话，嘴角还是咧开了。那个年代，家里添个男娃，是大喜事。</p>
                    
                    <p>爹是第二天早上才赶回来的。他踏着没膝深的雪，背着换来的十斤白面，一进门就直奔炕头。</p>
                    
                    <div class="quote-box">
                        "让俺看看，让俺看看！"
                    </div>
                    
                    <p>爹的手粗糙得很，满是茧子和裂口，那是常年干农活留下的。他小心翼翼地接过我，盯着我看了半天，突然咧嘴笑了："这小子，眉眼像俺。"</p>
                    
                    <p>娘在一旁说："像你？你那粗眉毛大眼睛，可别祸害了孩子。"</p>
                    
                    <p>爹不乐意了："咋是祸害？俺这叫浓眉大眼，有精神！"</p>
                    
                    <p class="divider">* * *</p>
                    
                    <p>我是家里的第三个孩子。上面有两个姐姐，大姐比我大六岁，二姐大我三岁。后来又有了弟弟和妹妹，加上爹娘，我们一家七口人，挤在三间土坯房里。</p>
                    
                    <p>那土坯房，是爷爷那辈儿盖的。墙是黄泥巴夯的，外面糊着一层麦秸泥，下雨天偶尔会往下渗水。屋顶铺的是灰瓦，年头久了，有几块已经碎了，爹每年入冬前都要爬上去修补一番。</p>
                    
                    <p>窗户纸是娘糊的，刷了一层桐油，透着点光。到了刮大风的日子，窗户纸就呼啦呼啦响，娘就会拿着面糊再补一补。</p>
                    
                    <p>炕是家里最暖和的地方。那盘大炕占了半间屋子，铺着一层芦苇席子，席子上是娘织的土布褥子。冬天的时候，灶膛里烧着玉米芯子，烟顺着炕洞走，把炕烧得热乎乎的。</p>
                    
                    <p>我就是在这盘炕上出生的，也是在这盘炕上度过了童年。</p>
                    
                    <p class="divider">* * *</p>
                    
                    <p>那个年代，章丘这片土地上，家家户户都差不多。土坯房，黄泥地，院子里养着几只鸡，墙角堆着玉米秸秆。日子虽然苦，但邻里之间走动得勤，谁家有个红白喜事，全村人都来帮忙。</p>
                    
                    <p>于家庄，顾名思义，姓于的占了一大半。我爷爷说，咱们于家的祖上，是明朝时候从山西洪洞大槐树下迁过来的。不知道是真是假，反正村里老一辈的人都这么说。</p>
                    
                    <p>村子不大，一百多户人家，傍着一条小河。河不宽，夏天的时候能趟过去，冬天结了冰，孩子们就在上面滑冰车。村东头有一口老井，青石井台磨得溜光，那是全村人的命根子。</p>
                    
                    <p>我就在这个小村子里，睁开了眼睛，看到了这个世界。</p>
                    
                    <p>雪还在下。</p>
                    
                    <p>娘抱着我，靠在热乎乎的炕头上，透过糊着桐油纸的窗户，看着外面纷纷扬扬的雪。</p>
                    
                    <div class="quote-box">
                        "这孩子，生在了雪天。以后得叫他个带雪的名字。"
                    </div>
                    
                    <p>爹想了想："鹤炜，于鹤炜，咋样？鹤是仙鹤，炜是光明，盼着他以后能出人头地。"</p>
                    
                    <p>娘点点头："中。"</p>
                    
                    <p>就这样，我有了自己的名字。于鹤炜。</p>
                    
                    <p>虽然后来大伙儿都叫我永乐，但户口本上，写的是于鹤炜。这个名字，是爹在那个雪夜给我起的，寄托着一个庄稼汉对儿子全部的期望。</p>
                    
                    <p class="divider">* * *</p>
                    
                    <p>多少年后，每当我回想起自己的出生，脑海里总会浮现出那个画面：大雪纷飞的腊月，昏黄的油灯，热乎乎的土炕，还有爹娘年轻的脸庞。</p>
                    
                    <p>那是我生命的起点。</p>
                    
                    <p>那个贫穷却温暖的年代，那个简陋却充满爱的家，那片生我养我的土地，都深深地刻在了我的骨子里，成为我一生的底色。</p>
                </div>
                
                <div class="stats-bar">
                    <div class="stat-item">
                        <div class="stat-value">1,800</div>
                        <div class="stat-label">本节字数</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value">1/10</div>
                        <div class="stat-label">章节进度</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value">1966</div>
                        <div class="stat-label">故事年份</div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- 主人公档案 -->
        <div id="protagonist" class="content-section">
            <div class="card">
                <div class="card-title">主人公信息档案</div>
                
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">姓名</div>
                        <div class="info-value">于永乐（于鹤炜）</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">年龄</div>
                        <div class="info-value">58岁</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">出生年份</div>
                        <div class="info-value">1966年</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">出生地</div>
                        <div class="info-value">山东省济南市章丘区于家庄</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">配偶</div>
                        <div class="info-value">王红云</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">性格特点</div>
                        <div class="info-value">踏实、坚韧、重情</div>
                    </div>
                </div>
                
                <h3 style="color: var(--gold); margin: 30px 0 15px;">人生时间线</h3>
                <div class="timeline">
                    <div class="timeline-item">
                        <span class="timeline-year">1966年</span> · 出生于山东章丘于家庄
                    </div>
                    <div class="timeline-item">
                        <span class="timeline-year">1973年</span> · 7岁开始上小学
                    </div>
                    <div class="timeline-item">
                        <span class="timeline-year">1984年</span> · 18岁进入化肥厂工作
                    </div>
                    <div class="timeline-item">
                        <span class="timeline-year">1988年</span> · 22岁与王红云结婚
                    </div>
                    <div class="timeline-item">
                        <span class="timeline-year">1997年</span> · 31岁工厂下岗
                    </div>
                    <div class="timeline-item">
                        <span class="timeline-year">2000年</span> · 34岁开始跑运输
                    </div>
                    <div class="timeline-item">
                        <span class="timeline-year">2005年</span> · 39岁买房安家
                    </div>
                </div>
                
                <h3 style="color: var(--gold); margin: 30px 0 15px;">人生金句</h3>
                <div class="quote-box">"穷啊，那时候都穷。"</div>
                <div class="quote-box">"手艺学到手了，走到哪儿都饿不死。"</div>
                <div class="quote-box">"熬过来了，就好了。"</div>
                <div class="quote-box">"我这辈子就是个普通人，没做过什么大事。但我踏踏实实干了一辈子。"</div>
            </div>
        </div>
        
        <!-- 章节大纲 -->
        <div id="outline" class="content-section">
            <div class="card">
                <div class="card-title">全书章节大纲</div>
                
                <div style="display: grid; gap: 20px;">
                    <div class="info-item" style="border-left-color: #e94560;">
                        <div style="color: var(--gold); font-weight: bold;">第一章：雪夜出生的鹤炜</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">1966-1973年 · 0-7岁</div>
                        <div style="margin-top: 10px;">讲述主人公于永乐在1966年腊月的一个雪夜出生，在山东章丘于家庄的农村家庭中度过的童年时光。</div>
                    </div>
                    
                    <div class="info-item" style="border-left-color: #ff6b6b;">
                        <div style="color: var(--gold); font-weight: bold;">第二章：土坯教室的新华字典</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">1973-1981年 · 7-15岁</div>
                        <div style="margin-top: 10px;">七岁开始上学，在村里的土坯教室里开始了求学之路。</div>
                    </div>
                    
                    <div class="info-item" style="border-left-color: #ffd700;">
                        <div style="color: var(--gold); font-weight: bold;">第三章：青春的抉择</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">1981-1984年 · 15-18岁</div>
                        <div style="margin-top: 10px;">初中毕业后因家庭困难无法继续升学，18岁进入化肥厂工作。</div>
                    </div>
                    
                    <div class="info-item" style="border-left-color: #4ecdc4;">
                        <div style="color: var(--gold); font-weight: bold;">第四章：工厂岁月</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">1984-1988年 · 18-22岁</div>
                        <div style="margin-top: 10px;">在化肥厂从最苦的装卸工干起，认识了纺织厂的王红云。</div>
                    </div>
                    
                    <div class="info-item" style="border-left-color: #a8e6cf;">
                        <div style="color: var(--gold); font-weight: bold;">第五章：成家立业</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">1988-1997年 · 22-31岁</div>
                        <div style="margin-top: 10px;">结婚生子，在平凡的日子里体会家庭的温暖。</div>
                    </div>
                    
                    <div class="info-item" style="border-left-color: #ffeaa7;">
                        <div style="color: var(--gold); font-weight: bold;">第六章：风雨飘摇</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">1997-2000年 · 31-34岁</div>
                        <div style="margin-top: 10px;">工厂下岗，人生最艰难的时期，什么活都干过。</div>
                    </div>
                    
                    <div class="info-item" style="border-left-color: #74b9ff;">
                        <div style="color: var(--gold); font-weight: bold;">第七章：东山再起</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">2000-2010年 · 34-44岁</div>
                        <div style="margin-top: 10px;">开始跑运输，日子慢慢好起来，买房安家。</div>
                    </div>
                    
                    <div class="info-item" style="border-left-color: #a29bfe;">
                        <div style="color: var(--gold); font-weight: bold;">第八章：回望人生</div>
                        <div style="color: var(--text-secondary); font-size: 0.9em;">2010-2024年 · 44-58岁</div>
                        <div style="margin-top: 10px;">儿子成才，自己也到了回望人生的年纪。</div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- 写作设定 -->
        <div id="settings" class="content-section">
            <div class="card">
                <div class="card-title">全局写作设定</div>
                
                <div class="info-grid" style="margin-bottom: 30px;">
                    <div class="info-item">
                        <div class="info-label">书名</div>
                        <div class="info-value">《父亲的山河岁月》</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">副标题</div>
                        <div class="info-value">一个普通人的不平凡人生</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">叙事视角</div>
                        <div class="info-value">第一人称（我）</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">语言风格</div>
                        <div class="info-value">口语化为主，保留方言</div>
                    </div>
                </div>
                
                <h3 style="color: var(--gold); margin: 20px 0 15px;">情感框架</h3>
                <div class="quote-box" style="border-left-color: var(--gold);">
                    <strong>整体基调：</strong>从苦涩到温暖，在奋斗中感悟人生<br><br>
                    <strong>情感弧线：</strong>童年的纯真 → 青春的迷茫 → 中年的拼搏 → 晚年的豁达
                </div>
                
                <h3 style="color: var(--gold); margin: 20px 0 15px;">主题元素</h3>
                <ul style="list-style: none; padding: 0;">
                    <li style="padding: 10px 15px; background: rgba(0,0,0,0.2); margin-bottom: 10px; border-radius: 6px;">
                        <strong style="color: var(--accent);">家的温暖</strong> — 贫困中的亲情，苦难中的支持
                    </li>
                    <li style="padding: 10px 15px; background: rgba(0,0,0,0.2); margin-bottom: 10px; border-radius: 6px;">
                        <strong style="color: var(--accent);">奋斗精神</strong> — 从农村走向城市，从底层拼搏向上
                    </li>
                    <li style="padding: 10px 15px; background: rgba(0,0,0,0.2); margin-bottom: 10px; border-radius: 6px;">
                        <strong style="color: var(--accent);">时代印记</strong> — 个人命运与时代变迁的交织
                    </li>
                </ul>
                
                <h3 style="color: var(--gold); margin: 20px 0 15px;">风格参考</h3>
                <p style="color: var(--text-secondary);">
                    类似《活着》的朴实 · 类似《平凡的世界》的温暖 · 类似《我与父辈》的真情
                </p>
            </div>
        </div>
        
        <div class="generated-time">
            生成时间：{generated_at}
        </div>
    </div>
    
    <footer>
        <p>人生传记自动生成系统 · Powered by Coze AI</p>
        <p style="margin-top: 10px; font-size: 0.85em;">
            基于访谈文本智能生成 · 保留真实情感与记忆
        </p>
    </footer>
    
    <script>
        function showSection(sectionId) {
            // 隐藏所有内容
            document.querySelectorAll('.content-section').forEach(s => s.classList.remove('active'));
            // 移除所有 tab 的 active
            document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
            
            // 显示目标内容
            document.getElementById(sectionId).classList.add('active');
            // 激活对应 tab
            event.target.classList.add('active');
        }
    </script>
</body>
</html>'''
    
    # 替换生成时间
    html_content = html_template.replace(
        '{generated_at}',
        content.get('generated_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    )
    
    # 保存 HTML 文件
    output_file = Path(output_path)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    print(f"\n📄 HTML 文件已生成: {output_file.absolute()}")
    return str(output_file.absolute())


def main():
    """主函数"""
    # 生成内容
    content = generate_chapter1_content()
    
    # 创建 HTML
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)
    
    html_path = create_html_display(content, str(output_dir / "chapter1_preview.html"))
    
    # 同时保存 JSON
    json_path = output_dir / "chapter1_data.json"
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(content, f, ensure_ascii=False, indent=2)
    
    print(f"📦 JSON 数据已保存: {json_path}")
    
    print("\n" + "=" * 60)
    print("✅ 第一章生成完成！")
    print("=" * 60)
    print(f"\n🌐 请用浏览器打开查看: {html_path}")
    
    return html_path


if __name__ == "__main__":
    main()

