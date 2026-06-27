import { create } from 'zustand'

interface TryOnState {
  userImageUrl: string | null
  userImageFile: File | null
  sessionId: string | null
  selectedGarment: Garment | null
  jobId: string | null
  resultImageUrl: string | null
  animationUrl: string | null
  qualityScore: QualityScore | null
  isProcessing: boolean

  setUserImage: (file: File, url: string) => void
  setSession: (sessionId: string) => void
  selectGarment: (garment: Garment) => void
  setJob: (jobId: string) => void
  setResult: (resultUrl: string, animUrl?: string) => void
  setQualityScore: (score: QualityScore) => void
  reset: () => void
}

interface Garment {
  id: string
  name: string
  brand: string
  imageUrl: string
  category: string
  price: number
}

interface QualityScore {
  overall: number
  lighting: number
  pose: number
  bodyVisibility: number
  focus: number
  passed: boolean
}

export const useTryOnStore = create<TryOnState>((set) => ({
  userImageUrl: null,
  userImageFile: null,
  sessionId: null,
  selectedGarment: null,
  jobId: null,
  resultImageUrl: null,
  animationUrl: null,
  qualityScore: null,
  isProcessing: false,

  setUserImage: (file, url) => set({ userImageFile: file, userImageUrl: url }),
  setSession: (sessionId) => set({ sessionId }),
  selectGarment: (garment) => set({ selectedGarment: garment }),
  setJob: (jobId) => set({ jobId, isProcessing: true }),
  setResult: (resultUrl, animUrl) => set({ resultImageUrl: resultUrl, animationUrl: animUrl, isProcessing: false }),
  setQualityScore: (score) => set({ qualityScore: score }),
  reset: () => set({
    userImageUrl: null, userImageFile: null, sessionId: null,
    selectedGarment: null, jobId: null, resultImageUrl: null,
    animationUrl: null, qualityScore: null, isProcessing: false,
  }),
}))
