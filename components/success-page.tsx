"use client"

import { Check, MessageCircle, Copy, Phone } from "lucide-react"
import { useState } from "react"
import { cn } from "@/lib/utils"
import type { PlanType, Recipient } from "@/lib/types"

interface SuccessPageProps {
  selectedPlan: PlanType
  selectedRecipient: Recipient
}

export function SuccessPage({ selectedPlan, selectedRecipient }: SuccessPageProps) {
  const [copied, setCopied] = useState(false)
  
  // 客服微信号
  const wechatId = "lifestory_service"
  
  const getTargetText = () => {
    switch (selectedRecipient) {
      case "father": return "爸爸"
      case "mother": return "妈妈"
      case "parents": return "爸妈"
      default: return "TA"
    }
  }

  const getPlanName = () => {
    return selectedPlan === "premium" ? "传承版" : "基础版"
  }

  const getPlanPrice = () => {
    return selectedPlan === "premium" ? "668" : "368"
  }

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(wechatId)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (err) {
      // 回退方案
      const textArea = document.createElement("textarea")
      textArea.value = wechatId
      document.body.appendChild(textArea)
      textArea.select()
      document.execCommand("copy")
      document.body.removeChild(textArea)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }
  }

  return (
    <div className="min-h-screen bg-[#0d0d0d] text-white flex flex-col">
      {/* 背景装饰 */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-20 left-1/2 -translate-x-1/2 w-96 h-96 bg-primary/10 rounded-full blur-3xl" />
        <div className="absolute bottom-40 -right-20 w-60 h-60 bg-green-500/10 rounded-full blur-3xl" />
      </div>

      {/* 主要内容 */}
      <div className="relative flex-1 flex flex-col px-6 pt-16 pb-8">
        {/* 成功图标 */}
        <div className="flex justify-center mb-6">
          <div className="w-20 h-20 rounded-full bg-gradient-to-br from-green-500 to-green-600 flex items-center justify-center animate-fade-in">
            <Check className="w-10 h-10 text-white" strokeWidth={3} />
          </div>
        </div>

        {/* 成功标题 */}
        <div className="text-center mb-8 animate-fade-in" style={{ animationDelay: "100ms" }}>
          <h1 className="text-2xl font-bold mb-2">预约成功！</h1>
          <p className="text-gray-400">
            感谢您为{getTargetText()}定制{getPlanName()}礼物
          </p>
        </div>

        {/* 订单信息卡片 */}
        <div className="bg-gradient-to-br from-white/8 to-white/3 rounded-2xl p-5 border border-white/10 mb-6 animate-fade-in" style={{ animationDelay: "200ms" }}>
          <div className="flex items-center justify-between mb-4">
            <span className="text-gray-400">套餐类型</span>
            <span className="font-medium">{getPlanName()}</span>
          </div>
          <div className="flex items-center justify-between mb-4">
            <span className="text-gray-400">送礼对象</span>
            <span className="font-medium">{getTargetText()}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-gray-400">订单金额</span>
            <span className="text-primary font-bold text-lg">¥{getPlanPrice()}</span>
          </div>
        </div>

        {/* 添加客服卡片 - 核心 */}
        <div className="bg-gradient-to-br from-primary/20 via-primary/10 to-transparent rounded-2xl p-5 border border-primary/30 mb-6 animate-fade-in" style={{ animationDelay: "300ms" }}>
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-full bg-green-500 flex items-center justify-center">
              <MessageCircle className="w-6 h-6 text-white" />
            </div>
            <div>
              <h3 className="font-bold text-lg">添加专属客服</h3>
              <p className="text-gray-400 text-sm">完成支付并开始制作</p>
            </div>
          </div>

          {/* 微信号 */}
          <div className="bg-black/30 rounded-xl p-4 mb-4">
            <p className="text-gray-500 text-xs mb-2">客服微信号</p>
            <div className="flex items-center justify-between">
              <span className="text-xl font-mono font-bold text-white">{wechatId}</span>
              <button
                onClick={handleCopy}
                className={cn(
                  "px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2",
                  copied 
                    ? "bg-green-500/20 text-green-400" 
                    : "bg-primary/20 text-primary hover:bg-primary/30"
                )}
              >
                {copied ? (
                  <>
                    <Check className="w-4 h-4" />
                    已复制
                  </>
                ) : (
                  <>
                    <Copy className="w-4 h-4" />
                    复制
                  </>
                )}
              </button>
            </div>
          </div>

          {/* 步骤说明 */}
          <div className="space-y-3">
            <div className="flex items-start gap-3">
              <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                <span className="text-xs font-bold text-primary">1</span>
              </div>
              <p className="text-sm text-gray-300">打开微信，搜索上方微信号</p>
            </div>
            <div className="flex items-start gap-3">
              <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                <span className="text-xs font-bold text-primary">2</span>
              </div>
              <p className="text-sm text-gray-300">添加好友后，发送"人生影像"</p>
            </div>
            <div className="flex items-start gap-3">
              <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                <span className="text-xs font-bold text-primary">3</span>
              </div>
              <p className="text-sm text-gray-300">客服将引导您完成支付和制作流程</p>
            </div>
          </div>
        </div>

        {/* 温馨提示 */}
        <div className="bg-white/5 rounded-xl p-4 border border-white/10 animate-fade-in" style={{ animationDelay: "400ms" }}>
          <p className="text-gray-400 text-xs text-center leading-relaxed">
            💡 添加客服后，我们将在24小时内与您联系，确认{getTargetText()}的访谈时间
          </p>
        </div>

        {/* 底部填充 */}
        <div className="flex-1" />

        {/* 底部联系方式 */}
        <div className="text-center text-gray-600 text-xs mt-6">
          <p className="flex items-center justify-center gap-1">
            <Phone className="w-3 h-3" />
            如有问题请致电：400-XXX-XXXX
          </p>
        </div>
      </div>
    </div>
  )
}

