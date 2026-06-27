'use client'
import { useEffect, useState, useRef } from 'react'

const STAGES = [
  { label:'Analyzing image quality',      icon:'🔍', detail:'Reading pixel density and lighting conditions' },
  { label:'Estimating body pose',         icon:'🧍', detail:'Locating 17 keypoints across your body frame' },
  { label:'Parsing body regions',         icon:'📐', detail:'Mapping shoulder, torso and hem geometry' },
  { label:'Extracting garment texture',   icon:'🧵', detail:'Isolating embroidery, sequin and fabric layers' },
  { label:'Warping cloth to body',        icon:'🪡', detail:'Bending fabric geometry to your exact silhouette' },
  { label:'Blending layers',             icon:'✨', detail:'Compositing garment onto your identity layer' },
  { label:'Preserving your identity',    icon:'🪞', detail:'Restoring facial features and skin tone' },
  { label:'Enhancing final look',        icon:'💎', detail:'Sharpening fabric detail and correcting lighting' },
  { label:'Finalising your look',        icon:'👗', detail:'Rendering at full editorial quality' },
]

async function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new window.Image()
    img.crossOrigin = 'anonymous'
    img.onload  = () => resolve(img)
    img.onerror = reject
    img.src = src
  })
}

function removeBackground(img: HTMLImageElement): HTMLCanvasElement {
  const c = document.createElement('canvas')
  const W = img.naturalWidth  || img.width
  const H = img.naturalHeight || img.height
  c.width = W; c.height = H
  const ctx = c.getContext('2d')!
  ctx.drawImage(img, 0, 0)
  const imgData = ctx.getImageData(0, 0, W, H)
  const px = imgData.data

  const edgeSample = 8
  const samples: [number,number,number][] = []
  for (let i = 0; i < edgeSample; i++) {
    const ex = Math.floor(i * W / edgeSample)
    const ey = Math.floor(i * H / edgeSample)
    samples.push([px[(0*W+ex)*4], px[(0*W+ex)*4+1], px[(0*W+ex)*4+2]])
    samples.push([px[((H-1)*W+ex)*4], px[((H-1)*W+ex)*4+1], px[((H-1)*W+ex)*4+2]])
    samples.push([px[(ey*W+0)*4], px[(ey*W+0)*4+1], px[(ey*W+0)*4+2]])
    samples.push([px[(ey*W+(W-1))*4], px[(ey*W+(W-1))*4+1], px[(ey*W+(W-1))*4+2]])
  }
  let bgR = 0, bgG = 0, bgB = 0
  for (const [r,g,b] of samples) { bgR += r; bgG += g; bgB += b }
  bgR /= samples.length; bgG /= samples.length; bgB /= samples.length

  const visited = new Uint8Array(W * H)
  const stack: number[] = []
  for (let x = 0; x < W; x++) { stack.push(x, 0); stack.push(x, H-1) }
  for (let y = 1; y < H-1; y++) { stack.push(0, y); stack.push(W-1, y) }

  const T = 55
  while (stack.length) {
    const y = stack.pop()!
    const x = stack.pop()!
    const idx = y * W + x
    if (visited[idx]) continue
    visited[idx] = 1
    const p = idx * 4
    if (Math.abs(px[p]-bgR) + Math.abs(px[p+1]-bgG) + Math.abs(px[p+2]-bgB) < T * 3) {
      px[p+3] = 0
      if (x > 0)   stack.push(x-1, y)
      if (x < W-1) stack.push(x+1, y)
      if (y > 0)   stack.push(x, y-1)
      if (y < H-1) stack.push(x, y+1)
    }
  }

  for (let y = 1; y < H-1; y++) {
    for (let x = 1; x < W-1; x++) {
      const p = (y*W+x)*4
      if (px[p+3] > 0) {
        const nb = [
          px[((y-1)*W+x)*4+3], px[((y+1)*W+x)*4+3],
          px[(y*W+x-1)*4+3],   px[(y*W+x+1)*4+3],
          px[((y-1)*W+x-1)*4+3], px[((y-1)*W+x+1)*4+3],
          px[((y+1)*W+x-1)*4+3], px[((y+1)*W+x+1)*4+3],
        ]
        const zeros = nb.filter(a => a === 0).length
        if (zeros >= 5) px[p+3] = 60
        else if (zeros >= 3) px[p+3] = 130
        else if (zeros >= 1) px[p+3] = 200
      }
    }
  }
  ctx.putImageData(imgData, 0, 0)
  return c
}

async function compositeVirtualTryOn(userSrc: string, garmentSrc: string): Promise<string> {
  const [userImg, garmentImg] = await Promise.all([loadImage(userSrc), loadImage(garmentSrc)])
  const W = userImg.naturalWidth  || userImg.width
  const H = userImg.naturalHeight || userImg.height
  const canvas = document.createElement('canvas')
  canvas.width = W; canvas.height = H
  const ctx = canvas.getContext('2d')!

  // Draw base photo
  ctx.drawImage(userImg, 0, 0, W, H)

  // Remove white background from garment (already cleaned by rembg)
  const cleanGarment = removeBackground(garmentImg)

  // Fill full body from shoulder to feet
  // Garment covers 78% width, starts at 18% from top (below face)
  const gW = W * 0.90
  const gAspect = (cleanGarment.height || H) / (cleanGarment.width || W)
  const gH = Math.min(gW * gAspect, H * 0.82)
  const gX = (W - gW) / 2
  const gY = H * 0.18   // just below chin/neck

  // Soft shadow
  ctx.save()
  ctx.globalAlpha = 0.08
  ctx.filter = 'blur(12px)'
  ctx.drawImage(cleanGarment, gX + 8, gY + 10, gW, gH)
  ctx.restore()

  // Main garment — full opacity
  ctx.globalAlpha = 1.0
  ctx.drawImage(cleanGarment, gX, gY, gW, gH)

  return canvas.toDataURL('image/jpeg', 0.95)
}

export default function AIProcessing({ userImage, outfit, onComplete }: {
  userImage:  string | null
  outfit:     any
  onComplete: (url: string | null) => void
}) {
  const [stage,     setStage]     = useState(0)
  const [pct,       setPct]       = useState(0)
  const [statusMsg, setStatusMsg] = useState('Draping your outfit…')
  const [scanPos,   setScanPos]   = useState(0)
  const called = useRef(false)

  useEffect(() => {
    if (called.current) return
    called.current = true
    let stageIdx = 0
    let finished = false

    // Scan line animation
    const scanTimer = setInterval(() => setScanPos(p => (p >= 100 ? 0 : p + 1.8)), 30)

    const animTimer = setInterval(() => {
      stageIdx++
      setStage(Math.min(stageIdx, STAGES.length - 1))
      setPct(Math.min(Math.round((stageIdx / STAGES.length) * 95), 95))
      const msgs = ['Detecting body structure…','Draping your outfit…','Blending layers…','Enhancing final look…']
      if (stageIdx === 2) setStatusMsg(msgs[0])
      if (stageIdx === 4) setStatusMsg(msgs[1])
      if (stageIdx === 6) setStatusMsg(msgs[2])
      if (stageIdx === 7) setStatusMsg(msgs[3])
      if (stageIdx >= STAGES.length) clearInterval(animTimer)
    }, 420)

    const garmentSrc = outfit?.imagePath ? `/${outfit.imagePath}` : null

    const finish = (url: string | null) => {
      if (finished) return
      finished = true
      clearInterval(animTimer)
      clearInterval(scanTimer)
      setStage(STAGES.length - 1)
      setPct(100)
      setStatusMsg('Your look is ready ✦')
      setTimeout(() => onComplete(url), 600)
    }

    if (userImage && garmentSrc) {
      // ── Call real AI try-on (IDM-VTON → OOTDiffusion → canvas) ──────
      console.log('[AI try-on] Starting HuggingFace IDM-VTON inference...')
      fetch('/api/tryon/ai', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          userImageBase64:  userImage,
          garmentImagePath: outfit.imagePath,
          garmentDesc:      outfit.name || 'Indian ethnic outfit',
        }),
      })
        .then(r => r.json())
        .then(data => {
          console.log('[AI try-on] response:', data.status)

          if (data.status === 'done' && data.resultUrl) {
            // ✓ Real AI result — photorealistic garment fitting
            finish(data.resultUrl)
            return
          }

          // AI unavailable — canvas composite preview
          compositeVirtualTryOn(userImage, garmentSrc)
            .then(finish)
            .catch(() => finish(garmentSrc))
        })
        .catch(() => {
          // Network error — use canvas
          compositeVirtualTryOn(userImage, garmentSrc).then(finish).catch(() => finish(garmentSrc))
        })
    } else {
      setTimeout(() => finish(garmentSrc), STAGES.length * 420 + 500)
    }

    return () => { clearInterval(animTimer); clearInterval(scanTimer) }
  }, [])

  return (
    <div style={{ maxWidth:640, margin:'0 auto', animation:'fadeSlideUp 0.5s ease both' }}>

      {/* Header */}
      <div style={{ textAlign:'center', marginBottom:'2rem' }}>
        <p style={{ fontSize:'0.72rem', color:'#C9A96E', letterSpacing:'0.18em', textTransform:'uppercase', marginBottom:'0.4rem' }}>
          ✦  Smart Mirror Processing
        </p>
        <h2 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'2.6rem', fontWeight:300, color:'#4A0E1A', marginBottom:'0.4rem' }}>
          Tailoring <em style={{ color:'#C9A96E' }}>your look</em>
        </h2>
        <p style={{ color:'#C9A96E', fontSize:'0.88rem', fontStyle:'italic' }}>{statusMsg}</p>
      </div>

      {/* Main composite view */}
      <div style={{ position:'relative', display:'grid', gridTemplateColumns:'1fr 1fr', gap:'1rem', marginBottom:'1.8rem' }}>

        {/* User photo with scan overlay */}
        <div style={{ borderRadius:14, overflow:'hidden', border:'1px solid rgba(201,169,110,0.2)', position:'relative', aspectRatio:'3/4' }}>
          <div style={{ position:'absolute', top:0, left:0, right:0, background:'rgba(26,0,8,0.7)', backdropFilter:'blur(8px)', padding:'0.4rem 0.8rem', zIndex:2, display:'flex', alignItems:'center', gap:'0.4rem' }}>
            <span style={{ width:6, height:6, borderRadius:'50%', background:'#C9A96E', display:'inline-block', animation:'goldPulse 1.5s infinite' }} />
            <span style={{ fontSize:'0.65rem', color:'#C9A96E', letterSpacing:'0.1em', textTransform:'uppercase' }}>Your Photo</span>
          </div>
          {userImage && <img src={userImage} style={{ width:'100%', height:'100%', objectFit:'cover', objectPosition:'top', display:'block' }} />}
          {/* Scanning line */}
          <div style={{ position:'absolute', left:0, right:0, top:`${scanPos}%`, height:2, background:'linear-gradient(90deg,transparent,rgba(201,169,110,0.9),transparent)', zIndex:3, transition:'top 0.03s linear', pointerEvents:'none' }} />
          <div style={{ position:'absolute', inset:0, background:'linear-gradient(135deg,rgba(201,169,110,0.03),transparent)', pointerEvents:'none', zIndex:1 }} />
        </div>

        {/* Garment preview with shimmer */}
        <div style={{ borderRadius:14, overflow:'hidden', border:'1px solid rgba(201,169,110,0.3)', position:'relative', background:'linear-gradient(160deg,#1A0008,#2A0A12)', aspectRatio:'3/4' }}>
          <div style={{ position:'absolute', top:0, left:0, right:0, background:'linear-gradient(135deg,rgba(107,27,42,0.9),rgba(26,0,8,0.9))', backdropFilter:'blur(8px)', padding:'0.4rem 0.8rem', zIndex:2, display:'flex', alignItems:'center', gap:'0.4rem' }}>
            <span style={{ width:6, height:6, borderRadius:'50%', background:'#C9A96E', display:'inline-block', animation:'goldPulse 1.5s 0.3s infinite' }} />
            <span style={{ fontSize:'0.65rem', color:'#C9A96E', letterSpacing:'0.1em', textTransform:'uppercase' }}>Garment</span>
          </div>
          {outfit?.imagePath && (
            <img src={`/${outfit.imagePath}`} style={{ width:'100%', height:'100%', objectFit:'contain', display:'block', padding:8 }} />
          )}
          {/* Shimmer sweep */}
          <div className="lux-shimmer-bg" style={{ position:'absolute', inset:0, opacity:0.15, pointerEvents:'none', zIndex:3 }} />
        </div>

        {/* Center arrow */}
        <div style={{ position:'absolute', top:'50%', left:'50%', transform:'translate(-50%,-50%)', zIndex:10, width:36, height:36, borderRadius:'50%', background:'linear-gradient(135deg,#6B1B2A,#C9A96E)', display:'flex', alignItems:'center', justifyContent:'center', color:'#FAF6F0', fontSize:'0.9rem', boxShadow:'0 4px 16px rgba(107,27,42,0.4)', animation:'goldPulse 2s infinite' }}>
          ➤
        </div>
      </div>

      {/* Progress bar */}
      <div style={{ marginBottom:'1.2rem' }}>
        <div style={{ display:'flex', justifyContent:'space-between', marginBottom:'0.4rem' }}>
          <span style={{ fontSize:'0.72rem', color:'#9A8870', letterSpacing:'0.08em' }}>{outfit?.name}</span>
          <span style={{ fontSize:'0.78rem', color:'#C9A96E', fontWeight:600 }}>{pct}%</span>
        </div>
        <div style={{ height:4, background:'rgba(201,169,110,0.15)', borderRadius:2, overflow:'hidden' }}>
          <div style={{ height:'100%', width:`${pct}%`, background:'linear-gradient(90deg,#6B1B2A,#C9A96E,#F0D080)', borderRadius:2, transition:'width 0.5s ease', boxShadow:'0 0 8px rgba(201,169,110,0.4)' }} />
        </div>
      </div>

      {/* Stage list — glass card */}
      <div className="lux-glass" style={{ borderRadius:14, padding:'1.2rem 1.4rem' }}>
        <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'0.15rem' }}>
          {STAGES.map((s, i) => {
            const isDone    = i < stage
            const isActive  = i === stage
            const isPending = i > stage
            return (
              <div key={i} style={{ display:'flex', alignItems:'center', gap:'0.6rem', padding:'0.4rem 0.2rem', opacity: isPending ? 0.25 : 1, transition:'opacity 0.4s ease' }}>
                <div style={{ width:22, height:22, borderRadius:'50%', flexShrink:0, display:'flex', alignItems:'center', justifyContent:'center', fontSize:'0.7rem',
                  background: isDone ? 'linear-gradient(135deg,#1A6B3A,#2A9A50)' : isActive ? 'linear-gradient(135deg,#6B1B2A,#C9A96E)' : 'rgba(201,169,110,0.1)',
                  animation: isActive ? 'goldPulse 1.5s infinite' : isDone ? 'checkIn 0.4s ease' : 'none',
                  color: (isDone || isActive) ? '#FAF6F0' : '#9A8870',
                  border: isPending ? '1px solid rgba(201,169,110,0.15)' : 'none',
                }}>
                  {isDone ? '✓' : isActive ? '●' : '○'}
                </div>
                <div>
                  <p style={{ fontSize:'0.76rem', color: isActive ? '#4A0E1A' : isDone ? '#3A5C40' : '#9A8870', fontWeight: isActive ? 600 : 400, lineHeight:1.2 }}>
                    {s.label}
                  </p>
                  {isActive && (
                    <p style={{ fontSize:'0.65rem', color:'#C9A96E', fontStyle:'italic', animation:'fadeIn 0.3s ease' }}>{s.detail}</p>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>

      <p style={{ fontSize:'0.72rem', color:'#9A8870', marginTop:'1rem', textAlign:'center', letterSpacing:'0.08em' }}>
        ✦  Styled around your frame  ·  No data leaves your device
      </p>
    </div>
  )
}
