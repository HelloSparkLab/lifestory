export type Recipient = "father" | "mother" | "parents"

export type PlanType = "basic" | "premium"

export interface OnboardingResult {
  selectedRecipient: Recipient
  selectedPlan: PlanType
  voiceDescription?: string
  audioBlob?: Blob
}

