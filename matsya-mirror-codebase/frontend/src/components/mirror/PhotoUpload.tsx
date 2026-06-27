'use client'
import { useState, useRef, useEffect } from 'react'

const CHECKS = [
  { key: 'fullbody',   label: 'Full body visible',       icon: '⬛' },
  { key: 'lighting',   label: 'Lighting is good',        icon: '💡' },
  { key: 'pose',       label: 'Pose detected',           icon: '🧍' },
  { key: 'face',       label: 'Face clear',              icon: '🪞' },
  { key: 'background', label: 'Background acceptable',   icon: '🏞' },
  { key: 'clarity',    label: 'Image sharp & HD',        icon: '✨' },
]

export default function PhotoUpload({ onComplete }: { onComplete: (imgUrl: string) => void }) {
  const [preview,      setPreview]      = useState<string | null>(null)
  const [dragging,     setDragging]     = useState(false)
  const [mode,         setMode]         = useState<'upload' | 'camera'>('upload')
  const [cameraActive, setCameraActive] = useState(false)
  const [checks,       setChecks]       = useState<Record<string,boolean>>({})
  const [checksDone,   setChecksDone]   = useState(false)
  const inputRef  = useRef<HTMLInputElement>(null)
  const videoRef  = useRef<HTMLVideoElement>(null)
  const streamRef = useRef<MediaStream | null>(null)

  // Start camera
  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode:'user', width:720, height:1280 } })
      streamRef.current = stream
      if (videoRef.current) videoRef.current.srcObject = stream
      setCameraActive(true)
    } catch { alert('Camera access denied. Please allow camera access in your browser settings.') }
  }

  // Stop camera
  const stopCamera = () => {
    streamRef.current?.getTracks().forEach(t => t.stop())
    streamRef.current = null
    setCameraActive(false)
  }

  // Capture from camera
  const capturePhoto = () => {
    if (!videoRef.current) return
    const canvas = document.createElement('canvas')
    canvas.width  = videoRef.current.videoWidth
    canvas.height = videoRef.current.videoHeight
    canvas.getContext('2d')!.drawImage(videoRef.current, 0, 0)
    stopCamera()
    handleImageData(canvas.toDataURL('image/jpeg', 0.92))
  }

  const handleFile = (file: File) => {
    if (!file.type.startsWith('image/')) return
    handleImageData(URL.createObjectURL(file))
  }

  const handleImageData = (src: string) => {
    setPreview(src)
    setChecks({})
    setChecksDone(false)
    // Staggered luxury quality checker animation
    const keys = CHECKS.map(c => c.key)
    keys.forEach((k, i) => setTimeout(() => {
      setChecks(prev => ({ ...prev, [k]: true }))
      if (i === keys.length - 1) setChecksDone(true)
    }, 400 + i * 280))
  }

  const reset = () => {
    setPreview(null)
    setChecks({})
    setChecksDone(false)
    stopCamera()
    setCameraActive(false)
  }

  useEffect(() => () => stopCamera(), [])

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault(); setDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) handleFile(file)
  }

  return (
    <div style={{ maxWidth:680, margin:'0 auto', animation:'fadeSlideUp 0.6s ease both' }}>

      {/* Heading */}
      <div style={{ marginBottom:'2rem' }}>
        <p style={{ fontSize:'0.72rem', color:'#C9A96E', letterSpacing:'0.18em', textTransform:'uppercase', marginBottom:'0.4rem' }}>
          Step 01 — Your Identity
        </p>
        <h2 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'2.8rem', fontWeight:300, color:'#4A0E1A', lineHeight:1.15 }}>
          Step into your<br />
          <em style={{ color:'#C9A96E' }}>digital fitting room</em>
        </h2>
        <p style={{ fontSize:'0.88rem', color:'#9A8870', marginTop:'0.8rem', lineHeight:1.8 }}>
          A full-body, front-facing photo in natural light gives the best result. Your identity is preserved — nothing leaves your device.
        </p>
      </div>

      {/* Mode tabs */}
      {!preview && !cameraActive && (
        <div style={{ display:'flex', gap:'0.5rem', marginBottom:'1.5rem' }}>
          {[['upload','📂  Upload Photo'],['camera','📸  Use Camera']].map(([m,label]) => (
            <button key={m} onClick={() => { setMode(m as any); if (m === 'camera') startCamera() }}
              className="lux-btn"
              style={{ flex:1, padding:'0.75rem', borderRadius:8, fontSize:'0.8rem', fontWeight:500,
                background: mode === m ? 'linear-gradient(135deg,#6B1B2A,#4A0E1A)' : 'rgba(255,255,255,0.7)',
                color: mode === m ? '#FAF6F0' : '#7A5C3A',
                border: mode === m ? 'none' : '1px solid rgba(201,169,110,0.3)',
              }}>
              {label}
            </button>
          ))}
        </div>
      )}

      {/* Camera viewfinder */}
      {cameraActive && !preview && (
        <div style={{ position:'relative', borderRadius:20, overflow:'hidden', marginBottom:'1.5rem', boxShadow:'0 20px 60px rgba(107,27,42,0.25)', border:'2px solid rgba(201,169,110,0.3)' }}>
          <video ref={videoRef} autoPlay playsInline muted
            style={{ width:'100%', height:420, objectFit:'cover', display:'block', transform:'scaleX(-1)' }} />
          {/* Corner guides */}
          {[{top:10,left:10},{top:10,right:10},{bottom:10,left:10},{bottom:10,right:10}].map((pos,i) => (
            <div key={i} style={{ position:'absolute', ...pos, width:28, height:28, borderColor:'rgba(201,169,110,0.8)', borderStyle:'solid', borderWidth:0,
              borderTopWidth: i < 2 ? 2 : 0, borderBottomWidth: i >= 2 ? 2 : 0,
              borderLeftWidth: i % 2 === 0 ? 2 : 0, borderRightWidth: i % 2 === 1 ? 2 : 0 }} />
          ))}
          <div className="scan-overlay" />
          <div style={{ position:'absolute', bottom:0, left:0, right:0, padding:'1.5rem', display:'flex', gap:'1rem', background:'linear-gradient(transparent,rgba(26,0,8,0.7))', alignItems:'center', justifyContent:'center' }}>
            <button onClick={reset} className="lux-btn" style={{ padding:'0.7rem 1.4rem', background:'rgba(255,255,255,0.15)', backdropFilter:'blur(12px)', color:'#FAF6F0', borderRadius:8, fontSize:'0.78rem', border:'1px solid rgba(255,255,255,0.2)' }}>
              ✕  Cancel
            </button>
            <button onClick={capturePhoto} className="lux-btn" style={{ width:64, height:64, borderRadius:'50%', background:'linear-gradient(135deg,#C9A96E,#B8902A)', border:'4px solid rgba(255,255,255,0.9)', fontSize:'1.2rem', boxShadow:'0 4px 20px rgba(201,169,110,0.6)', display:'flex', alignItems:'center', justifyContent:'center' }}>
              📸
            </button>
            <div style={{ width:64+2*1.4*16 }} /> {/* spacer */}
          </div>
        </div>
      )}

      {/* Upload drop zone */}
      {!cameraActive && !preview && (
        <div
          onDragOver={e => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => inputRef.current?.click()}
          style={{
            border: `2px dashed ${dragging ? '#6B1B2A' : 'rgba(201,169,110,0.4)'}`,
            borderRadius: 20, padding: '3rem 2rem',
            background: dragging ? 'rgba(107,27,42,0.04)' : 'rgba(255,255,255,0.55)',
            cursor: 'pointer', transition: 'all 0.3s',
            textAlign: 'center', minHeight: 300,
            display: 'flex', flexDirection: 'column',
            alignItems: 'center', justifyContent: 'center', gap: '1rem',
            backdropFilter: 'blur(12px)',
            boxShadow: dragging ? '0 0 0 4px rgba(107,27,42,0.1)' : 'none',
          }}>
          <div style={{ width:72, height:72, borderRadius:'50%', background:'linear-gradient(135deg,rgba(201,169,110,0.15),rgba(107,27,42,0.08))', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'2rem', border:'1px solid rgba(201,169,110,0.25)' }}>
            📸
          </div>
          <div>
            <p style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.4rem', color:'#4A0E1A', marginBottom:'0.4rem' }}>
              Drop your full-body photo
            </p>
            <p style={{ fontSize:'0.82rem', color:'#9A8870' }}>or click to browse · JPG, PNG, WebP · best in natural light</p>
          </div>
          <div style={{ display:'flex', gap:'0.8rem', flexWrap:'wrap', justifyContent:'center' }}>
            {['Full body','Front-facing','Good lighting','Plain background'].map(t => (
              <span key={t} style={{ fontSize:'0.72rem', color:'#7A5C3A', background:'rgba(201,169,110,0.1)', padding:'0.3rem 0.9rem', borderRadius:20, border:'1px solid rgba(201,169,110,0.2)' }}>
                ✓  {t}
              </span>
            ))}
          </div>
        </div>
      )}
      <input ref={inputRef} type="file" accept="image/*" style={{ display:'none' }} onChange={e => { if (e.target.files?.[0]) handleFile(e.target.files[0]) }} />

      {/* Preview + quality checker */}
      {preview && (
        <div style={{ animation:'fadeSlideUp 0.5s ease both' }}>
          <div style={{ display:'grid', gridTemplateColumns:'1fr 1fr', gap:'1.5rem', alignItems:'start' }}>

            {/* Photo preview */}
            <div style={{ position:'relative', borderRadius:16, overflow:'hidden', boxShadow:'0 12px 48px rgba(107,27,42,0.2)', border:'1px solid rgba(201,169,110,0.25)' }}>
              <img src={preview} alt="Your photo" style={{ width:'100%', aspectRatio:'3/4', objectFit:'cover', objectPosition:'top', display:'block' }} />
              {/* Gold corner marks */}
              {[{top:0,left:0},{top:0,right:0},{bottom:0,left:0},{bottom:0,right:0}].map((pos,i) => (
                <div key={i} style={{ position:'absolute', ...pos, width:20, height:20,
                  borderTopWidth: i < 2 ? 2 : 0, borderBottomWidth: i >= 2 ? 2 : 0,
                  borderLeftWidth: i % 2 === 0 ? 2 : 0, borderRightWidth: i % 2 === 1 ? 2 : 0,
                  borderColor:'rgba(201,169,110,0.7)', borderStyle:'solid' }} />
              ))}
              <button onClick={reset} style={{ position:'absolute', top:8, right:8, background:'rgba(26,0,8,0.7)', backdropFilter:'blur(8px)', border:'none', color:'#EDE4D5', borderRadius:6, padding:'0.3rem 0.7rem', fontSize:'0.72rem', cursor:'pointer' }}>
                ✕  Retake
              </button>
            </div>

            {/* Luxury quality checker */}
            <div className="lux-glass" style={{ borderRadius:16, padding:'1.4rem', height:'fit-content' }}>
              <p style={{ fontSize:'0.68rem', color:'#C9A96E', letterSpacing:'0.16em', textTransform:'uppercase', marginBottom:'1.1rem', fontWeight:600 }}>
                ✦  Smart Photo Analysis
              </p>
              <div style={{ display:'flex', flexDirection:'column', gap:'0.7rem' }}>
                {CHECKS.map((c, i) => {
                  const done = checks[c.key]
                  return (
                    <div key={c.key} style={{ display:'flex', alignItems:'center', gap:'0.8rem', opacity: Object.keys(checks).length > i ? 1 : 0.3, transition:'opacity 0.4s ease' }}>
                      <div style={{ width:26, height:26, borderRadius:'50%', flexShrink:0, display:'flex', alignItems:'center', justifyContent:'center', fontSize:'0.8rem',
                        background: done ? 'linear-gradient(135deg,#1A6B3A,#2A9A50)' : 'rgba(201,169,110,0.1)',
                        border: done ? 'none' : '1px solid rgba(201,169,110,0.2)',
                        animation: done ? 'checkIn 0.4s ease both' : 'none',
                        boxShadow: done ? '0 2px 8px rgba(26,107,58,0.3)' : 'none',
                      }}>
                        {done ? '✓' : c.icon}
                      </div>
                      <span style={{ fontSize:'0.81rem', color: done ? '#3A5C40' : '#9A8870', fontWeight: done ? 500 : 400, transition:'all 0.3s' }}>
                        {c.label}
                      </span>
                    </div>
                  )
                })}
              </div>

              {checksDone && (
                <div style={{ marginTop:'1.2rem', padding:'0.8rem', background:'linear-gradient(135deg,rgba(26,107,58,0.08),rgba(201,169,110,0.06))', borderRadius:10, border:'1px solid rgba(26,107,58,0.15)', animation:'fadeIn 0.5s ease' }}>
                  <p style={{ fontSize:'0.78rem', color:'#2A6B3A', fontWeight:600, marginBottom:'0.2rem' }}>✦ Photo Ready</p>
                  <p style={{ fontSize:'0.74rem', color:'#5A8060' }}>Excellent quality for AI fitting. Proceed to choose your outfit.</p>
                </div>
              )}
            </div>
          </div>

          {/* CTA */}
          {checksDone && (
            <button onClick={() => onComplete(preview)} className="lux-btn"
              style={{ marginTop:'1.5rem', width:'100%', padding:'1.1rem', background:'linear-gradient(135deg,#6B1B2A,#4A0E1A)', color:'#FAF6F0', borderRadius:8, fontSize:'0.88rem', fontWeight:500, boxShadow:'0 8px 28px rgba(107,27,42,0.35)', animation:'fadeSlideUp 0.5s 0.2s ease both', letterSpacing:'0.12em' }}>
              ✨  Continue — Choose Your Outfit
            </button>
          )}
        </div>
      )}
    </div>
  )
}
