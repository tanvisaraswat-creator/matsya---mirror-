import { NextRequest, NextResponse } from 'next/server'
import fs from 'fs'
import path from 'path'

export const maxDuration = 60

function toBase64(filePath: string): string | null {
  try {
    const buf = fs.readFileSync(filePath)
    const ext = filePath.split('.').pop()?.toLowerCase() ?? 'jpg'
    const mime = ext === 'png' ? 'image/png' : 'image/jpeg'
    return `data:${mime};base64,${buf.toString('base64')}`
  } catch { return null }
}

// Lightweight fast model — OOTDiffusion (much faster cold start than IDM-VTON)
const FAST_MODEL = 'levihsu/ootdiffusion'

export async function POST(req: NextRequest) {
  try {
    const { userImageBase64, garmentImagePath, garmentDesc } = await req.json()

    const token = process.env.REPLICATE_API_TOKEN
    const garmentFull = path.join(process.cwd(), 'public', garmentImagePath)
    const garmentB64  = toBase64(garmentFull)

    if (!token || token === 'paste_your_token_here') {
      return NextResponse.json({ resultUrl: garmentB64, mock: true })
    }
    if (!garmentB64) {
      return NextResponse.json({ resultUrl: null, mock: true, error: 'Garment image not found' })
    }

    // ── Try OOTDiffusion (fast, ~20–30s) ─────────────────────────────────
    try {
      const ootdRes = await fetch('https://api.replicate.com/v1/models/levihsu/ootdiffusion/predictions', {
        method: 'POST',
        headers: { Authorization: `Token ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          input: {
            cloth_image:  garmentB64,
            model_image:  userImageBase64,
            category:     'upperbody',
            n_steps:      20,
            scale:        2,
            seed:         42,
          },
        }),
      })
      const ootd = await ootdRes.json()
      console.log('[ootd created]', ootd?.id, ootd?.status, ootd?.error)

      if (ootd?.id) {
        const result = await pollWithTimeout(ootd.id, token, 45_000)
        if (result) return NextResponse.json({ resultUrl: result })
      }
    } catch (e) {
      console.log('[ootd failed, trying IDM-VTON]', e)
    }

    // ── Fallback: IDM-VTON ────────────────────────────────────────────────
    try {
      const idmRes = await fetch('https://api.replicate.com/v1/predictions', {
        method: 'POST',
        headers: { Authorization: `Token ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          version: '906425dbca90663ff5427624839572cc56ea7d380343d13e2a4c4b09d3f0c30f',
          input: {
            human_img:       userImageBase64,
            garm_img:        garmentB64,
            garment_des:     garmentDesc ?? 'Indian ethnic wear',
            is_checked:      true,
            is_checked_crop: false,
            denoise_steps:   20,
            seed:            42,
          },
        }),
      })
      const idm = await idmRes.json()
      console.log('[idm created]', idm?.id, idm?.error)

      if (idm?.id) {
        const result = await pollWithTimeout(idm.id, token, 45_000)
        if (result) return NextResponse.json({ resultUrl: result })
      }
    } catch (e) {
      console.log('[idm failed]', e)
    }

    // ── All failed — return garment as preview ────────────────────────────
    return NextResponse.json({ resultUrl: garmentB64, mock: true, error: 'AI timed out — showing outfit preview' })

  } catch (err: any) {
    console.error('[tryon error]', err)
    return NextResponse.json({ error: err.message, mock: true, resultUrl: null }, { status: 500 })
  }
}

async function pollWithTimeout(id: string, token: string, timeoutMs: number): Promise<string | null> {
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    await new Promise(r => setTimeout(r, 3000))
    try {
      const res  = await fetch(`https://api.replicate.com/v1/predictions/${id}`, {
        headers: { Authorization: `Token ${token}` },
      })
      const data = await res.json()
      console.log(`[poll] id=${id} status=${data.status}`)
      if (data.status === 'succeeded') return data.output?.[0] ?? null
      if (data.status === 'failed' || data.status === 'canceled') return null
    } catch { break }
  }
  return null
}
