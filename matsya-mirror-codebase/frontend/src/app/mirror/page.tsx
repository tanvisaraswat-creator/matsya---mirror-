'use client'
import { useState } from 'react'
import Link from 'next/link'
import PhotoUpload   from '@/components/mirror/PhotoUpload'
import OutfitCatalog from '@/components/mirror/OutfitCatalog'
import AIProcessing  from '@/components/mirror/AIProcessing'
import TryOnResult   from '@/components/mirror/TryOnResult'

type Step = 'upload' | 'catalog' | 'processing' | 'result'

const STEPS = [
  { key:'upload',     label:'Your Identity', num:1, icon:'📸' },
  { key:'catalog',    label:'Style Choice',  num:2, icon:'👗' },
  { key:'processing', label:'AI Fitting',    num:3, icon:'✨' },
  { key:'result',     label:'Your Look',     num:4, icon:'🪞' },
]

export default function MirrorPage() {
  const [step,           setStep]           = useState<Step>('upload')
  const [userImage,      setUserImage]      = useState<string | null>(null)
  const [selectedOutfit, setSelectedOutfit] = useState<any>(null)
  const [resultUrl,      setResultUrl]      = useState<string | null>(null)

  const currentIndex = STEPS.findIndex(s => s.key === step)

  const handleReset = () => {
    setUserImage(null)
    setSelectedOutfit(null)
    setResultUrl(null)
    setStep('upload')
  }

  return (
    <div style={{ minHeight:'100vh', background:'linear-gradient(160deg,#FAF6F0 0%,#F5EFE4 50%,#F0E8DC 100%)', fontFamily:"'Jost',sans-serif", position:'relative', overflow:'hidden' }}>

      {/* Ambient background blobs */}
      <div style={{ position:'fixed', top:'-20%', right:'-10%', width:'50vw', height:'50vw', borderRadius:'50%', background:'radial-gradient(circle,rgba(201,169,110,0.06) 0%,transparent 70%)', pointerEvents:'none', zIndex:0 }} />
      <div style={{ position:'fixed', bottom:'-15%', left:'-5%', width:'40vw', height:'40vw', borderRadius:'50%', background:'radial-gradient(circle,rgba(107,27,42,0.05) 0%,transparent 70%)', pointerEvents:'none', zIndex:0 }} />

      {/* ── Header ── */}
      <header style={{ display:'flex', alignItems:'center', justifyContent:'space-between', padding:'1rem 2.5rem', borderBottom:'1px solid rgba(201,169,110,0.18)', background:'rgba(250,246,240,0.88)', backdropFilter:'blur(24px)', WebkitBackdropFilter:'blur(24px)', position:'sticky', top:0, zIndex:100 }}>
        <Link href="/" style={{ textDecoration:'none', display:'flex', alignItems:'center', gap:'0.6rem' }}>
          <div style={{ width:32, height:32, borderRadius:'50%', background:'linear-gradient(135deg,#6B1B2A,#C9A96E)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'0.9rem', flexShrink:0 }}>🪞</div>
          <div>
            <span style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.3rem', fontWeight:600, color:'#6B1B2A' }}>Matsya</span>
            <span style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.3rem', fontWeight:300, color:'#C9A96E' }}> Mirror</span>
          </div>
        </Link>

        {/* Step tracker */}
        <div style={{ display:'flex', alignItems:'center', gap:'0.4rem' }}>
          {STEPS.map((s, i) => {
            const isDone    = i < currentIndex
            const isActive  = i === currentIndex
            const isPending = i > currentIndex
            return (
              <div key={s.key} style={{ display:'flex', alignItems:'center', gap:'0.4rem' }}>
                <div style={{ display:'flex', alignItems:'center', gap:'0.4rem' }}>
                  <div style={{ width:28, height:28, borderRadius:'50%', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'0.7rem', fontWeight:600, transition:'all 0.35s cubic-bezier(0.4,0,0.2,1)',
                    background: isDone ? 'linear-gradient(135deg,#C9A96E,#B8902A)' : isActive ? 'linear-gradient(135deg,#6B1B2A,#4A0E1A)' : 'rgba(201,169,110,0.15)',
                    color: isPending ? '#B0987A' : '#FAF6F0',
                    boxShadow: isActive ? '0 2px 12px rgba(107,27,42,0.3)' : isDone ? '0 2px 8px rgba(201,169,110,0.3)' : 'none',
                  }}>
                    {isDone ? '✓' : s.icon}
                  </div>
                  <span style={{ fontSize:'0.72rem', color: isActive ? '#6B1B2A' : '#9A8870', fontWeight: isActive ? 600 : 400, letterSpacing:'0.04em', display: i === currentIndex || (typeof window !== 'undefined' && window.innerWidth > 640) ? 'inline' : 'none' }}>
                    {s.label}
                  </span>
                </div>
                {i < STEPS.length - 1 && (
                  <div style={{ width:24, height:1, background: isDone ? 'linear-gradient(90deg,#C9A96E,rgba(201,169,110,0.3))' : 'rgba(201,169,110,0.2)', margin:'0 0.1rem', transition:'background 0.35s' }} />
                )}
              </div>
            )
          })}
        </div>

        <div style={{ fontSize:'0.68rem', color:'#9A8870', letterSpacing:'0.14em', textTransform:'uppercase' }}>
          ✦  Digital Trial Room
        </div>
      </header>

      {/* ── Progress bar (thin gold line) ── */}
      <div style={{ height:2, background:'rgba(201,169,110,0.1)' }}>
        <div style={{ height:'100%', width:`${(currentIndex / (STEPS.length - 1)) * 100}%`, background:'linear-gradient(90deg,#6B1B2A,#C9A96E)', transition:'width 0.6s cubic-bezier(0.4,0,0.2,1)', boxShadow:'0 0 8px rgba(201,169,110,0.4)' }} />
      </div>

      {/* ── Main Content ── */}
      <main style={{ maxWidth: step === 'result' ? 960 : 780, margin:'0 auto', padding:'2rem 1.5rem 5rem', position:'relative', zIndex:1 }}>
        {step === 'upload' && (
          <PhotoUpload onComplete={img => { setUserImage(img); setStep('catalog') }} />
        )}
        {step === 'catalog' && (
          <OutfitCatalog
            onSelect={o => { setSelectedOutfit(o); setStep('processing') }}
            onBack={() => setStep('upload')}
          />
        )}
        {step === 'processing' && (
          <AIProcessing
            userImage={userImage}
            outfit={selectedOutfit}
            onComplete={url => { setResultUrl(url); setStep('result') }}
          />
        )}
        {step === 'result' && (
          <TryOnResult
            userImage={userImage}
            outfit={selectedOutfit}
            resultUrl={resultUrl}
            onReset={handleReset}
            onTryAnother={() => setStep('catalog')}
          />
        )}
      </main>

      {/* ── Bottom gold line ── */}
      <div style={{ position:'fixed', bottom:0, left:0, right:0, height:2, background:'linear-gradient(90deg,transparent,rgba(201,169,110,0.4),transparent)', zIndex:50 }} />
    </div>
  )
}
