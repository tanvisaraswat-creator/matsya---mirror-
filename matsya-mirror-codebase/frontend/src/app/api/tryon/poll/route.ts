import { NextRequest, NextResponse } from 'next/server'

export const maxDuration = 20

const HF_SPACE = 'https://yisol-idm-vton.hf.space'

export async function GET(req: NextRequest) {
  const requestId = req.nextUrl.searchParams.get('id')
  const provider  = req.nextUrl.searchParams.get('provider') || 'replicate'

  if (!requestId) return NextResponse.json({ status: 'failed' })

  // ── Poll HuggingFace IDM-VTON directly ────────────────────────────
  if (provider === 'hf-direct') {
    try {
      const res = await fetch(
        `${HF_SPACE}/gradio_api/call/tryon/${requestId}`,
        { signal: AbortSignal.timeout(15000) }
      )

      if (!res.ok) return NextResponse.json({ status: 'pending' })

      // HuggingFace returns Server-Sent Events — parse them
      const text  = await res.text()
      const lines = text.split('\n')

      let eventType = ''
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          eventType = line.slice(7).trim()
        }
        if (line.startsWith('data: ') && eventType === 'complete') {
          try {
            const payload = JSON.parse(line.slice(6))
            // payload[0] is the output image, payload[1] is the masked image
            const imgData = payload[0]
            if (imgData) {
              // Build full URL to the result image
              const imgUrl = imgData.url
                ?? `${HF_SPACE}/gradio_api/file=${imgData.path}`
              console.log('[poll hf-direct] done:', imgUrl)
              return NextResponse.json({ status: 'done', resultUrl: imgUrl })
            }
          } catch (e) {
            console.log('[poll hf-direct] parse error:', e)
          }
        }
        if (line.startsWith('data: ') && eventType === 'error') {
          console.log('[poll hf-direct] error from HF')
          return NextResponse.json({ status: 'failed' })
        }
      }

      // Still processing
      return NextResponse.json({ status: 'pending' })

    } catch (e) {
      console.error('[poll hf-direct error]', e)
      return NextResponse.json({ status: 'pending' })
    }
  }

  // ── Poll local backend job ─────────────────────────────────────────
  if (provider === 'backend') {
    try {
      const res  = await fetch(
        `http://localhost:8000/api/ai-tryon/poll/${requestId}`,
        { signal: AbortSignal.timeout(10000) }
      )
      const data = await res.json()
      if (data.status === 'done')   return NextResponse.json({ status: 'done', resultUrl: data.result_image })
      if (data.status === 'failed') return NextResponse.json({ status: 'failed' })
      return NextResponse.json({ status: 'pending' })
    } catch (e) {
      return NextResponse.json({ status: 'pending' })
    }
  }

  // ── Poll Replicate ─────────────────────────────────────────────────
  const token = process.env.REPLICATE_API_TOKEN
  if (!token) return NextResponse.json({ status: 'failed' })

  try {
    const res  = await fetch(`https://api.replicate.com/v1/predictions/${requestId}`, {
      headers: { 'Authorization': `Token ${token}` },
    })
    const data = await res.json()
    if (data.status === 'succeeded') return NextResponse.json({ status: 'done', resultUrl: data.output?.[0] ?? null })
    if (data.status === 'failed' || data.status === 'canceled') return NextResponse.json({ status: 'failed' })
    return NextResponse.json({ status: 'pending' })
  } catch (err: any) {
    return NextResponse.json({ status: 'failed' })
  }
}
