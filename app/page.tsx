"use client"

import { useState } from "react"
import { CoreFlow } from "@/components/core-flow"
import { SuccessPage } from "@/components/success-page"
import type { PlanType, Recipient } from "@/lib/types"

type ViewState = "core-flow" | "success"

export default function Home() {
  const [currentView, setCurrentView] = useState<ViewState>("core-flow")
  const [selectedPlan, setSelectedPlan] = useState<PlanType>("premium")
  const [selectedRecipient, setSelectedRecipient] = useState<Recipient>("father")

  const handleCoreFlowComplete = (data: {
    selectedRecipient: Recipient
    selectedPlan: PlanType
  }) => {
    setSelectedPlan(data.selectedPlan)
    setSelectedRecipient(data.selectedRecipient)
    setCurrentView("success")
  }

  return (
    <main className="min-h-screen">
      {currentView === "core-flow" && (
        <CoreFlow onComplete={handleCoreFlowComplete} />
      )}

      {currentView === "success" && (
        <SuccessPage 
          selectedPlan={selectedPlan}
          selectedRecipient={selectedRecipient}
        />
      )}
    </main>
  )
}

