'use client'
import { useState } from 'react'

const OUTFITS = [
  { id:1, name:'Royal Blue Anarkali',  category:'Anarkali', price:12800, color:'#1A3A8B', brand:'Matsya Ethnic',  imagePath:'garments/blue-anarkali.jpg',   desc:'Floor-length royal blue anarkali with silver thread embroidery.',  fabric:'Pure Georgette', occasion:'Festive · Reception', fit:'Straight Fit', note:'The deep blue silhouette creates an elongating effect.' },
  { id:2, name:'Teal Silk Lehenga',    category:'Lehenga',  price:22500, color:'#1A6B6B', brand:'Matsya Luxe',    imagePath:'garments/teal-lehenga.jpg',    desc:'Teal silk lehenga with silver sequin embroidery and net dupatta.',  fabric:'Pure Silk + Net', occasion:'Wedding · Reception', fit:'Flared', note:'Intricate sequin work catches light beautifully.' },
  { id:3, name:'Champagne Drape Saree',category:'Saree',    price:19800, color:'#C9A96E', brand:'Matsya Bridal',  imagePath:'garments/champagne-saree.jpg', desc:'Ivory champagne georgette drape saree with gold blouse.',          fabric:'Georgette', occasion:'Cocktail · Wedding', fit:'Draped', note:'Timeless ivory champagne — works for every event.' },
  { id:4, name:'Emerald Green Suit',   category:'Salwar',   price:8400,  color:'#1A6B3A', brand:'Matsya Festive', imagePath:'garments/green-salwar.jpg',    desc:'Emerald green heavily embroidered suit with teal dupatta.',        fabric:'Cotton Silk', occasion:'Festive · Casual Luxe', fit:'Semi-Fitted', note:'Vibrant emerald flatters warm skin tones.' },
  { id:5, name:'Gold Bridal Lehenga',  category:'Lehenga',  price:48000, color:'#B8902A', brand:'Matsya Bridal',  imagePath:'garments/gold-lehenga.jpg',    desc:'Gold full-coverage bridal lehenga with heavy zari embellishment.', fabric:'Banarasi Silk', occasion:'Bridal · Wedding', fit:'Full Flare', note:'Statement gold zari — designed for the main ceremony.' },
  { id:6, name:'Peach Silk Lehenga',   category:'Lehenga',  price:28000, color:'#D4835A', brand:'Matsya Luxe',    imagePath:'garments/peach-lehenga.jpg',   desc:'Peach raw silk lehenga with hot pink dupatta and gold embroidery.', fabric:'Raw Silk', occasion:'Mehendi · Reception', fit:'Flared', note:'Soft peach with pink contrast — made for mehendi functions.' },
  { id:7, name:'Teal Sharara Set',     category:'Sharara',  price:9600,  color:'#1A9A9A', brand:'Matsya Festive', imagePath:'garments/teal-sharara.jpg',    desc:'Teal printed sharara set with gold block print kurti.',           fabric:'Chanderi Silk', occasion:'Festive · Casual', fit:'Wide Leg', note:'Contemporary sharara silhouette — effortlessly elegant.' },
  { id:8, name:'Blush Pink Anarkali',  category:'Anarkali', price:11200, color:'#D4899A', brand:'Matsya Ethnic',  imagePath:'garments/pink-anarkali.jpg',   desc:'Blush pink anarkali with floral embroidery and palazzo.',          fabric:'Net + Inner', occasion:'Festive · Sangeet', fit:'Straight Flare', note:'Blush pink works beautifully under indoor lighting.' },
]

const CATEGORIES = ['All', 'Lehenga', 'Saree', 'Anarkali', 'Sharara', 'Salwar']

const EVENT_MODES = [
  { key:'all',       label:'All Occasions', emoji:'✦' },
  { key:'wedding',   label:'Wedding',       emoji:'💍' },
  { key:'festive',   label:'Festive',       emoji:'🪔' },
  { key:'reception', label:'Reception',     emoji:'🥂' },
  { key:'mehendi',   label:'Mehendi',       emoji:'🌿' },
  { key:'sangeet',   label:'Sangeet',       emoji:'🎶' },
  { key:'cocktail',  label:'Cocktail',      emoji:'✨' },
]

const EVENT_COLORS: Record<string,string> = {
  wedding:'#4A0E1A', festive:'#7A3A10', reception:'#1A3A6B',
  mehendi:'#2A5A20', sangeet:'#6B2A4A', cocktail:'#2A1A6B', all:'#4A0E1A',
}

const FILTER_TRAY = [
  { key:'outfit',    label:'Outfits',     emoji:'👗' },
  { key:'hair',      label:'Hair Color',  emoji:'💇' },
  { key:'shoes',     label:'Shoes',       emoji:'👠' },
  { key:'jewellery', label:'Jewellery',   emoji:'💎' },
  { key:'dupatta',   label:'Dupatta',     emoji:'🧣' },
  { key:'makeup',    label:'Makeup Tone', emoji:'💄' },
  { key:'lighting',  label:'Lighting',    emoji:'💡' },
]

const HAIR_OPTIONS  = ['Natural Brown','Soft Black','Burgundy','Chocolate','Caramel','Bridal Brown']
const SHOE_OPTIONS  = ['Nude Heels','Gold Juttis','Beige Sandals','Bridal Heels','Festive Flats']
const JEWEL_OPTIONS = ['Gold Polki','Kundan Set','Pearl Drop','Diamond Statement','Temple Jewellery']
const MAKEUP_OPTIONS = ['Natural Glow','Dewy Rose','Berry Luxe','Classic Red','Nude Beige']
const LIGHT_OPTIONS = ['Studio Warm','Soft Daylight','Candle Glow','Magazine Flash','Golden Hour']

export default function OutfitCatalog({ onSelect, onBack }: { onSelect: (outfit: any) => void; onBack: () => void }) {
  const [catFilter,    setCatFilter]    = useState('All')
  const [eventMode,    setEventMode]    = useState('all')
  const [selected,     setSelected]     = useState<number | null>(null)
  const [activeTray,   setActiveTray]   = useState('outfit')
  const [hairChoice,   setHairChoice]   = useState<string|null>(null)
  const [shoeChoice,   setShoeChoice]   = useState<string|null>(null)
  const [jewelChoice,  setJewelChoice]  = useState<string|null>(null)
  const [makeupChoice, setMakeupChoice] = useState<string|null>(null)
  const [lightChoice,  setLightChoice]  = useState<string|null>(null)
  const [hovered,      setHovered]      = useState<number|null>(null)

  const filtered = catFilter === 'All' ? OUTFITS : OUTFITS.filter(o => o.category === catFilter)
  const selectedOutfit = OUTFITS.find(o => o.id === selected)
  const accent = EVENT_COLORS[eventMode] || '#4A0E1A'

  const trayOptions: Record<string, {items:string[], chosen:string|null, set:(v:string)=>void}> = {
    hair:      { items: HAIR_OPTIONS,   chosen: hairChoice,   set: setHairChoice },
    shoes:     { items: SHOE_OPTIONS,   chosen: shoeChoice,   set: setShoeChoice },
    jewellery: { items: JEWEL_OPTIONS,  chosen: jewelChoice,  set: setJewelChoice },
    makeup:    { items: MAKEUP_OPTIONS, chosen: makeupChoice, set: setMakeupChoice },
    lighting:  { items: LIGHT_OPTIONS,  chosen: lightChoice,  set: setLightChoice },
  }

  const handleSelect = () => {
    if (!selectedOutfit) return
    onSelect({ ...selectedOutfit, hairChoice, shoeChoice, jewelChoice, eventMode })
  }

  return (
    <div style={{ animation:'fadeSlideUp 0.5s ease both' }}>

      {/* Heading */}
      <div style={{ marginBottom:'1.5rem' }}>
        <p style={{ fontSize:'0.72rem', color:'#C9A96E', letterSpacing:'0.18em', textTransform:'uppercase', marginBottom:'0.4rem' }}>
          Step 02 — Style Selection
        </p>
        <h2 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'2.8rem', fontWeight:300, color:'#4A0E1A', lineHeight:1.15 }}>
          Dress for the<br />
          <em style={{ color:'#C9A96E' }}>occasion</em>
        </h2>
      </div>

      {/* Event Mode Selector */}
      <div style={{ marginBottom:'1.5rem' }}>
        <p style={{ fontSize:'0.68rem', color:'#9A8870', letterSpacing:'0.14em', textTransform:'uppercase', marginBottom:'0.7rem' }}>Occasion</p>
        <div className="filter-tray">
          {EVENT_MODES.map(e => (
            <button key={e.key} className={`filter-chip ${eventMode === e.key ? 'active' : ''}`}
              onClick={() => setEventMode(e.key)}
              style={eventMode === e.key ? { background:`linear-gradient(135deg,${accent},${accent}cc)` } : {}}>
              {e.emoji}  {e.label}
            </button>
          ))}
        </div>
      </div>

      {/* Snapchat-style Filter Tray */}
      <div style={{ background:'rgba(255,255,255,0.65)', border:'1px solid rgba(201,169,110,0.15)', borderRadius:16, padding:'1rem 1.2rem', marginBottom:'1.5rem', backdropFilter:'blur(16px)' }}>
        <p style={{ fontSize:'0.68rem', color:'#9A8870', letterSpacing:'0.14em', textTransform:'uppercase', marginBottom:'0.8rem' }}>Filter By</p>
        <div className="filter-tray" style={{ marginBottom:'0.8rem', paddingBottom:'0' }}>
          {FILTER_TRAY.map(f => (
            <button key={f.key} className={`filter-chip ${activeTray === f.key ? 'active' : ''}`}
              onClick={() => setActiveTray(f.key)}>
              {f.emoji}  {f.label}
            </button>
          ))}
        </div>

        {/* Tray sub-options */}
        {activeTray === 'outfit' && (
          <div style={{ display:'flex', gap:'0.5rem', flexWrap:'wrap', paddingTop:'0.6rem', borderTop:'1px solid rgba(201,169,110,0.1)' }}>
            {CATEGORIES.map(cat => (
              <button key={cat} className={`filter-chip ${catFilter === cat ? 'active' : ''}`}
                onClick={() => setCatFilter(cat)} style={{ fontSize:'0.74rem', padding:'0.35rem 0.9rem' }}>
                {cat}
              </button>
            ))}
          </div>
        )}

        {activeTray !== 'outfit' && activeTray !== 'dupatta' && trayOptions[activeTray] && (
          <div style={{ paddingTop:'0.6rem', borderTop:'1px solid rgba(201,169,110,0.1)' }}>
            <p style={{ fontSize:'0.72rem', color:'#9A8870', marginBottom:'0.5rem', fontStyle:'italic' }}>
              {activeTray === 'hair' ? 'Mock preview — hair shade applied on result' :
               activeTray === 'shoes' ? 'Styling note added to your look' :
               activeTray === 'jewellery' ? 'Jewellery suggestion added' :
               activeTray === 'makeup' ? 'Makeup tone noted for styling' : 'Lighting mood applied'}
            </p>
            <div style={{ display:'flex', gap:'0.5rem', flexWrap:'wrap' }}>
              {trayOptions[activeTray].items.map(item => {
                const chosen = trayOptions[activeTray].chosen === item
                return (
                  <button key={item} onClick={() => trayOptions[activeTray].set(chosen ? null! : item)}
                    className={`filter-chip ${chosen ? 'active' : ''}`}
                    style={{ fontSize:'0.74rem', padding:'0.35rem 0.9rem' }}>
                    {chosen ? '✓ ' : ''}{item}
                  </button>
                )
              })}
            </div>
          </div>
        )}

        {activeTray === 'dupatta' && (
          <div style={{ paddingTop:'0.6rem', borderTop:'1px solid rgba(201,169,110,0.1)' }}>
            <p style={{ fontSize:'0.74rem', color:'#7A5C3A', fontStyle:'italic' }}>Dupatta styling previewed with AI result where outfit includes one.</p>
          </div>
        )}
      </div>

      {/* Outfit Grid */}
      <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fill, minmax(220px, 1fr))', gap:'1.2rem', marginBottom:'1.5rem' }}>
        {filtered.map(outfit => {
          const isSelected = selected === outfit.id
          const isHovered  = hovered  === outfit.id
          return (
            <div key={outfit.id}
              className="lux-card"
              onClick={() => setSelected(outfit.id)}
              onMouseEnter={() => setHovered(outfit.id)}
              onMouseLeave={() => setHovered(null)}
              style={{ overflow:'hidden', cursor:'pointer', position:'relative',
                border: isSelected ? `2px solid ${accent}` : '1px solid rgba(201,169,110,0.18)',
                transform: isSelected ? 'scale(1.02)' : isHovered ? 'translateY(-4px)' : 'none',
                boxShadow: isSelected ? `0 12px 40px ${accent}33` : isHovered ? '0 12px 36px rgba(107,27,42,0.14)' : '0 4px 16px rgba(107,27,42,0.06)',
                transition:'all 0.28s cubic-bezier(0.4,0,0.2,1)',
              }}>

              {/* Image */}
              <div style={{ height:280, background:`linear-gradient(160deg,#FAF6F0,${outfit.color}18)`, position:'relative', overflow:'hidden' }}>
                <img src={`/${outfit.imagePath}`} alt={outfit.name}
                  style={{ width:'100%', height:'100%', objectFit:'contain', objectPosition:'center', display:'block', padding:4,
                    transition:'transform 0.5s ease', transform: isHovered ? 'scale(1.04)' : 'scale(1)' }}
                  onError={e => { (e.target as HTMLImageElement).style.display='none' }} />

                {/* Selected checkmark */}
                {isSelected && (
                  <div style={{ position:'absolute', top:10, right:10, width:30, height:30, borderRadius:'50%', background:`linear-gradient(135deg,${accent},${accent}aa)`, color:'#FAF6F0', display:'flex', alignItems:'center', justifyContent:'center', fontSize:'0.85rem', fontWeight:700, boxShadow:`0 2px 10px ${accent}55`, animation:'checkIn 0.3s ease' }}>
                    ✓
                  </div>
                )}

                {/* Bridal badge */}
                {outfit.brand.includes('Bridal') && (
                  <div style={{ position:'absolute', top:10, left:10, background:'linear-gradient(135deg,#C9A96E,#B8902A)', color:'#FAF6F0', fontSize:'0.6rem', padding:'0.2rem 0.6rem', borderRadius:12, letterSpacing:'0.08em', textTransform:'uppercase', fontWeight:600 }}>
                    ✦ Bridal
                  </div>
                )}

                {/* Shimmer on hover */}
                {isHovered && (
                  <div style={{ position:'absolute', inset:0, background:'linear-gradient(135deg,transparent 40%,rgba(201,169,110,0.08) 50%,transparent 60%)', backgroundSize:'200% 100%', animation:'luxSlide 1.2s linear infinite', pointerEvents:'none' }} />
                )}
              </div>

              {/* Card body */}
              <div style={{ padding:'0.9rem 1rem' }}>
                <p style={{ fontSize:'0.65rem', color:'#C9A96E', letterSpacing:'0.1em', textTransform:'uppercase', marginBottom:'0.2rem' }}>{outfit.brand}</p>
                <h3 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.05rem', fontWeight:600, color:'#4A0E1A', marginBottom:'0.3rem', lineHeight:1.3 }}>
                  {outfit.name}
                </h3>
                <p style={{ fontSize:'0.72rem', color:'#9A8870', marginBottom:'0.5rem', lineHeight:1.4 }}>{outfit.fabric}</p>
                <div style={{ display:'flex', justifyContent:'space-between', alignItems:'center' }}>
                  <p style={{ fontSize:'0.92rem', fontWeight:600, color:'#6B1B2A', fontFamily:"'Cormorant Garamond',serif" }}>
                    ₹{outfit.price.toLocaleString('en-IN')}
                  </p>
                  <span style={{ fontSize:'0.65rem', color:'#9A8870', background:'rgba(201,169,110,0.1)', padding:'0.15rem 0.5rem', borderRadius:10 }}>
                    {outfit.category}
                  </span>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Selected outfit detail card */}
      {selectedOutfit && (
        <div className="lux-glass" style={{ borderRadius:16, padding:'1.4rem 1.6rem', marginBottom:'1.5rem', animation:'fadeSlideUp 0.4s ease both' }}>
          <div style={{ display:'flex', gap:'1.2rem', alignItems:'flex-start' }}>
            <div style={{ width:80, height:80, borderRadius:12, overflow:'hidden', border:'1px solid rgba(201,169,110,0.2)', flexShrink:0, background:`linear-gradient(135deg,#FAF6F0,${selectedOutfit.color}18)` }}>
              <img src={`/${selectedOutfit.imagePath}`} alt={selectedOutfit.name} style={{ width:'100%', height:'100%', objectFit:'contain', display:'block' }} />
            </div>
            <div style={{ flex:1 }}>
              <p style={{ fontSize:'0.65rem', color:'#C9A96E', letterSpacing:'0.1em', textTransform:'uppercase', marginBottom:'0.2rem' }}>{selectedOutfit.brand}</p>
              <h3 style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.3rem', fontWeight:600, color:'#4A0E1A', marginBottom:'0.3rem' }}>{selectedOutfit.name}</h3>
              <p style={{ fontSize:'0.79rem', color:'#7A5C3A', lineHeight:1.5, marginBottom:'0.6rem' }}>{selectedOutfit.desc}</p>
              <div style={{ display:'flex', gap:'0.5rem', flexWrap:'wrap' }}>
                {[selectedOutfit.fabric, selectedOutfit.fit, selectedOutfit.occasion].map(tag => (
                  <span key={tag} style={{ fontSize:'0.68rem', color:'#6B3A20', background:'rgba(201,169,110,0.12)', padding:'0.2rem 0.6rem', borderRadius:12, border:'1px solid rgba(201,169,110,0.2)' }}>
                    {tag}
                  </span>
                ))}
              </div>
            </div>
            <div style={{ textAlign:'right', flexShrink:0 }}>
              <p style={{ fontFamily:"'Cormorant Garamond',serif", fontSize:'1.5rem', fontWeight:600, color:'#6B1B2A' }}>
                ₹{selectedOutfit.price.toLocaleString('en-IN')}
              </p>
              <div style={{ display:'flex', gap:2, marginTop:'0.3rem', justifyContent:'flex-end' }}>
                {[...Array(5)].map((_,i) => <span key={i} style={{ color: i < 4 ? '#C9A96E' : '#EDE4D5', fontSize:'0.75rem' }}>★</span>)}
              </div>
            </div>
          </div>

          {/* Styling note */}
          <div style={{ marginTop:'1rem', paddingTop:'1rem', borderTop:'1px solid rgba(201,169,110,0.15)', display:'flex', gap:'0.6rem', alignItems:'flex-start' }}>
            <span style={{ fontSize:'1rem', flexShrink:0 }}>✦</span>
            <p style={{ fontSize:'0.82rem', color:'#5A3A25', fontStyle:'italic', lineHeight:1.6 }}>
              "{selectedOutfit.note} {hairChoice ? `Styled with ${hairChoice} hair.` : ''} {eventMode !== 'all' ? `Perfect for ${eventMode} occasion.` : ''}"
            </p>
          </div>
        </div>
      )}

      {/* Actions */}
      <div style={{ display:'flex', gap:'1rem' }}>
        <button onClick={onBack} className="lux-btn"
          style={{ padding:'0.9rem 1.8rem', background:'transparent', border:'1px solid rgba(107,27,42,0.3)', color:'#6B1B2A', borderRadius:8, fontSize:'0.8rem', fontWeight:500 }}>
          ← Back
        </button>
        <button onClick={handleSelect} disabled={!selected} className="lux-btn"
          style={{ flex:1, padding:'0.9rem', background: selected ? 'linear-gradient(135deg,#6B1B2A,#4A0E1A)' : '#EDE4D5', color: selected ? '#FAF6F0' : '#9A8870', borderRadius:8, fontSize:'0.85rem', fontWeight:500, boxShadow: selected ? '0 8px 28px rgba(107,27,42,0.35)' : 'none', cursor: selected ? 'pointer' : 'not-allowed' }}>
          {selected ? '🪞  Fit This Outfit On Me' : 'Select an outfit to continue'}
        </button>
      </div>
    </div>
  )
}
