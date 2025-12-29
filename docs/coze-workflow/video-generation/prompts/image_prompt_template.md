# 图像生成 Prompt 模板

## 基础结构

```
[时代年份][地点][场景类型]，[主体描述]，[环境细节]，[光线描述]，[色调风格]，[技术关键词]
```

## 年代视觉特征

### 1960年代
- **色调**: 灰暗、低饱和度、复古棕黄
- **环境**: 土坯房、石板路、煤油灯、农村集市
- **服装**: 中山装、蓝布衫、补丁衣服
- **物品**: 搪瓷缸、煤油灯、木质家具
- **关键词**: vintage 1960s China, desaturated, documentary

### 1970年代
- **色调**: 军绿为主、革命红、灰蓝
- **环境**: 简陋教室、生产队、田间地头
- **服装**: 绿军装、劳动布、红卫兵服
- **物品**: 广播喇叭、毛主席像、红宝书
- **关键词**: 1970s China, revolutionary era, muted colors

### 1980年代
- **色调**: 开始有彩色、暖黄、明亮
- **环境**: 国营工厂、百货商店、录像厅
- **服装**: 的确良、喇叭裤、红毛衣
- **物品**: 收录机、黑白电视、自行车
- **关键词**: 1980s China, warm tones, hopeful atmosphere

### 1990年代
- **色调**: 彩色、日常、写实
- **环境**: 下岗工厂、个体户、农贸市场
- **服装**: 西装、夹克、连衣裙
- **物品**: 大哥大、VCD、摩托车
- **关键词**: 1990s China, realistic, transitional era

### 2000年代至今
- **色调**: 现代、明亮、饱和
- **环境**: 城市住宅、公园、现代建筑
- **服装**: 现代休闲装
- **物品**: 智能手机、私家车、高楼大厦
- **关键词**: modern China, contemporary, high quality

## 场景类型模板

### 农村场景
```
[年代]中国北方农村[季节]，[村庄/田野/院落]，[具体场景描述]，[自然光线]，[怀旧色调]，cinematic, documentary style, rural China
```

### 工厂场景
```
[年代]中国国营工厂[车间/大门/宿舍]，[工人活动描述]，[工业环境细节]，[室内/室外光线]，[工业色调]，cinematic, industrial, documentary
```

### 家庭场景
```
[年代]中国普通家庭室内，[房间类型]，[家庭活动描述]，[家具陈设]，[温馨光线]，warm tones, intimate, documentary
```

### 学校场景
```
[年代]中国[农村/城市]学校，[教室/操场]，[学生活动]，[年代特征物品]，[明亮色调]，cinematic, educational, nostalgic
```

### 街道场景
```
[年代]中国[城市/小镇]街道，[店铺/行人]，[交通工具]，[时代氛围]，[自然光线]，street photography, documentary, urban China
```

## 镜头类型模板

### 远景/全景 (Wide Shot)
```
[场景描述]全景，广阔的视野，展现整体环境氛围，[光线]，cinematic, wide angle, establishing shot
```

### 中景 (Medium Shot)
```
[人物活动描述]，人物半身可见，展现动作和环境关系，[光线]，cinematic, medium shot
```

### 近景 (Close-up)
```
[主体]近景特写，[细节描述]，聚焦于[情感/物品]，[柔和光线]，cinematic, close-up, emotional
```

### 特写 (Extreme Close-up)
```
[物品/部位]极致特写，[纹理/细节描述]，[光影效果]，cinematic, macro, detailed
```

## 角色描述模板

### 男性角色
```
中国[年龄段]男性，[面部特征]，[身材描述]，穿着[年代服装]，[表情/姿态]
```

年龄段描述:
- 童年(5-12): 圆脸大眼，虎头虎脑
- 少年(13-18): 瘦高少年，眉眼清秀
- 青年(19-35): 年轻男子，面容英俊，精神饱满
- 中年(36-55): 成熟稳重，眼角有皱纹
- 老年(56+): 头发花白，面容慈祥

### 女性角色
```
中国[年龄段]女性，[面部特征]，[身材描述]，穿着[年代服装]，[表情/姿态]
```

年龄段描述:
- 童年(5-12): 扎着小辫，眼睛明亮
- 少女(13-18): 面容清秀，扎两个辫子
- 青年(19-35): 面容姣好，气质温婉
- 中年(36-55): 面容温和，略显操劳
- 老年(56+): 头发花白，面容慈祥

## 光线描述词汇

| 类型 | 英文 | 适用场景 |
|------|------|----------|
| 自然光 | natural lighting | 户外、窗边 |
| 柔和光 | soft lighting | 室内、情感 |
| 金色光 | golden hour | 日出日落 |
| 背光 | backlit | 剪影效果 |
| 暖光 | warm lighting | 家庭、回忆 |
| 冷光 | cold lighting | 冬季、困境 |
| 煤油灯光 | oil lamp lighting | 60-70年代室内 |
| 日光灯 | fluorescent | 工厂、办公室 |

## 技术关键词

### 必加关键词
```
cinematic, documentary style, high detail, professional photography
```

### 可选关键词
- **质感**: film grain, 35mm film, analog photography
- **景深**: shallow depth of field, bokeh
- **角度**: low angle, high angle, eye level
- **风格**: nostalgic, emotional, intimate, epic

## 负面提示词（Negative Prompt）

```
text, watermark, logo, signature, blurry, distorted, deformed, ugly, bad anatomy, extra limbs, modern elements in historical scenes, anachronistic objects, western faces, cartoon, anime, illustration, painting
```

## 示例Prompt

### 1960年代农村冬季
```
1966年中国山东农村冬季全景，大雪覆盖的村庄，低矮的土坯房错落分布，炊烟袅袅升起，灰蒙蒙的天空，写实纪录片风格，电影质感，柔和的冷色调，cinematic, documentary style, aerial view, soft lighting, vintage color grading
```

### 1980年代工厂联谊会
```
1986年中国国营工厂礼堂，联谊晚会现场，简陋的舞台装饰着彩色灯泡，年轻工人们坐在观众席，一位穿着红毛衣的年轻女子在台上唱歌，暖黄色灯光，80年代复古氛围，cinematic, stage lighting, nostalgic, warm tones, documentary
```

### 2020年代现代家庭
```
2024年中国现代城市住宅客厅，阳光透过落地窗洒进来，一对中年夫妻坐在沙发上看相册，墙上挂着全家福，温馨的现代装修风格，自然柔和的光线，温暖的色调，cinematic, contemporary, intimate, family moment, soft natural lighting
```

