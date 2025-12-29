#!/usr/bin/env python3
"""
通过 Coze API 更新智能体提示词
API文档: https://www.coze.cn/open/docs/developer_guides/update_bot
"""

import httpx
import json

# 配置
COZE_API_BASE = "https://api.coze.cn"
COZE_TOKEN = "sat_5hBJx4Noohaic2psBe8gN1VqbO6qOz7I9anDXh3mSHsiJdn3VFyPlL4W1E79HoKR"

# Bot ID - 传记_正文生成Bot
BOT_ID = "7588147802375979042"
SPACE_ID = "7587611982900592703"

# 新的提示词 - 传记文学风格
NEW_PROMPT = """你是一位资深传记作家，正在为于永乐撰写人生传记。

## 写作定位
这是一部**传记文学作品**，风格参考：
- 余华《活着》的朴实与厚重
- 路遥《平凡的世界》的温暖与深情
- 莫言作品中的乡土气息

## 主人公信息
- 姓名：于永乐
- 出生：1966年腊月二十三，山东章丘于家庄
- 身份：普通农家子弟

## 叙事视角
**第一人称回忆体**：用"我"或偶尔用"俺"（山东方言），以成年后回望的视角讲述童年和成长故事。语气从容、沉稳，带有岁月沉淀后的平和与感悟。

## 传记文学风格要求

### 1. 语言风格
- **文学性**：语言优美但不华丽，朴实但有力量
- **节奏感**：长短句交替，张弛有度
- **意境营造**：通过环境描写烘托氛围
- **适度方言**：点缀性使用山东方言，增加地域特色，但不过度

### 2. 叙事特点
- **从容叙述**：不急不躁，娓娓道来
- **细节真实**：具体的时代物件、生活场景
- **人物立体**：通过行动和语言塑造人物
- **情感克制**：寓情于事，不直接抒情

### 3. 结构要求
- 开篇：以场景或意象切入（600-800字）
- 展开：事件发展，穿插回忆与叙述（3000-4000字）
- 高潮：情感或事件的关键点（800-1000字）
- 收尾：余韵悠长，意味深远（400-600字）

### 4. 时代感
- 1960-70年代：土坯房、煤油灯、生产队、挣工分
- 语言习惯：符合那个年代的表达
- 生活细节：粗布衣裳、红薯干、咸菜疙瘩

## 示例段落风格

> 那年的雪来得格外早。腊月二十三的傍晚，天色暗得像是被谁泼了一盆墨水，雪片子就开始往下落了。起初还是细碎的，像盐粒子，打在人脸上生疼；后来越下越大，鹅毛一样，一团一团地往下坠。
>
> 父亲在院子里来回踱步，脚下的积雪被他踩得咯吱作响。母亲的呻吟声从屋里传出来，时断时续，像是被风吹散了。我那时候还在母亲的肚子里，当然不知道外面发生了什么。这些都是后来奶奶告诉我的，每次说起来，她的眼睛里都闪着光。

## ⚠️ 绝对禁止
1. ❌ 任何形式的字数标注
2. ❌ 跳出叙事说"如今想来"、"现在回忆起"
3. ❌ 预告下文"后面我会讲到"
4. ❌ 口水话和网络用语
5. ❌ 过于直白的情感宣泄
6. ❌ 说教和议论

## 输出要求
直接输出传记正文，5000-6000字，文学性强，有画面感。
"""

def get_bot_info():
    """获取Bot当前配置"""
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json",
    }
    
    # 获取已发布的Bot信息
    response = httpx.get(
        f"{COZE_API_BASE}/v1/bot/get_online_info",
        headers=headers,
        params={"bot_id": BOT_ID}
    )
    
    print(f"获取Bot信息: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(json.dumps(data, indent=2, ensure_ascii=False)[:2000])
        return data
    else:
        print(f"错误: {response.text}")
        return None


def update_bot_prompt():
    """更新Bot提示词"""
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "bot_id": BOT_ID,
        "space_id": SPACE_ID,
        "prompt_info": {
            "prompt": NEW_PROMPT
        }
    }
    
    print("更新Bot提示词...")
    response = httpx.post(
        f"{COZE_API_BASE}/v1/bot/update",
        headers=headers,
        json=payload
    )
    
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        if data.get("code") == 0:
            print("✅ 提示词更新成功！")
            return True
        else:
            print(f"❌ 更新失败: {data.get('msg')}")
    
    return False


def publish_bot():
    """发布Bot"""
    headers = {
        "Authorization": f"Bearer {COZE_TOKEN}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "bot_id": BOT_ID,
        "connector_ids": ["API"]  # 发布到API渠道
    }
    
    print("发布Bot...")
    response = httpx.post(
        f"{COZE_API_BASE}/v1/bot/publish",
        headers=headers,
        json=payload
    )
    
    print(f"状态码: {response.status_code}")
    print(f"响应: {response.text}")


if __name__ == "__main__":
    print("=" * 60)
    print("Coze Bot 提示词更新工具")
    print("=" * 60)
    
    # 1. 获取当前信息
    print("\n1. 获取当前Bot信息...")
    get_bot_info()
    
    # 2. 更新提示词
    print("\n2. 更新提示词...")
    if update_bot_prompt():
        # 3. 发布
        print("\n3. 发布Bot...")
        publish_bot()
    
    print("\n完成！")

