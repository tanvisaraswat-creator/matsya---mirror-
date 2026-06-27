'use client'
import Link from 'next/link'

export default function Home() {
  return (
    <main style={{ minHeight: '100vh', background: 'linear-gradient(145deg, #FAF6F0, #F5EFE4)', fontFamily: "'Jost', sans-serif" }}>

      {/* NAV */}
      <nav style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1.2rem 4rem', borderBottom: '1px solid rgba(201,169,110,0.2)', background: 'rgba(250,246,240,0.9)', backdropFilter: 'blur(20px)', position: 'sticky', top: 0, zIndex: 100 }}>
        <div style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: '1.5rem', fontWeight: 600, color: '#6B1B2A' }}>
          Matsya <span style={{ color: '#C9A96E' }}>Fashion</span>
        </div>
        <Link href="/mirror" style={{ background: '#6B1B2A', color: '#FAF6F0', padding: '0.7rem 2rem', borderRadius: '2px', textDecoration: 'none', fontSize: '0.8rem', letterSpacing: '0.1em', textTransform: 'uppercase', fontWeight: 500 }}>
          Try Mirror
        </Link>
      </nav>

      {/* HERO */}
      <section style={{ padding: '8rem 4rem 6rem', maxWidth: '1100px', margin: '0 auto' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(201,169,110,0.1)', border: '1px solid rgba(201,169,110,0.3)', padding: '0.4rem 1.2rem', borderRadius: '20px', marginBottom: '2rem' }}>
          <span style={{ width: 7, height: 7, borderRadius: '50%', background: '#C9A96E', display: 'inline-block', animation: 'pulse 2s infinite' }}></span>
          <span style={{ fontSize: '0.72rem', letterSpacing: '0.15em', textTransform: 'uppercase', color: '#7A5C3A' }}>AI Research Preview · Luxury Fashion Tech</span>
        </div>

        <h1 style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: 'clamp(3.5rem, 6vw, 5.5rem)', fontWeight: 300, lineHeight: 1.05, color: '#4A0E1A', marginBottom: '1rem' }}>
          Matsya<br /><em style={{ color: '#C9A96E', fontWeight: 400 }}>Mirror</em>
        </h1>
        <p style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: '1.4rem', fontStyle: 'italic', color: '#7A5C3A', marginBottom: '1.5rem' }}>
          AI Virtual Trial Room
        </p>
        <p style={{ fontSize: '1rem', color: '#5A4535', maxWidth: '500px', lineHeight: 1.8, marginBottom: '2.5rem' }}>
          Upload your real photo. Our AI maps any outfit onto your actual body, face, and proportions — preserving your identity with cinematic photorealism.
        </p>

        <div style={{ display: 'flex', gap: '1rem' }}>
          <Link href="/mirror" style={{ background: 'linear-gradient(135deg, #6B1B2A, #4A0E1A)', color: '#FAF6F0', padding: '1rem 2.5rem', borderRadius: '2px', textDecoration: 'none', fontSize: '0.82rem', fontWeight: 500, letterSpacing: '0.1em', textTransform: 'uppercase', boxShadow: '0 4px 20px rgba(107,27,42,0.3)' }}>
            ✨ Open AI Mirror
          </Link>
          <a href="/api/docs" target="_blank" rel="noopener noreferrer" style={{ background: 'transparent', color: '#6B1B2A', border: '1px solid #6B1B2A', padding: '1rem 2.5rem', borderRadius: '2px', textDecoration: 'none', fontSize: '0.82rem', fontWeight: 500, letterSpacing: '0.1em', textTransform: 'uppercase' }}>
            API Docs
          </a>
        </div>
      </section>

      {/* FEATURE CARDS */}
      <section style={{ padding: '4rem', background: 'rgba(237,228,213,0.3)' }}>
        <div style={{ maxWidth: '1100px', margin: '0 auto' }}>
          <p style={{ fontSize: '0.72rem', letterSpacing: '0.2em', textTransform: 'uppercase', color: '#C9A96E', marginBottom: '0.8rem' }}>— Platform Features</p>
          <h2 style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: '2.5rem', fontWeight: 300, color: '#4A0E1A', marginBottom: '2.5rem' }}>
            Built for <em style={{ color: '#C9A96E' }}>Luxury at Scale</em>
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1.5rem' }}>
            {[
              { icon: '🪞', title: 'AI Virtual Try-On', desc: 'Photorealistic outfit mapping with IDM-VTON diffusion model.' },
              { icon: '👤', title: 'Identity Preserved', desc: 'Your real face, body, and skin tone — unchanged in every result.' },
              { icon: '✨', title: 'HD Enhancement', desc: 'RealESRGAN 4x upscaling for cinema-quality fashion photography.' },
              { icon: '🎬', title: 'Outfit Animation', desc: 'AnimateDiff brings your outfit to life with natural fabric movement.' },
              { icon: '🥻', title: 'Indian Ethnic Wear', desc: 'Fine-tuned on sarees, lehengas, kurtis, and embroidered fabrics.' },
              { icon: '📐', title: 'AI Size Guidance', desc: 'Smart size recommendation based on your body measurements.' },
            ].map((f, i) => (
              <div key={i} style={{ background: 'rgba(255,255,255,0.7)', border: '1px solid rgba(201,169,110,0.15)', borderRadius: '16px', padding: '1.8rem', transition: 'all 0.3s' }}>
                <div style={{ fontSize: '1.8rem', marginBottom: '1rem' }}>{f.icon}</div>
                <h3 style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: '1.15rem', fontWeight: 600, color: '#4A0E1A', marginBottom: '0.5rem' }}>{f.title}</h3>
                <p style={{ fontSize: '0.85rem', color: '#9A8870', lineHeight: 1.7 }}>{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer style={{ background: '#1A0008', color: '#FAF6F0', padding: '3rem 4rem', textAlign: 'center' }}>
        <p style={{ fontFamily: "'Cormorant Garamond', serif", fontSize: '1.5rem', color: '#C9A96E', fontStyle: 'italic', marginBottom: '0.5rem' }}>Matsya Fashion</p>
        <p style={{ fontSize: '0.8rem', color: 'rgba(255,255,255,0.4)' }}>See It. Try It. Love It. — AI Virtual Trial Room</p>
      </footer>

      <style>{`@keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:0.5;transform:scale(1.4)} }`}</style>
    </main>
  )
}
