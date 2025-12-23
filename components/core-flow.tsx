"use client"

import { useState, useRef, memo, useEffect } from "react"
import { cn } from "@/lib/utils"
import { Heart, ChevronRight, Mic, Check, Gift, Film, Music, BookOpen, Square } from "lucide-react"
import type { Recipient, PlanType } from "@/lib/types"

// 送礼对象类型
type GiftTarget = "father" | "mother" | "parents"

// 小影虚拟人头像组件 - 使用视频
const XiaoyingAvatar = memo(function XiaoyingAvatar({ size = 48, showBorder = false }: { size?: number, showBorder?: boolean }) {
  return (
    <div
      className={cn(
        "rounded-full overflow-hidden flex-shrink-0 bg-primary/20",
        showBorder && "ring-2 ring-primary/30 ring-offset-2 ring-offset-[#0d0d0d]"
      )}
      style={{ width: size, height: size }}
    >
      <video
        src="/xiaoying-avatar.mp4"
        autoPlay
        loop
        muted
        playsInline
        className="w-full h-full object-cover"
      />
    </div>
  )
})

interface Chapter {
  id: number
  title: string
  subtitle: string
}

// 固定的8章节内容
const FIXED_CHAPTERS: Chapter[] = [
  { id: 1, title: "童年时光", subtitle: "那些无忧无虑的日子" },
  { id: 2, title: "求学之路", subtitle: "从小学到走向社会" },
  { id: 3, title: "青春年华", subtitle: "意气风发的那些年" },
  { id: 4, title: "初入社会", subtitle: "第一份工作的故事" },
  { id: 5, title: "爱情故事", subtitle: "相识相知到相守" },
  { id: 6, title: "成家立业", subtitle: "组建家庭的岁月" },
  { id: 7, title: "养儿育女", subtitle: "为人父母的点滴" },
  { id: 8, title: "人生感悟", subtitle: "这一生的智慧与期望" },
]

interface CoreFlowProps {
  onComplete: (data: {
    selectedRecipient: Recipient
    selectedPlan: PlanType
  }) => void
}

type FlowStep = 
  | "landing"           // 落地页
  | "gift-intro"        // 礼物介绍 + 选择送礼对象
  | "step1-describe"    // 第一步：录制语音
  | "step1-processing"  // 生产等待页面
  | "step2-interview"   // 第二步：小影访谈
  | "step3-result"      // 第三步：最终收获

export function CoreFlow({ onComplete }: CoreFlowProps) {
  const [currentStep, setCurrentStep] = useState<FlowStep>("landing")
  const [selectedPlan, setSelectedPlan] = useState<PlanType>("premium")
  const [giftTarget, setGiftTarget] = useState<GiftTarget | null>(null)
  const [isRecording, setIsRecording] = useState(false)
  const [recordingTime, setRecordingTime] = useState(0)
  const [processingProgress, setProcessingProgress] = useState(0)
  const [showPaymentDrawer, setShowPaymentDrawer] = useState(false)
  const [countdown, setCountdown] = useState({ hours: 23, minutes: 59, seconds: 59 })

  // 录音相关
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const recordingTimerRef = useRef<NodeJS.Timeout | null>(null)

  // 固定章节
  const chapters = FIXED_CHAPTERS

  const goNext = () => {
    const steps: FlowStep[] = [
      "landing", "gift-intro", "step1-describe", "step1-processing",
      "step2-interview", "step3-result"
    ]
    const currentIndex = steps.indexOf(currentStep)
    if (currentIndex < steps.length - 1) {
      setCurrentStep(steps[currentIndex + 1])
    }
  }

  // 录音计时器
  useEffect(() => {
    if (isRecording) {
      recordingTimerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 1)
      }, 1000)
    } else {
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current)
      }
    }
    return () => {
      if (recordingTimerRef.current) {
        clearInterval(recordingTimerRef.current)
      }
    }
  }, [isRecording])

  // 优惠倒计时
  useEffect(() => {
    if (!showPaymentDrawer) return
    const timer = setInterval(() => {
      setCountdown(prev => {
        if (prev.seconds > 0) {
          return { ...prev, seconds: prev.seconds - 1 }
        } else if (prev.minutes > 0) {
          return { ...prev, minutes: prev.minutes - 1, seconds: 59 }
        } else if (prev.hours > 0) {
          return { hours: prev.hours - 1, minutes: 59, seconds: 59 }
        }
        return prev
      })
    }, 1000)
    return () => clearInterval(timer)
  }, [showPaymentDrawer])

  // 格式化录音时间
  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  }

  // 麦克风权限错误提示
  const [micError, setMicError] = useState(false)

  // 开始录音
  const handleStartRecording = async () => {
    setMicError(false)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : 'audio/mp4'
      })
      
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.start(100)
      setIsRecording(true)
      setRecordingTime(0)
    } catch (error) {
      console.error("无法获取麦克风权限:", error)
      setMicError(true)
    }
  }

  // 停止录音
  const handleStopRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== "inactive") {
      mediaRecorderRef.current.stop()
      mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop())
      
      setTimeout(() => {
        setIsRecording(false)
        setCurrentStep("step1-processing")
        startProcessingAnimation()
      }, 200)
    } else {
      setIsRecording(false)
      setCurrentStep("step1-processing")
      startProcessingAnimation()
    }
  }

  // 模拟生产进度动画
  const startProcessingAnimation = () => {
    setProcessingProgress(0)
    let progress = 0
    const interval = setInterval(() => {
      if (progress < 30) {
        progress += 3
      } else if (progress < 70) {
        progress += 1
      } else if (progress < 95) {
        progress += 2
      } else {
        progress = 100
      }
      
      setProcessingProgress(progress)
      
      if (progress >= 100) {
        clearInterval(interval)
        setTimeout(() => {
          setCurrentStep("step2-interview")
        }, 500)
      }
    }, 80)
  }

  // 获取送礼对象显示文字
  const getTargetText = () => {
    switch (giftTarget) {
      case "father": return "爸爸"
      case "mother": return "妈妈"
      case "parents": return "爸妈"
      default: return "TA"
    }
  }

  const handleComplete = () => {
    const recipient: Recipient = giftTarget === "father" ? "father" : giftTarget === "mother" ? "mother" : "parents"
    onComplete({
      selectedRecipient: recipient,
      selectedPlan,
    })
  }

  return (
    <div className="min-h-screen bg-[#0d0d0d] text-white">
      {/* ==================== 1. 落地页 ==================== */}
      {currentStep === "landing" && (
        <div className="min-h-screen flex flex-col animate-fade-in">
          {/* 顶部导航 */}
          <div className="flex items-center justify-between p-4">
            <span className="text-gray-500 text-sm">礼物介绍</span>
          </div>

          {/* 背景图片 */}
          <div className="flex-1 relative">
            <div 
              className="absolute inset-0 bg-cover bg-center"
              style={{ 
                backgroundImage: "url('/elderly-couple.jpg')",
                filter: "brightness(0.6)"
              }}
            />
            <div className="absolute inset-0 bg-gradient-to-t from-[#0d0d0d] via-[#0d0d0d]/30 to-transparent" />
            
            {/* 内容 */}
            <div className="absolute bottom-0 left-0 right-0 p-6 pb-32">
              <div className="flex items-center gap-2 mb-3">
                <Gift className="w-4 h-4 text-primary" />
                <span className="text-primary text-sm font-medium">送给长辈最好的礼物</span>
              </div>
              <h1 className="text-2xl font-bold mb-2">
                是让他们知道——
              </h1>
              <h2 className="text-3xl font-bold text-primary mb-4">
                我想听你们的故事
              </h2>
              <p className="text-gray-400 text-sm leading-relaxed">
                每个人都渴望被了解、被看见<br />
                尤其是我们最亲近的家人
              </p>
            </div>
          </div>

          {/* 底部按钮 */}
          <div className="fixed bottom-0 left-0 right-0 p-5 bg-gradient-to-t from-[#0d0d0d] via-[#0d0d0d]/95 to-transparent">
            <button
              onClick={goNext}
              className="w-full py-4 rounded-2xl bg-primary text-[#1a1a1a] font-bold text-base flex items-center justify-center gap-2"
            >
              <Heart className="w-5 h-5" />
              我想送他们这份心意
            </button>
          </div>
        </div>
      )}

      {/* ==================== 2. 礼物介绍 + 选择送礼对象 ==================== */}
      {currentStep === "gift-intro" && (
        <div className="min-h-screen flex flex-col animate-slide-in relative overflow-hidden bg-[#0a0a0a]">
          {/* 背景装饰 */}
          <div className="absolute inset-0">
            <div className="absolute top-0 left-0 right-0 h-96 bg-gradient-to-b from-primary/8 via-primary/3 to-transparent" />
            <div className="absolute top-20 -left-20 w-40 h-40 bg-primary/10 rounded-full blur-3xl" />
            <div className="absolute top-40 -right-20 w-60 h-60 bg-rose-500/8 rounded-full blur-3xl" />
          </div>

          {/* 可滚动内容区域 */}
          <div className="relative flex-1 overflow-auto pb-36">
            {/* 第一部分：情感共鸣开场 */}
            <div className="pt-10 pb-6 px-6">
              <div className="text-center">
                <p className="text-gray-500 text-sm mb-4 leading-relaxed">
                  你有多久，没有认真听过<br/>
                  爸妈讲他们年轻时的故事了？
                </p>
                <div className="inline-flex items-center gap-2 px-4 py-2 bg-white/5 rounded-full border border-white/10">
                  <span className="text-primary text-lg">💭</span>
                  <span className="text-gray-400 text-xs">也许，他们一直在等一个倾听者</span>
                </div>
              </div>
            </div>

            {/* 第二部分：礼物价值主张 */}
            <div className="px-6 mb-8">
              <div className="relative bg-gradient-to-br from-white/8 to-white/3 rounded-3xl p-5 border border-white/10 overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-primary/10 rounded-full blur-2xl -translate-y-1/2 translate-x-1/2" />
                
                <div className="relative">
                  <div className="flex items-start gap-4 mb-4">
                    <div className="w-16 h-16 rounded-2xl overflow-hidden ring-2 ring-primary/30 flex-shrink-0 bg-gray-800">
                      <img
                        src="/family-photo.jpg"
                        alt="温馨时刻"
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <div className="flex-1 pt-1">
                      <h2 className="text-lg font-bold mb-1">
                        <span className="text-primary">人生影像</span>
                        <span className="text-white">礼物</span>
                      </h2>
                      <p className="text-gray-400 text-xs leading-relaxed">
                        通过专业访谈，记录TA的人生故事<br/>
                        制作成可永久珍藏的影像纪念
                      </p>
                    </div>
                  </div>

                  {/* 最终交付物 */}
                  <p className="text-gray-500 text-xs mb-3">你将收到这些珍贵礼物：</p>
                  <div className="space-y-2">
                    <div className="flex items-center gap-3 bg-black/30 rounded-xl p-3">
                      <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
                        <Film className="w-5 h-5 text-primary" />
                      </div>
                      <div className="flex-1">
                        <p className="text-sm font-medium">人生纪录片</p>
                        <p className="text-[10px] text-gray-500">8分钟高清影像，老照片+TA的声音</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3 bg-black/30 rounded-xl p-3">
                      <div className="w-10 h-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                        <Music className="w-5 h-5 text-purple-400" />
                      </div>
                      <div className="flex-1">
                        <p className="text-sm font-medium">专属主题曲</p>
                        <p className="text-[10px] text-gray-500">AI原创歌曲，用TA的故事作词</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3 bg-black/30 rounded-xl p-3">
                      <div className="w-10 h-10 rounded-lg bg-amber-500/20 flex items-center justify-center">
                        <BookOpen className="w-5 h-5 text-amber-400" />
                      </div>
                      <div className="flex-1">
                        <p className="text-sm font-medium">人生回忆录</p>
                        <p className="text-[10px] text-gray-500">访谈精华整理，可印制实体书</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* 第三部分：选择送礼对象 */}
            <div className="px-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="flex-1 h-px bg-gradient-to-r from-transparent to-white/10" />
                <p className="text-white text-sm font-medium">这份礼物，想送给</p>
                <div className="flex-1 h-px bg-gradient-to-l from-transparent to-white/10" />
              </div>
              
              {/* 选择按钮 */}
              <div className="flex gap-3 mb-4">
                <button
                  onClick={() => setGiftTarget("father")}
                  className={`flex-1 py-4 rounded-2xl border-2 transition-all flex flex-col items-center gap-2 ${
                    giftTarget === "father" 
                      ? "bg-blue-500/20 border-blue-500 shadow-lg shadow-blue-500/20" 
                      : "bg-white/5 border-white/10 hover:border-white/20"
                  }`}
                >
                  <span className="text-3xl">👨</span>
                  <span className={`text-sm font-bold ${giftTarget === "father" ? "text-blue-400" : "text-white"}`}>
                    爸爸
                  </span>
                </button>

                <button
                  onClick={() => setGiftTarget("mother")}
                  className={`flex-1 py-4 rounded-2xl border-2 transition-all flex flex-col items-center gap-2 ${
                    giftTarget === "mother" 
                      ? "bg-rose-500/20 border-rose-500 shadow-lg shadow-rose-500/20" 
                      : "bg-white/5 border-white/10 hover:border-white/20"
                  }`}
                >
                  <span className="text-3xl">👩</span>
                  <span className={`text-sm font-bold ${giftTarget === "mother" ? "text-rose-400" : "text-white"}`}>
                    妈妈
                  </span>
                </button>

                <button
                  onClick={() => setGiftTarget("parents")}
                  className={`flex-1 py-4 rounded-2xl border-2 transition-all flex flex-col items-center gap-2 ${
                    giftTarget === "parents" 
                      ? "bg-amber-500/20 border-amber-500 shadow-lg shadow-amber-500/20" 
                      : "bg-white/5 border-white/10 hover:border-white/20"
                  }`}
                >
                  <span className="text-3xl">👨‍👩‍👧</span>
                  <span className={`text-sm font-bold ${giftTarget === "parents" ? "text-amber-400" : "text-white"}`}>
                    爸妈
                  </span>
                </button>
              </div>

              {/* 选中后的情感文案 */}
              <div className={`text-center py-3 px-4 rounded-xl border transition-all ${
                giftTarget 
                  ? "bg-primary/10 border-primary/20" 
                  : "bg-transparent border-transparent"
              }`}>
                <p className={`text-sm transition-opacity ${giftTarget ? "text-primary opacity-100" : "opacity-0"}`}>
                  {giftTarget === "father" && "让爸爸的故事，被你听见、被世界记住 💛"}
                  {giftTarget === "mother" && "让妈妈的故事，被你听见、被世界记住 💛"}
                  {giftTarget === "parents" && "让他们的故事，被你听见、被世界记住 💛"}
                  {!giftTarget && "选择送礼对象"}
                </p>
              </div>
            </div>

            {/* 底部信任背书 */}
            <div className="px-6 mt-4">
              <div className="flex items-center justify-center gap-4 text-gray-600 text-xs">
                <span className="flex items-center gap-1">
                  <Check className="w-3 h-3" /> 专业访谈师
                </span>
                <span className="flex items-center gap-1">
                  <Check className="w-3 h-3" /> 隐私保护
                </span>
                <span className="flex items-center gap-1">
                  <Check className="w-3 h-3" /> 永久保存
                </span>
              </div>
            </div>
          </div>

          {/* 底部按钮 */}
          <div className="fixed bottom-0 left-0 right-0 p-5 bg-gradient-to-t from-[#0a0a0a] via-[#0a0a0a]/98 to-transparent">
            <button
              onClick={goNext}
              disabled={!giftTarget}
              className={`w-full py-4 rounded-2xl font-bold text-base flex items-center justify-center gap-2 transition-all ${
                giftTarget 
                  ? "bg-gradient-to-r from-primary to-amber-500 text-[#0a0a0a] shadow-lg shadow-primary/30" 
                  : "bg-gray-800/80 text-gray-500 cursor-not-allowed"
              }`}
            >
              {giftTarget ? (
                <>
                  为{giftTarget === "father" ? "爸爸" : giftTarget === "mother" ? "妈妈" : "他们"}开始制作
                  <ChevronRight className="w-5 h-5" />
                </>
              ) : (
                "请先选择送礼对象"
              )}
            </button>
            {!giftTarget && (
              <p className="text-center text-gray-600 text-xs mt-2">
                选择后即可开始制作专属礼物
              </p>
            )}
          </div>
        </div>
      )}

      {/* ==================== 3. 第一步：录制心声 ==================== */}
      {currentStep === "step1-describe" && (
        <div className="min-h-screen flex flex-col animate-slide-in bg-[#0a0a0a]">
          <div className="absolute inset-0">
            <div className="absolute top-20 left-1/2 -translate-x-1/2 w-80 h-80 bg-primary/8 rounded-full blur-3xl" />
          </div>

          <div className="relative flex-1 overflow-auto pb-36">
            <div className="pt-10 pb-6 px-6 text-center">
              <div className="flex justify-center mb-4">
                <XiaoyingAvatar size={72} showBorder />
              </div>
              
              <h1 className="text-xl font-bold mb-2">说说{getTargetText()}在你心中的样子</h1>
              <p className="text-gray-500 text-sm">小影会根据你的描述，定制专属访谈内容</p>
            </div>

            <div className="px-6">
              {isRecording ? (
                <div className="flex flex-col items-center">
                  <div className="w-36 h-36 rounded-full bg-red-500/10 flex items-center justify-center mb-6 relative">
                    <div className="absolute inset-0 rounded-full bg-red-500/20 animate-ping" />
                    <div className="w-28 h-28 rounded-full bg-red-500/30 flex items-center justify-center">
                      <div className="w-10 h-10 rounded-full bg-red-500 animate-pulse" />
                    </div>
                  </div>
                  <span className="text-5xl font-mono text-white mb-3">{formatTime(recordingTime)}</span>
                  <p className="text-red-400 text-sm mb-4">正在录音中...</p>
                  <div className="bg-white/5 rounded-xl p-4 border border-white/10 w-full max-w-sm">
                    <p className="text-gray-400 text-xs text-center">
                      说说{getTargetText()}的性格、经历、你们之间的故事...
                    </p>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center">
                  {micError && (
                    <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-4 w-full max-w-sm mb-6">
                      <p className="text-red-400 text-sm text-center mb-1">⚠️ 无法访问麦克风</p>
                      <p className="text-gray-500 text-xs text-center">请在浏览器设置中允许麦克风权限</p>
                    </div>
                  )}
                  
                  <div className="bg-gradient-to-br from-white/8 to-white/3 rounded-2xl p-5 border border-white/10 w-full max-w-sm mb-6">
                    <div className="flex items-center gap-3 mb-4">
                      <div className="w-12 h-12 rounded-full bg-primary/20 flex items-center justify-center">
                        <Mic className="w-6 h-6 text-primary" />
                      </div>
                      <div>
                        <p className="font-medium text-sm">语音描述</p>
                        <p className="text-gray-500 text-xs">让小影更了解{getTargetText()}</p>
                      </div>
                    </div>
                    <div className="bg-black/30 rounded-xl p-4">
                      <p className="text-gray-500 text-xs mb-2">💡 比如你可以这样说：</p>
                      <p className="text-gray-300 text-sm leading-relaxed italic">
                        "我{getTargetText()}是一个很温暖的人，年轻时很能干，喜欢讲以前的故事..."
                      </p>
                    </div>
                  </div>

                  <div className="grid grid-cols-3 gap-2 w-full max-w-sm">
                    {[
                      { icon: "💝", label: "性格特点" },
                      { icon: "📖", label: "人生经历" },
                      { icon: "🏠", label: "家庭故事" },
                    ].map((item, idx) => (
                      <div key={idx} className="text-center py-3 bg-white/5 rounded-xl border border-white/10">
                        <span className="text-lg">{item.icon}</span>
                        <p className="text-[10px] text-gray-500 mt-1">{item.label}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="fixed bottom-0 left-0 right-0 p-5 bg-gradient-to-t from-[#0a0a0a] via-[#0a0a0a] to-transparent">
            {isRecording ? (
              <button
                onClick={handleStopRecording}
                className="w-full py-4 rounded-2xl bg-red-500 text-white font-bold text-base flex items-center justify-center gap-2"
              >
                <Square className="w-5 h-5" />
                停止录音
              </button>
            ) : (
              <div className="space-y-3">
                <button
                  onClick={handleStartRecording}
                  className="w-full py-4 rounded-2xl bg-primary text-[#0a0a0a] font-bold text-base flex items-center justify-center gap-2"
                >
                  <Mic className="w-5 h-5" />
                  开始录音
                </button>
                <button
                  onClick={() => {
                    setCurrentStep("step1-processing")
                    startProcessingAnimation()
                  }}
                  className="w-full py-3 text-gray-500 text-sm"
                >
                  跳过，使用默认方案
                </button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ==================== 3.5 生产等待页面 ==================== */}
      {currentStep === "step1-processing" && (
        <div className="min-h-screen flex flex-col animate-fade-in relative overflow-hidden bg-[#0d0d0d]">
          <div className="absolute inset-0">
            <div className="absolute top-0 left-1/2 -translate-x-1/2 w-96 h-96 bg-primary/10 rounded-full blur-3xl" />
          </div>

          <div className="relative flex-1 flex flex-col items-center justify-center px-6">
            <div className="relative mb-8">
              <XiaoyingAvatar size={100} showBorder />
              <div className="absolute -inset-3 rounded-full border-2 border-primary/30 border-t-primary animate-spin" style={{ animationDuration: '2s' }} />
            </div>

            <div className="text-center mb-8">
              <h1 className="text-xl font-bold mb-2">小影正在为{getTargetText()}准备访谈方案</h1>
              <p className="text-gray-500 text-sm">根据你的描述，定制专属章节内容...</p>
            </div>

            <div className="w-full max-w-xs mb-8">
              <div className="h-1.5 bg-gray-800 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-gradient-to-r from-primary to-primary/70 rounded-full transition-all duration-100 ease-out"
                  style={{ width: `${processingProgress}%` }}
                />
              </div>
              <div className="flex justify-between mt-2">
                <span className="text-gray-600 text-xs">准备中</span>
                <span className="text-primary text-xs">{processingProgress}%</span>
              </div>
            </div>

            <div className="bg-white/5 rounded-2xl p-5 w-full max-w-xs border border-white/10">
              <div className="space-y-4">
                <div className={cn(
                  "flex items-center gap-3 transition-all",
                  processingProgress >= 30 ? "text-white" : "text-gray-600"
                )}>
                  <div className={cn(
                    "w-6 h-6 rounded-full flex items-center justify-center",
                    processingProgress >= 30 ? "bg-primary/20" : "bg-gray-800"
                  )}>
                    {processingProgress >= 30 ? <Check className="w-3 h-3 text-primary" /> : <span className="text-xs">1</span>}
                  </div>
                  <span className="text-sm">分析你的描述</span>
                </div>
                <div className={cn(
                  "flex items-center gap-3 transition-all",
                  processingProgress >= 60 ? "text-white" : "text-gray-600"
                )}>
                  <div className={cn(
                    "w-6 h-6 rounded-full flex items-center justify-center",
                    processingProgress >= 60 ? "bg-primary/20" : "bg-gray-800"
                  )}>
                    {processingProgress >= 60 ? <Check className="w-3 h-3 text-primary" /> : <span className="text-xs">2</span>}
                  </div>
                  <span className="text-sm">匹配访谈章节</span>
                </div>
                <div className={cn(
                  "flex items-center gap-3 transition-all",
                  processingProgress >= 90 ? "text-white" : "text-gray-600"
                )}>
                  <div className={cn(
                    "w-6 h-6 rounded-full flex items-center justify-center",
                    processingProgress >= 90 ? "bg-primary/20" : "bg-gray-800"
                  )}>
                    {processingProgress >= 90 ? <Check className="w-3 h-3 text-primary" /> : <span className="text-xs">3</span>}
                  </div>
                  <span className="text-sm">生成专属方案</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ==================== 4. 第二步：小影访谈 ==================== */}
      {currentStep === "step2-interview" && (
        <div className="min-h-screen flex flex-col animate-slide-in bg-[#0a0a0a]">
          <div className="absolute inset-0">
            <div className="absolute top-20 left-1/2 -translate-x-1/2 w-80 h-80 bg-blue-500/8 rounded-full blur-3xl" />
          </div>

          <div className="relative flex-1 overflow-auto pb-36">
            <div className="pt-10 pb-4 px-6 text-center">
              <div className="flex justify-center mb-4">
                <XiaoyingAvatar size={72} showBorder />
              </div>
              
              <h1 className="text-xl font-bold mb-1">小影将和{getTargetText()}电话访谈</h1>
              <p className="text-primary text-sm mb-1">专业 · 温暖 · 耐心</p>
              <p className="text-gray-500 text-sm">一次20-30分钟的深度对话</p>
            </div>

            <div className="px-6 mb-5">
              <div className="flex items-center gap-2 mb-3">
                <span className="text-sm font-medium">📖 访谈将围绕8个人生章节</span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {chapters.map((chapter, idx) => (
                  <div
                    key={chapter.id}
                    className="bg-gradient-to-br from-white/8 to-white/3 rounded-xl p-3 border border-white/10 animate-fade-in"
                    style={{ animationDelay: `${idx * 40}ms` }}
                  >
                    <div className="flex items-center gap-2">
                      <span className="w-6 h-6 rounded-full bg-primary/20 text-primary text-xs flex items-center justify-center font-bold">
                        {chapter.id}
                      </span>
                      <span className="font-medium text-sm">{chapter.title}</span>
                    </div>
                    <p className="text-gray-500 text-xs mt-1 pl-8">{chapter.subtitle}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="px-6">
              <div className="flex items-center gap-2 mb-3">
                <span className="text-sm font-medium">✨ 访谈服务亮点</span>
              </div>
              <div className="space-y-2">
                <div className="bg-gradient-to-br from-white/8 to-white/3 rounded-xl p-3 border border-white/10 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-blue-500/20 flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">📞</span>
                  </div>
                  <div>
                    <p className="font-medium text-sm">一次深度电话访谈</p>
                    <p className="text-gray-500 text-xs">20-30分钟，完整录音永久保存</p>
                  </div>
                </div>
                <div className="bg-gradient-to-br from-white/8 to-white/3 rounded-xl p-3 border border-white/10 flex items-center gap-3">
                  <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0">
                    <span className="text-lg">🤗</span>
                  </div>
                  <div>
                    <p className="font-medium text-sm">专业引导，耐心倾听</p>
                    <p className="text-gray-500 text-xs">让{getTargetText()}感受被重视的温暖</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="px-6 mt-4">
              <div className="bg-white/5 rounded-xl p-3 border border-white/10">
                <p className="text-gray-400 text-xs text-center leading-relaxed">
                  💡 小影会根据{getTargetText()}的回答自然引导，让TA舒适地分享人生故事
                </p>
              </div>
            </div>
          </div>

          <div className="fixed bottom-0 left-0 right-0 p-5 bg-gradient-to-t from-[#0a0a0a] via-[#0a0a0a] to-transparent">
            <button
              onClick={goNext}
              className="w-full py-4 rounded-2xl bg-primary text-[#0a0a0a] font-bold text-base"
            >
              了解最终收获
            </button>
          </div>
        </div>
      )}

      {/* ==================== 5. 第三步：最终收获 ==================== */}
      {currentStep === "step3-result" && (
        <div className="min-h-screen flex flex-col animate-slide-in bg-[#0a0a0a]">
          <div className="absolute inset-0">
            <div className="absolute top-20 left-1/2 -translate-x-1/2 w-80 h-80 bg-amber-500/8 rounded-full blur-3xl" />
          </div>

          <div className="relative flex-1 overflow-auto pb-36">
            <div className="pt-10 pb-4 px-6 text-center">
              <div className="flex justify-center mb-4">
                <XiaoyingAvatar size={72} showBorder />
              </div>
              
              <h1 className="text-xl font-bold mb-1">为{getTargetText()}制作的礼物</h1>
              <p className="text-primary text-sm mb-1">三份珍贵的人生纪念</p>
              <p className="text-gray-500 text-sm">可永久保存、传承给后代</p>
            </div>

            {/* 案例展示 */}
            <div className="px-6 mb-5">
              <div className="bg-gradient-to-br from-white/8 to-white/3 rounded-2xl p-4 border border-white/10 animate-fade-in">
                <div className="flex items-center gap-2 mb-3">
                  <Film className="w-5 h-5 text-primary" />
                  <span className="font-bold">人生纪录片</span>
                </div>
                <p className="text-gray-500 text-xs mb-3">老照片+TA的声音，合成专属影像</p>
                
                <div className="flex flex-wrap gap-1.5 mb-4">
                  <span className="px-2 py-1 bg-primary/10 border border-primary/20 rounded text-xs text-primary">家人的专属电影</span>
                  <span className="px-2 py-1 bg-primary/10 border border-primary/20 rounded text-xs text-primary">TA的声音讲述</span>
                  <span className="px-2 py-1 bg-primary/10 border border-primary/20 rounded text-xs text-primary">老照片动起来</span>
                </div>
                
                <div className="relative rounded-xl overflow-hidden bg-black/30 mb-3">
                  <div className="aspect-video flex items-center justify-center">
                    <div className="text-center">
                      <Film className="w-10 h-10 text-primary/50 mx-auto mb-2" />
                      <p className="text-white font-medium text-sm">家庭聚会·温馨时刻</p>
                    </div>
                  </div>
                  <div className="absolute inset-0 flex items-center justify-center">
                    <div className="w-12 h-12 rounded-full bg-white/20 backdrop-blur flex items-center justify-center">
                      <div className="w-0 h-0 border-t-[8px] border-t-transparent border-l-[12px] border-l-white border-b-[8px] border-b-transparent ml-1" />
                    </div>
                  </div>
                </div>
                
                <p className="text-gray-500 text-xs text-center">
                  录音 → 老照片 → 专业影像合成
                </p>
              </div>
            </div>

            {/* 其他礼物 */}
            <div className="px-6">
              <div className="space-y-3">
                <div className="bg-gradient-to-br from-white/8 to-white/3 rounded-2xl p-4 border border-white/10 animate-fade-in">
                  <div className="flex items-center gap-4">
                    <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-purple-500/30 to-purple-500/10 flex items-center justify-center flex-shrink-0">
                      <Music className="w-7 h-7 text-purple-400" />
                    </div>
                    <div className="flex-1">
                      <p className="font-bold mb-1">专属主题曲</p>
                      <p className="text-gray-500 text-xs mb-2">AI原创歌曲，用TA的故事作词</p>
                      <div className="flex gap-1.5">
                        <span className="px-2 py-0.5 bg-purple-500/10 rounded text-xs text-purple-400">原创</span>
                        <span className="px-2 py-0.5 bg-purple-500/10 rounded text-xs text-purple-400">可下载</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="bg-gradient-to-br from-white/8 to-white/3 rounded-2xl p-4 border border-white/10 animate-fade-in" style={{ animationDelay: '50ms' }}>
                  <div className="flex items-center gap-4">
                    <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-amber-500/30 to-amber-500/10 flex items-center justify-center flex-shrink-0">
                      <BookOpen className="w-7 h-7 text-amber-400" />
                    </div>
                    <div className="flex-1">
                      <p className="font-bold mb-1">人生回忆录</p>
                      <p className="text-gray-500 text-xs mb-2">访谈精华整理成册，可印制实体书</p>
                      <div className="flex gap-1.5">
                        <span className="px-2 py-0.5 bg-amber-500/10 rounded text-xs text-amber-400">电子版</span>
                        <span className="px-2 py-0.5 bg-amber-500/10 rounded text-xs text-amber-400">实体书</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="mt-5 bg-white/5 rounded-xl p-3 border border-white/10">
                <p className="text-gray-400 text-xs text-center leading-relaxed">
                  🎁 这将是一份可以传承的家族记忆，让{getTargetText()}的故事永远流传
                </p>
              </div>
            </div>
          </div>

          {/* 底部按钮 */}
          <div className="fixed bottom-0 left-0 right-0 p-5 bg-gradient-to-t from-[#0a0a0a] via-[#0a0a0a] to-transparent">
            <button
              onClick={() => setShowPaymentDrawer(true)}
              className="w-full py-4 rounded-2xl bg-primary text-[#0a0a0a] font-bold text-base flex items-center justify-center gap-2"
            >
              <Gift className="w-5 h-5" />
              立刻为{getTargetText()}定制这份礼物！
            </button>
          </div>

          {/* 支付抽屉 */}
          {showPaymentDrawer && (
            <div className="fixed inset-0 z-50">
              <div 
                className="absolute inset-0 bg-black/70 backdrop-blur-sm animate-fade-in"
                onClick={() => setShowPaymentDrawer(false)}
              />
              
              <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-b from-[#1a1a1a] to-[#0f0f0f] rounded-t-[28px] animate-slide-up max-h-[80vh] overflow-auto">
                <div className="sticky top-0 bg-gradient-to-b from-[#1a1a1a] to-transparent pt-3 pb-4 px-5">
                  <div className="flex justify-center mb-3">
                    <div className="w-12 h-1 bg-white/20 rounded-full" />
                  </div>
                  <div className="text-center">
                    <p className="text-white/60 text-sm">为{getTargetText()}选择</p>
                    <h2 className="text-xl font-bold text-white">一份珍贵的人生礼物</h2>
                  </div>
                </div>

                <div className="px-4 pb-4 space-y-3">
                  {/* 传承版 */}
                  <button
                    onClick={() => setSelectedPlan("premium")}
                    className={cn(
                      "w-full text-left rounded-2xl transition-all relative overflow-hidden",
                      selectedPlan === "premium"
                        ? "bg-gradient-to-br from-primary/20 via-primary/10 to-transparent ring-2 ring-primary"
                        : "bg-white/5 ring-1 ring-white/10"
                    )}
                  >
                    <div className="flex items-center justify-between px-4 py-2 bg-gradient-to-r from-primary/30 to-amber-500/20">
                      <div className="flex items-center gap-2">
                        <span className="text-primary text-xs font-bold">✨ 推荐</span>
                        <span className="text-white/60 text-xs">|</span>
                        <span className="text-amber-400 text-xs">🎫 ¥1000优惠券已领取</span>
                      </div>
                      <div className="flex items-center gap-1 text-xs">
                        <span className="text-white/40">剩</span>
                        <span className="text-red-400 font-mono font-medium">
                          1天 {String(countdown.hours).padStart(2, '0')}:{String(countdown.minutes).padStart(2, '0')}:{String(countdown.seconds).padStart(2, '0')}
                        </span>
                      </div>
                    </div>
                    
                    <div className="p-4">
                      <div className="flex items-center justify-between mb-3">
                        <div className="flex items-center gap-3">
                          <div className={cn(
                            "w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0",
                            selectedPlan === "premium" ? "border-primary bg-primary" : "border-white/30"
                          )}>
                            {selectedPlan === "premium" && <Check className="w-3 h-3 text-[#0a0a0a]" />}
                          </div>
                          <span className="font-bold text-lg text-white">传承版</span>
                        </div>
                        <div className="text-right">
                          <span className="text-white/40 text-sm line-through mr-2">¥1668</span>
                          <span className="text-primary text-2xl font-bold">¥668</span>
                        </div>
                      </div>
                      
                      <div className="grid grid-cols-2 gap-x-3 gap-y-2 text-sm">
                        <div className="flex items-center gap-1.5">
                          <span className="text-primary text-xs">●</span>
                          <span className="text-white/80">8分钟人生影像</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <span className="text-primary text-xs">●</span>
                          <span className="text-white/80">深度访谈30min</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <span className="text-primary text-xs">●</span>
                          <span className="text-white/80">专属主题曲</span>
                        </div>
                        <div className="flex items-center gap-1.5">
                          <span className="text-amber-400 text-xs">★</span>
                          <span className="text-amber-400">精装传记书</span>
                        </div>
                        <div className="flex items-center gap-1.5 col-span-2">
                          <span className="text-purple-400 text-xs">★</span>
                          <span className="text-purple-400">声纹永久存储（支持传记书扫码听）</span>
                        </div>
                      </div>
                    </div>
                  </button>

                  {/* 基础版 */}
                  <button
                    onClick={() => setSelectedPlan("basic")}
                    className={cn(
                      "w-full text-left p-4 rounded-2xl transition-all",
                      selectedPlan === "basic"
                        ? "bg-white/10 ring-2 ring-primary"
                        : "bg-white/5 ring-1 ring-white/10"
                    )}
                  >
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className={cn(
                          "w-5 h-5 rounded-full border-2 flex items-center justify-center flex-shrink-0",
                          selectedPlan === "basic" ? "border-primary bg-primary" : "border-white/30"
                        )}>
                          {selectedPlan === "basic" && <Check className="w-3 h-3 text-[#0a0a0a]" />}
                        </div>
                        <span className="font-bold text-lg text-white">基础版</span>
                        <span className="px-2 py-0.5 bg-green-500/20 text-green-400 text-xs rounded-full">6.3折</span>
                      </div>
                      <div className="text-right">
                        <span className="text-white/40 text-sm line-through mr-2">¥999</span>
                        <span className="text-primary text-2xl font-bold">¥368</span>
                      </div>
                    </div>
                    
                    <div className="flex flex-wrap gap-x-4 gap-y-1.5 text-sm text-white/60">
                      <span>● 3分钟人生影像</span>
                      <span>● 深度访谈30min</span>
                      <span>● 专属主题曲</span>
                    </div>
                  </button>
                </div>

                <div className="sticky bottom-0 p-4 pt-3 pb-8 bg-gradient-to-t from-[#0f0f0f] via-[#0f0f0f] to-transparent">
                  <button
                    onClick={() => {
                      setShowPaymentDrawer(false)
                      handleComplete()
                    }}
                    className="w-full py-4 rounded-2xl bg-gradient-to-r from-primary to-amber-500 text-[#0a0a0a] font-bold text-base shadow-lg shadow-primary/30"
                  >
                    {selectedPlan === "premium" ? "¥668 开启传承之旅" : "¥368 开始制作"}
                  </button>
                  <div className="flex items-center justify-center gap-4 mt-3 text-white/40 text-xs">
                    <span>🔒 隐私保护</span>
                    <span>📞 专业访谈</span>
                    <span>💝 永久保存</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

