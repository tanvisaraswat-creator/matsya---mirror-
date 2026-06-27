import { NextRequest, NextResponse } from 'next/server'
import fs from 'fs'
import path from 'path'

export const maxDuration = 30

const HF_SPACE = 'https://yisol-idm-vton.hf.space'

function toBase64(filePath: string): string | null {
  try {
    const buf  = fs.readFileSync(filePath)
    const ext  = filePath.split('.').pop()?.toLowerCase() ?? 'jpg'
    const mime = ext === 'png' ? 'image/png' : 'image/jpeg'
    return `data:${mime};base64,${buf.toString('base64')}`
  } catch { return null }
}

// Upload image to HuggingFace Gradio Space, get back a temp path
async function uploadToHF(imageB64: string): Promise<string> {
  const b64Data = imageB64.includes(',') ? imageB64.split(',')[1] : imageB64
  const buffer  = Buffer.from(b64Data, 'base64')

  const formData = new FormData()
  formData.append(
    'files',
    new Blob([buffer], { type: 'image/jpeg' }),
    'image.jpg'
  )

  const res = await fetch(`${HF_SPACE}/gradio_api/upload`, {
    method: 'POST',
    body:   formData,
    signal: AbortSignal.timeout(20000),
  })

  if (!res.ok) throw new Error(`HF upload failed: ${res.status}`)
  const paths = await res.json()     // returns ["tmp/xxxxx.jpg"]
  return paths[0]
}

export async function POST(req: NextRequest) {
  try {
    const { userImageBase64, garmentImagePath, garmentDesc } = await req.json()

    const garmentFull = path.join(process.cwd(), 'public', garmentImagePath)
    const garmentB64  = toBase64(garmentFull)

    if (!garmentB64) {
      return NextResponse.json({ mock: true, garmentPreview: null })
    }

    // ── OPTION 1: HuggingFace IDM-VTON direct (no backend needed) ────
    try {
      console.log('[submit] Uploading images to HuggingFace IDM-VTON...')

      const [humanPath, garmentPath] = await Promise.all([
        uploadToHF(userImageBase64),
        uploadToHF(garmentB64),
      ])

      console.log('[submit] Images uploaded. Submitting try-on job...')

      const submitRes = await fetch(`${HF_SPACE}/gradio_api/call/tryon`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          data: [
            // Human image (ImageEditor format)
            {
              background: {
                path:      humanPath,
                orig_name: 'human.jpg',
                mime_type: 'image/jpeg',
              },
              layers:    [],
              composite: null,
            },
            // Garment image
            {
              path:      garmentPath,
              orig_name: 'garment.jpg',
              mime_type: 'image/jpeg',
            },
            garmentDesc || 'Indian ethnic outfit',
            true,   // is_checked — auto body masking
            false,  // is_checked_crop
            40,     // denoise_steps — higher = better quality
            42,     // seed
          ],
        }),
        signal: AbortSignal.timeout(20000),
      })

      if (submitRes.ok) {
        const { event_id } = await submitRes.json()
        console.log('[submit] HF job started:', event_id)
        return NextResponse.json({
          requestId:      event_id,
          provider:       'hf-direct',
          garmentPreview: garmentB64,
        })
      }
    } catch (e) {
      console.log('[submit] HF direct failed:', e, '— trying backend...')
    }

    // ── OPTION 2: Local backend → HuggingFace ─────────────────────────
    try {
      const backendRes = await fetch('http://localhost:8000/api/ai-tryon/submit', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_image_b64:    userImageBase64,
          garment_image_b64: garmentB64,
          garment_desc:      garmentDesc || 'Indian ethnic outfit',
        }),
        signal: AbortSignal.timeout(15000),
      })
      if (backendRes.ok) {
        const data = await backendRes.json()
        if (data.job_id) {
          return NextResponse.json({
            requestId:      data.job_id,
            provider:       'backend',
            garmentPreview: garmentB64,
          })
        }
      }
    } catch (e) {
      console.log('[submit] Backend also unavailable — using canvas fallback')
    }

    // ── OPTION 3: Canvas fallback ─────────────────────────────────────
    return NextResponse.json({ mock: true, garmentPreview: garmentB64 })

  } catch (err: any) {
    console.error('[submit error]', err)
    return NextResponse.json({ mock: true, error: err.message }, { status: 500 })
  }
}
