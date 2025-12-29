#!/usr/bin/env python3
"""
人生传记生成系统 - 成本估算
计算使用真实AI API生成传记的费用
"""

# ========================================
# 🔴 重要说明
# ========================================
"""
当前系统的内容生成情况：

❌ 目前生成的内容 **不是** 真实调用 Coze API 生成的
✅ 目前使用的是 Python 代码中的模拟内容/模板

原因：
1. Coze Bot 需要在网页端手动发布到 "Agent as API" 通道
2. 目前 Bot 已创建但未发布，所以 API 调用会失败
3. 系统自动降级使用了 llm_service.py 中的模拟内容

AI 返回的格式：
- 纯 Markdown 格式文本
- 无复杂样式，仅基本标题、段落、对话标记
- 系统在 HTML 模板中将 Markdown 转换为精美样式
"""

# ========================================
# Coze / 豆包模型定价（2024年12月）
# ========================================

# 豆包大模型定价（火山引擎）
# 参考：https://www.volcengine.com/docs/82379/1099320
DOUBAO_PRICING = {
    # 模型名称: (输入价格/千token, 输出价格/千token)
    "doubao-pro-4k": (0.0008, 0.002),      # 4k上下文
    "doubao-pro-32k": (0.0008, 0.002),     # 32k上下文
    "doubao-pro-128k": (0.005, 0.009),     # 128k上下文
    "doubao-lite-4k": (0.0003, 0.0006),    # 轻量版4k
    "doubao-lite-32k": (0.0003, 0.0006),   # 轻量版32k
    "doubao-lite-128k": (0.0008, 0.001),   # 轻量版128k
}

# Coze API 定价（扣子平台）
# 参考：https://www.coze.cn/open/docs/developer_guides/billing
COZE_PRICING = {
    # 免费额度
    "free_daily_messages": 100,   # 每日免费消息数
    
    # Premium 订阅
    "premium_monthly": 9,         # 美元/月
    "premium_daily_messages": 500,
    
    # Premium Plus 订阅
    "premium_plus_monthly": 39,   # 美元/月
    "premium_plus_daily_messages": 2000,
    
    # API 按量计费（超出订阅额度后）
    "api_per_1k_tokens": 0.002,   # 美元/千token（估算）
}


# ========================================
# 传记生成成本估算
# ========================================

def estimate_cost():
    """估算生成完整传记的成本"""
    
    print("=" * 60)
    print("📊 人生传记生成成本估算")
    print("=" * 60)
    
    # 传记参数
    total_chapters = 8
    sections_per_chapter = 10
    words_per_section = 5500  # 每节目标字数
    
    total_sections = total_chapters * sections_per_chapter
    total_words = total_sections * words_per_section
    
    print(f"\n📚 传记规模:")
    print(f"   - 总章节: {total_chapters} 章")
    print(f"   - 每章子节: {sections_per_chapter} 节")
    print(f"   - 总子节数: {total_sections} 节")
    print(f"   - 每节字数: {words_per_section} 字")
    print(f"   - 总字数目标: {total_words:,} 字 (约{total_words/10000:.1f}万字)")
    
    # Token 估算
    # 中文约 1.5 个字符 = 1 个 token（实际取决于分词器）
    # 保守估计：1 个中文字 ≈ 0.7 token
    chars_to_tokens = 0.7
    
    # 输入 token（提示词）
    prompt_tokens_per_section = 2000  # 每节提示词约2000 token
    total_input_tokens = total_sections * prompt_tokens_per_section
    
    # 输出 token（生成的内容）
    output_tokens_per_section = int(words_per_section * chars_to_tokens)
    total_output_tokens = total_sections * output_tokens_per_section
    
    print(f"\n🔢 Token 估算:")
    print(f"   - 每节输入 token: ~{prompt_tokens_per_section:,}")
    print(f"   - 每节输出 token: ~{output_tokens_per_section:,}")
    print(f"   - 总输入 token: ~{total_input_tokens:,}")
    print(f"   - 总输出 token: ~{total_output_tokens:,}")
    print(f"   - 总 token: ~{total_input_tokens + total_output_tokens:,}")
    
    # 使用豆包模型计算成本
    print(f"\n💰 成本估算（豆包模型）:")
    print("-" * 50)
    
    for model_name, (input_price, output_price) in DOUBAO_PRICING.items():
        input_cost = (total_input_tokens / 1000) * input_price
        output_cost = (total_output_tokens / 1000) * output_price
        total_cost = input_cost + output_cost
        
        # 转换为人民币（假设汇率 1 USD = 7.2 CNY）
        total_cost_cny = total_cost * 7.2
        
        print(f"   {model_name}:")
        print(f"      输入: ¥{input_cost * 7.2:.2f}")
        print(f"      输出: ¥{output_cost * 7.2:.2f}")
        print(f"      总计: ¥{total_cost_cny:.2f} (${total_cost:.2f})")
        print()
    
    # 单节成本
    print(f"\n📝 单节成本估算（使用 doubao-pro-32k）:")
    model = "doubao-pro-32k"
    input_price, output_price = DOUBAO_PRICING[model]
    
    section_input_cost = (prompt_tokens_per_section / 1000) * input_price * 7.2
    section_output_cost = (output_tokens_per_section / 1000) * output_price * 7.2
    section_total_cost = section_input_cost + section_output_cost
    
    print(f"   - 输入成本: ¥{section_input_cost:.4f}")
    print(f"   - 输出成本: ¥{section_output_cost:.4f}")
    print(f"   - 单节总成本: ¥{section_total_cost:.4f}")
    print(f"   - 约等于: ¥{section_total_cost:.2f}/节")
    
    # Coze 订阅方案对比
    print(f"\n📦 Coze 订阅方案对比:")
    print("-" * 50)
    
    messages_needed = total_sections  # 至少需要80条消息
    
    print(f"   需要的消息数: {messages_needed} 条")
    print()
    print(f"   免费版:")
    print(f"      每日额度: {COZE_PRICING['free_daily_messages']} 条")
    print(f"      需要天数: {messages_needed // COZE_PRICING['free_daily_messages'] + 1} 天")
    print(f"      费用: ¥0")
    print()
    print(f"   Premium (¥{COZE_PRICING['premium_monthly'] * 7.2:.0f}/月):")
    print(f"      每日额度: {COZE_PRICING['premium_daily_messages']} 条")
    print(f"      需要天数: 1 天")
    print()
    print(f"   Premium Plus (¥{COZE_PRICING['premium_plus_monthly'] * 7.2:.0f}/月):")
    print(f"      每日额度: {COZE_PRICING['premium_plus_daily_messages']} 条")
    print(f"      需要天数: 1 天")
    
    # 总结
    print(f"\n" + "=" * 60)
    print(f"📊 总结")
    print("=" * 60)
    print(f"""
   🎯 生成完整50万字传记（8章80节）的费用估算:
   
   方案1: 按量付费（豆包 doubao-pro-32k）
          总成本: ¥{(total_input_tokens/1000*input_price + total_output_tokens/1000*output_price)*7.2:.2f}
          
   方案2: Coze 免费版
          需要 1 天（每日100条免费消息足够）
          总成本: ¥0（推荐！）
          
   方案3: Coze Premium 订阅
          月费: ¥65/月
          
   💡 建议: 使用 Coze 免费版即可完成整本传记生成！
""")


if __name__ == "__main__":
    estimate_cost()

