'use client'
import { useState, useRef, useCallback } from 'react'

const FABRIC_LABELS = [
  { icon:'🪞', label:'Identity Preserved' },
  { icon:'🧵', label:'Fabric Drape Optimised' },
  { icon:'✨', label:'Embroidery Retained' },
  { icon:'📐', label:'Fit Calibrated' },
  { icon:'💡', label:'Lighting Matched' },
  { icon:'👗', label:'Ethnic Wear Optimised' },
]

const STYLIST_LINES = [
  'This silhouette perfectly complements your body frame.',
  'Pair with gold juttis and a silk potli bag for a complete look.',
  'Gold drop earrings would elevate this outfit beautifully.',
  'A soft dupatta drape will make this feel more elegant.',
  'This shade enhances warm skin tones under indoor lighting.',
]

function BuyModal({ outfit, onClose }: { outfit: any; onClose: () => void }) {
  const [ordered, setOrdered] = useState(false)
  return (
    <div style={{ position:'fixed', inset:0, background:'rgba(10,0,5,0.75)', zIndex:2000, display:'flex', alignItems:'center', justifyContent:'center', padding:'1rem', backdropFilter:'blur(12px)', animation:'fadeIn 0.3s ease' }}>
      <div className="lux-glass" style={{ borderRadius:20, padding:'2rem', maxWidth:440, width:'100%', boxShadow:'0 32px 80px rgba(107,27,42,0.4)', animation:'mirrorEntrance 0.4s ease' }}>
        {!ordered ? <>
          <p style={{ fontSize:'0.68rem', color:'#C9A96E', letterSpacing:'0.14em', textTransform:'uppercase', marginBottom:'0.3rem' }}>{outfit?.brand}</p>
          <h3 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'2rem', color:'#4A0E1A', marginBottom:'0.3rem' }}>{outfit?.name}</h3>
          <p style={{ fontSize:'0.84rem', color:'#9A8870', marginBottom:'1.2rem', lineHeight:1.6 }}>{outfit?.desc}</p>
          {outfit?.imagePath && <img src={`/${outfit.imagePath}`} style={{ width:'100%', height:180, objectFit:'contain', borderRadius:12, background:'#F5EFE4', marginBottom:'1.2rem', border:'1px solid rgba(201,169,110,0.15)' }} />}
          <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center', marginBottom:'1.5rem', padding:'1rem', background:'rgba(201,169,110,0.06)', borderRadius:10, border:'1px solid rgba(201,169,110,0.12)' }}>
            <div>
              <p style={{ fontSize:'0.7rem', color:'#9A8870' }}>Price</p>
              <p style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'2rem', fontWeight:600, color:'#6B1B2A' }}>₹{outfit?.price?.toLocaleString('en-IN')}</p>
            </div>
            <div style={{ textAlign:'right' }}>
              <p style={{ fontSize:'0.7rem', color:'#9A8870' }}>Delivery</p>
              <p style={{ fontSize:'0.84rem', color:'#4A0E1A', fontWeight:500 }}>3–5 Business Days</p>
            </div>
          </div>
          <button onClick={() => setOrdered(true)} className="lux-btn"
            style={{ width:'100%', padding:'1.1rem', background:'linear-gradient(135deg,#6B1B2A,#4A0E1A)', color:'#FAF6F0', borderRadius:10, fontSize:'0.88rem', fontWeight:500, marginBottom:'0.8rem', boxShadow:'0 8px 24px rgba(107,27,42,0.35)' }}>
            ✦  Confirm Order
          </button>
          <button onClick={onClose} style={{ width:'100%', padding:'0.7rem', background:'transparent', border:'none', color:'#9A8870', fontSize:'0.8rem', cursor:'pointer' }}>Cancel</button>
        </> : <>
          <div style={{ textAlign:'center', padding:'1.5rem 0' }}>
            <div style={{ fontSize:'3.5rem', marginBottom:'1rem', animation:'checkIn 0.5s ease' }}>✅</div>
            <h3 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'2rem', color:'#4A0E1A', marginBottom:'0.5rem' }}>Order Confirmed</h3>
            <p style={{ color:'#9A8870', marginBottom:'0.3rem' }}>{outfit?.name}</p>
            <p style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.6rem', color:'#6B1B2A', marginBottom:'1.5rem' }}>₹{outfit?.price?.toLocaleString('en-IN')}</p>
            <p style={{ fontSize:'0.82rem', color:'#7A5C3A', background:'rgba(201,169,110,0.08)', padding:'0.8rem 1rem', borderRadius:10, marginBottom:'1.5rem', border:'1px solid rgba(201,169,110,0.15)' }}>
              📦  Estimated delivery in 3–5 business days
            </p>
            <button onClick={onClose} className="lux-btn" style={{ padding:'0.9rem 2.4rem', background:'linear-gradient(135deg,#C9A96E,#B8902A)', color:'#FAF6F0', borderRadius:10, fontSize:'0.85rem' }}>
              Continue Shopping
            </button>
          </div>
        </>}
      </div>
    </div>
  )
}

function BeforeAfterSlider({ before, after }: { before: string | null; after: string | null }) {
  const [sliderPct, setSliderPct] = useState(50)
  const containerRef = useRef<HTMLDivElement>(null)

  const handleMove = useCallback((clientX: number) => {
    if (!containerRef.current) return
    const rect = containerRef.current.getBoundingClientRect()
    const pct  = Math.max(0, Math.min(100, ((clientX - rect.left) / rect.width) * 100))
    setSliderPct(pct)
  }, [])

  return (
    <div ref={containerRef} style={{ position:'relative', borderRadius:16, overflow:'hidden', userSelect:'none', cursor:'ew-resize', aspectRatio:'3/4', boxShadow:'0 16px 48px rgba(107,27,42,0.2)', border:'1px solid rgba(201,169,110,0.2)' }}
      onMouseMove={e => handleMove(e.clientX)}
      onTouchMove={e => handleMove(e.touches[0].clientX)}>

      {/* After (full width underneath) */}
      <div style={{ position:'absolute', inset:0, background:'linear-gradient(160deg,#1A0008,#2A0A12)' }}>
        {after && <img src={after} style={{ width:'100%', height:'100%', objectFit:'cover', objectPosition:'top', display:'block' }} />}
      </div>

      {/* Before (clipped to left of slider) */}
      <div style={{ position:'absolute', inset:0, clipPath:`inset(0 ${100 - sliderPct}% 0 0)` }}>
        <div style={{ position:'absolute', inset:0, background:'linear-gradient(160deg,#F5EFE4,#EDE4D5)' }}>
          {before && <img src={before} style={{ width:'100%', height:'100%', objectFit:'cover', objectPosition:'top', display:'block' }} />}
        </div>
      </div>

      {/* Divider line */}
      <div style={{ position:'absolute', top:0, bottom:0, left:`${sliderPct}%`, width:2, background:'rgba(255,255,255,0.85)', transform:'translateX(-50%)', zIndex:5, boxShadow:'0 0 12px rgba(201,169,110,0.6)' }} />

      {/* Drag handle */}
      <div style={{ position:'absolute', top:'50%', left:`${sliderPct}%`, transform:'translate(-50%,-50%)', zIndex:6, width:44, height:44, borderRadius:'50%', background:'linear-gradient(135deg,#6B1B2A,#C9A96E)', border:'3px solid rgba(255,255,255,0.9)', display:'flex', alignItems:'center', justifyContent:'center', color:'#FAF6F0', fontSize:'0.85rem', boxShadow:'0 4px 20px rgba(107,27,42,0.5)' }}>
        ◀▶
      </div>

      {/* Labels */}
      <div style={{ position:'absolute', top:10, left:12, background:'rgba(255,255,255,0.85)', backdropFilter:'blur(8px)', padding:'0.25rem 0.6rem', borderRadius:20, fontSize:'0.65rem', color:'#7A5C3A', fontWeight:600, letterSpacing:'0.08em', zIndex:4 }}>
        ORIGINAL
      </div>
      <div style={{ position:'absolute', top:10, right:12, background:'linear-gradient(135deg,rgba(107,27,42,0.85),rgba(26,0,8,0.85))', backdropFilter:'blur(8px)', padding:'0.25rem 0.6rem', borderRadius:20, fontSize:'0.65rem', color:'#C9A96E', fontWeight:600, letterSpacing:'0.08em', zIndex:4 }}>
        AI FITTED
      </div>
    </div>
  )
}

function FullscreenMirror({ resultUrl, userImage, outfit, onClose, onTryAnother, onBuy }: {
  resultUrl: string | null; userImage: string | null; outfit: any;
  onClose: () => void; onTryAnother: () => void; onBuy: () => void
}) {
  const [showComparision, setShowComparison] = useState(false)
  const afterSrc = resultUrl ?? (outfit?.imagePath ? `/${outfit.imagePath}` : null)

  return (
    <div className="fullscreen-mirror">
      <div style={{ position:'absolute', inset:0, backgroundImage:`radial-gradient(ellipse at 20% 50%, rgba(107,27,42,0.2) 0%, transparent 60%), radial-gradient(ellipse at 80% 20%, rgba(201,169,110,0.08) 0%, transparent 50%)` }} />

      {/* Header */}
      <div style={{ position:'absolute', top:0, left:0, right:0, display:'flex', justifyContent:'space-between', alignItems:'center', padding:'1.2rem 2rem', background:'linear-gradient(rgba(10,0,5,0.7),transparent)', zIndex:10 }}>
        <div>
          <p style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.3rem', color:'#FAF6F0', fontWeight:300 }}>
            Matsya <span style={{ color:'#C9A96E' }}>Mirror</span>
          </p>
          <p style={{ fontSize:'0.65rem', color:'rgba(201,169,110,0.7)', letterSpacing:'0.14em', textTransform:'uppercase' }}>✦  Smart Mirror Mode</p>
        </div>
        <button onClick={onClose} style={{ background:'rgba(255,255,255,0.1)', backdropFilter:'blur(12px)', border:'1px solid rgba(255,255,255,0.2)', color:'#FAF6F0', borderRadius:10, padding:'0.5rem 1rem', fontSize:'0.78rem', cursor:'pointer', fontFamily:"'Jost',sans-serif" }}>
          ✕  Exit Mirror
        </button>
      </div>

      {/* Main image */}
      <div style={{ position:'relative', height:'100vh', display:'flex', alignItems:'center', justifyContent:'center', padding:'4rem 1rem 6rem' }}>
        {showComparision ? (
          <div style={{ width:'min(380px,90vw)', animation:'mirrorEntrance 0.4s ease' }}>
            <BeforeAfterSlider before={userImage} after={afterSrc} />
          </div>
        ) : (
          <div style={{ position:'relative', animation:'mirrorEntrance 0.4s ease' }}>
            <div className="lux-breathe lux-glow-ring" style={{ borderRadius:20, overflow:'hidden', maxHeight:'80vh', boxShadow:'0 0 60px rgba(201,169,110,0.15), 0 32px 80px rgba(0,0,0,0.5)' }}>
              {afterSrc
                ? <img src={afterSrc} style={{ maxHeight:'80vh', maxWidth:'80vw', objectFit:'contain', display:'block' }} />
                : <div style={{ width:340, height:460, background:'linear-gradient(135deg,#1A0008,#2A0A12)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'5rem' }}>👗</div>}
            </div>
            {/* Gold corner marks */}
            {[{top:-1,left:-1},{top:-1,right:-1},{bottom:-1,left:-1},{bottom:-1,right:-1}].map((pos,i) => (
              <div key={i} style={{ position:'absolute', ...pos, width:24, height:24,
                borderTopWidth: i < 2 ? 2 : 0, borderBottomWidth: i >= 2 ? 2 : 0,
                borderLeftWidth: i % 2 === 0 ? 2 : 0, borderRightWidth: i % 2 === 1 ? 2 : 0,
                borderColor:'rgba(201,169,110,0.7)', borderStyle:'solid' }} />
            ))}
          </div>
        )}
      </div>

      {/* Bottom action tray */}
      <div style={{ position:'absolute', bottom:0, left:0, right:0, background:'linear-gradient(transparent,rgba(10,0,5,0.9))', padding:'2rem', zIndex:10 }}>
        <p style={{ fontFamily:"'Cormorant Garamond',serif", textAlign:'center', fontSize:'1.2rem', color:'#FAF6F0', marginBottom:'0.2rem' }}>{outfit?.name}</p>
        <p style={{ textAlign:'center', fontSize:'0.75rem', color:'rgba(201,169,110,0.7)', marginBottom:'1.5rem', letterSpacing:'0.1em' }}>
          ₹{outfit?.price?.toLocaleString('en-IN')}  ·  {outfit?.brand}
        </p>
        <div style={{ display:'flex', gap:'0.7rem', justifyContent:'center', flexWrap:'wrap' }}>
          {[
            { label:'Try Another', icon:'🔄', action: onTryAnother, style:{ background:'rgba(255,255,255,0.08)', border:'1px solid rgba(255,255,255,0.15)', color:'#FAF6F0' } },
            { label: showComparision ? 'Full View' : 'Compare', icon:'◀▶', action: () => setShowComparison(v => !v), style:{ background:'rgba(255,255,255,0.08)', border:'1px solid rgba(255,255,255,0.15)', color:'#FAF6F0' } },
            { label:'Buy Now',     icon:'🛍️', action: onBuy,         style:{ background:'linear-gradient(135deg,#C9A96E,#B8902A)', color:'#FAF6F0', boxShadow:'0 4px 20px rgba(201,169,110,0.35)' } },
          ].map(btn => (
            <button key={btn.label} onClick={btn.action} className="lux-btn"
              style={{ padding:'0.8rem 1.6rem', borderRadius:8, fontSize:'0.82rem', fontWeight:500, ...btn.style }}>
              {btn.icon}  {btn.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

export default function TryOnResult({ userImage, outfit, resultUrl, onReset, onTryAnother }: {
  userImage:    string | null
  outfit:       any
  resultUrl:    string | null
  onReset:      () => void
  onTryAnother: () => void
}) {
  const [saved,          setSaved]          = useState(false)
  const [showBuy,        setShowBuy]        = useState(false)
  const [showFullscreen, setShowFullscreen] = useState(false)
  const [viewMode,       setViewMode]       = useState<'side'|'slider'>('side')
  const [stylistIdx,     setStylistIdx]     = useState(0)
  const [stylistVisible, setStylistVisible] = useState(true)

  const afterSrc    = resultUrl ?? (outfit?.imagePath ? `/${outfit.imagePath}` : null)
  const isRealResult = !!resultUrl

  const nextStylist = () => {
    setStylistVisible(false)
    setTimeout(() => { setStylistIdx(i => (i + 1) % STYLIST_LINES.length); setStylistVisible(true) }, 300)
  }

  return (
    <div style={{ maxWidth:900, margin:'0 auto', animation:'fadeSlideUp 0.5s ease both' }}>
      {showBuy       && <BuyModal outfit={outfit} onClose={() => setShowBuy(false)} />}
      {showFullscreen && (
        <FullscreenMirror
          resultUrl={resultUrl} userImage={userImage} outfit={outfit}
          onClose={() => setShowFullscreen(false)}
          onTryAnother={() => { setShowFullscreen(false); onTryAnother() }}
          onBuy={() => { setShowFullscreen(false); setShowBuy(true) }}
        />
      )}

      {/* Heading */}
      <div style={{ marginBottom:'1.5rem' }}>
        <p style={{ fontSize:'0.72rem', color:'#C9A96E', letterSpacing:'0.18em', textTransform:'uppercase', marginBottom:'0.4rem' }}>
          ✦  Your Luxury Preview
        </p>
        <h2 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'2.8rem', fontWeight:300, color:'#4A0E1A', lineHeight:1.15 }}>
          Perfectly<br /><em style={{ color:'#C9A96E' }}>fitted for you</em>
        </h2>
        <p style={{ fontSize:'0.88rem', color:'#9A8870', marginTop:'0.5rem' }}>
          {isRealResult ? 'AI try-on complete — your identity preserved at editorial quality.' : 'Styled preview — add Replicate API key for real AI results.'}
        </p>
      </div>

      {/* View mode toggle */}
      <div style={{ display:'flex', gap:'0.5rem', marginBottom:'1.2rem' }}>
        {[['side','⧉  Side by Side'],['slider','◀▶  Drag to Compare']].map(([m,label]) => (
          <button key={m} className="filter-chip" style={viewMode === m ? { background:'linear-gradient(135deg,#6B1B2A,#4A0E1A)', color:'#FAF6F0', border:'none' } : {}}
            onClick={() => setViewMode(m as any)}>
            {label}
          </button>
        ))}
        <button className="filter-chip" style={{ marginLeft:'auto' }} onClick={() => setShowFullscreen(true)}>
          ⛶  Fullscreen Mirror
        </button>
      </div>

      {/* Before/After area */}
      {viewMode === 'slider' ? (
        <div style={{ marginBottom:'1.5rem', maxWidth:480, margin:'0 auto 1.5rem' }}>
          <BeforeAfterSlider before={userImage} after={afterSrc} />
        </div>
      ) : (
        <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'1rem', marginBottom:'1.5rem' }}>

          {/* BEFORE */}
          <div className="lux-card" style={{ overflow:'hidden', borderRadius:16 }}>
            <div style={{ background:'#EDE4D5', padding:'0.5rem 0.9rem', display:'flex', alignItems:'center', gap:'0.5rem' }}>
              <span style={{ width:8, height:8, borderRadius:'50%', background:'#9A8870', display:'inline-block' }} />
              <span style={{ fontSize:'0.68rem', letterSpacing:'0.1em', textTransform:'uppercase', color:'#7A5C3A', fontWeight:600 }}>Original Photo</span>
            </div>
            <div style={{ height:400, background:'linear-gradient(160deg,#F5EFE4,#EDE4D5)', overflow:'hidden' }}>
              {userImage
                ? <img src={userImage} style={{ width:'100%', height:'100%', objectFit:'cover', objectPosition:'top', display:'block' }} />
                : <div style={{ height:'100%', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'4rem', opacity:0.5 }}>👤</div>}
            </div>
          </div>

          {/* AFTER */}
          <div className="lux-glow-ring" onClick={() => setShowFullscreen(true)}
            style={{ overflow:'hidden', borderRadius:16, border:`2px solid ${isRealResult ? 'rgba(201,169,110,0.5)' : 'rgba(201,169,110,0.25)'}`, cursor:'zoom-in', position:'relative', boxShadow:'0 12px 48px rgba(107,27,42,0.15)' }}>
            <div style={{ background:'linear-gradient(135deg,#6B1B2A,#4A0E1A)', padding:'0.5rem 0.9rem', display:'flex', alignItems:'center', justifyContent:'space-between' }}>
              <div style={{ display:'flex', alignItems:'center', gap:'0.5rem' }}>
                <span style={{ width:8, height:8, borderRadius:'50%', background:'#C9A96E', display:'inline-block', animation:'goldPulse 2s infinite' }} />
                <span style={{ fontSize:'0.68rem', letterSpacing:'0.1em', textTransform:'uppercase', color:'#C9A96E', fontWeight:600 }}>
                  {isRealResult ? 'AI Try-On' : 'Styled Preview'}
                </span>
              </div>
              <span style={{ fontSize:'0.62rem', color:'rgba(201,169,110,0.6)', letterSpacing:'0.08em' }}>↗ EXPAND</span>
            </div>
            <div style={{ height:400, background:'linear-gradient(160deg,#1A0008,#2A0A12)', overflow:'hidden', position:'relative' }}>
              {afterSrc
                ? <img src={afterSrc} className="lux-breathe" style={{ width:'100%', height:'100%', objectFit:'contain', display:'block', padding:8 }} />
                : <div style={{ height:'100%', display:'flex', flexDirection:'column', alignItems:'center', justifyContent:'center', gap:'0.8rem' }}>
                    <div style={{ fontSize:'5rem', filter:'drop-shadow(0 8px 20px rgba(201,169,110,0.3))' }}>👗</div>
                    <p style={{ fontFamily:"'Cormorant Garamond',serif", color:'#C9A96E', fontStyle:'italic' }}>{outfit?.name}</p>
                  </div>}
              {/* Bottom label */}
              {isRealResult && (
                <div style={{ position:'absolute', bottom:8, left:8, right:8, background:'rgba(10,0,5,0.7)', backdropFilter:'blur(10px)', borderRadius:8, padding:'0.35rem 0.7rem' }}>
                  <div className="lux-shimmer-bg" style={{ position:'absolute', inset:0, borderRadius:8, opacity:0.08 }} />
                  <span style={{ fontSize:'0.62rem', color:'#C9A96E', letterSpacing:'0.08em' }}>✦ Identity preserved  ·  HD quality</span>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Fabric Intelligence Labels */}
      <div style={{ display:'flex', gap:'0.5rem', flexWrap:'wrap', marginBottom:'1.5rem' }}>
        {FABRIC_LABELS.map((fl, i) => (
          <div key={i} style={{ display:'flex', alignItems:'center', gap:'0.4rem', padding:'0.35rem 0.8rem', background:'rgba(255,255,255,0.7)', border:'1px solid rgba(201,169,110,0.2)', borderRadius:20, backdropFilter:'blur(8px)', animation:`fadeSlideUp 0.4s ${i * 0.08}s ease both` }}>
            <span style={{ fontSize:'0.75rem' }}>{fl.icon}</span>
            <span style={{ fontSize:'0.69rem', color:'#6B3A20', fontWeight:500, letterSpacing:'0.04em' }}>{fl.label}</span>
          </div>
        ))}
      </div>

      {/* AI Stylist Card */}
      <div className="lux-glass" style={{ borderRadius:16, padding:'1.2rem 1.4rem', marginBottom:'1.5rem', position:'relative', overflow:'hidden' }}>
        <div className="lux-shimmer-bg" style={{ position:'absolute', inset:0, opacity:0.04, pointerEvents:'none' }} />
        <div style={{ display:'flex', gap:'1rem', alignItems:'flex-start' }}>
          <div style={{ width:38, height:38, borderRadius:'50%', background:'linear-gradient(135deg,#6B1B2A,#C9A96E)', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'1.1rem', flexShrink:0 }}>
            ✦
          </div>
          <div style={{ flex:1 }}>
            <p style={{ fontSize:'0.65rem', color:'#C9A96E', letterSpacing:'0.12em', textTransform:'uppercase', marginBottom:'0.3rem', fontWeight:600 }}>
              Matsya Stylist · AI Recommendation
            </p>
            <p style={{ fontSize:'0.88rem', color:'#4A0E1A', lineHeight:1.7, fontStyle:'italic', fontFamily:"'Cormorant Garamond',serif", opacity: stylistVisible ? 1 : 0, transition:'opacity 0.3s ease' }}>
              "{STYLIST_LINES[stylistIdx]}"
            </p>
          </div>
          <button onClick={nextStylist} style={{ background:'none', border:'1px solid rgba(201,169,110,0.25)', borderRadius:8, color:'#C9A96E', padding:'0.3rem 0.6rem', fontSize:'0.72rem', cursor:'pointer', flexShrink:0 }}>
            Next ▶
          </button>
        </div>
      </div>

      {/* Luxury Product Card */}
      {outfit && (
        <div className="lux-glass" style={{ borderRadius:16, padding:'1.4rem 1.6rem', marginBottom:'1.5rem' }}>
          <div style={{ display:'flex', gap:'1.2rem', alignItems:'flex-start' }}>
            {outfit.imagePath && (
              <div style={{ width:72, height:72, borderRadius:12, overflow:'hidden', border:'1px solid rgba(201,169,110,0.2)', flexShrink:0, background:`linear-gradient(135deg,#FAF6F0,${outfit.color || '#EDE4D5'}18)` }}>
                <img src={`/${outfit.imagePath}`} alt={outfit.name} style={{ width:'100%', height:'100%', objectFit:'contain', display:'block' }} />
              </div>
            )}
            <div style={{ flex:1 }}>
              <div style={{ display:'flex', gap:'0.5rem', marginBottom:'0.4rem', flexWrap:'wrap' }}>
                <span style={{ fontSize:'0.62rem', color:'#C9A96E', letterSpacing:'0.1em', textTransform:'uppercase' }}>{outfit.brand}</span>
                <span style={{ fontSize:'0.62rem', color:'#4A0E1A', background:'rgba(201,169,110,0.12)', padding:'0.1rem 0.5rem', borderRadius:10, border:'1px solid rgba(201,169,110,0.2)' }}>✦ AI Fitted For You</span>
              </div>
              <h3 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.2rem', fontWeight:600, color:'#4A0E1A', marginBottom:'0.25rem' }}>{outfit.name}</h3>
              {outfit.fabric   && <p style={{ fontSize:'0.74rem', color:'#7A5C3A', marginBottom:'0.15rem' }}>{outfit.fabric}  ·  {outfit.fit}</p>}
              {outfit.occasion && <p style={{ fontSize:'0.72rem', color:'#9A8870' }}>{outfit.occasion}</p>}
              {outfit.note     && (
                <p style={{ fontSize:'0.78rem', color:'#5A3A25', fontStyle:'italic', marginTop:'0.4rem', lineHeight:1.5 }}>
                  Why this works for you: {outfit.note}
                </p>
              )}
            </div>
            <div style={{ textAlign:'right', flexShrink:0 }}>
              <p style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.5rem', fontWeight:600, color:'#6B1B2A' }}>
                ₹{outfit.price?.toLocaleString('en-IN')}
              </p>
              <div style={{ display:'flex', gap:2, marginTop:'0.3rem', justifyContent:'flex-end' }}>
                {[...Array(5)].map((_,i) => <span key={i} style={{ color: i < 4 ? '#C9A96E' : '#EDE4D5', fontSize:'0.75rem' }}>★</span>)}
              </div>
              <p style={{ fontSize:'0.65rem', color:'#9A8870', marginTop:'0.3rem' }}>4.8 (127 reviews)</p>
            </div>
          </div>
        </div>
      )}

      {/* Action buttons */}
      <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr 1fr', gap:'0.8rem', marginBottom:'0.8rem' }}>
        <button onClick={() => setSaved(true)} className="lux-btn"
          style={{ padding:'0.9rem', background: saved ? 'rgba(201,169,110,0.12)' : 'linear-gradient(135deg,#6B1B2A,#4A0E1A)', color: saved ? '#7A5C3A' : '#FAF6F0', border: saved ? '1px solid rgba(201,169,110,0.3)' : 'none', borderRadius:8, fontSize:'0.78rem' }}>
          {saved ? '✓  Saved!' : '💾  Save Look'}
        </button>
        <button onClick={onTryAnother} className="lux-btn"
          style={{ padding:'0.9rem', background:'transparent', color:'#6B1B2A', border:'1px solid rgba(107,27,42,0.3)', borderRadius:8, fontSize:'0.78rem' }}>
          🔄  Try Another
        </button>
        <button onClick={() => setShowBuy(true)} className="lux-btn"
          style={{ padding:'0.9rem', background:'linear-gradient(135deg,#C9A96E,#B8902A)', color:'#FAF6F0', borderRadius:8, fontSize:'0.78rem', boxShadow:'0 4px 16px rgba(201,169,110,0.3)' }}>
          🛍️  Buy Now
        </button>
      </div>

      <button onClick={onReset} style={{ width:'100%', padding:'0.75rem', background:'transparent', border:'none', color:'#9A8870', fontSize:'0.8rem', cursor:'pointer', letterSpacing:'0.06em' }}>
        ← Start over with a new photo
      </button>
    </div>
  )
}
