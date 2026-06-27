/**
 * Matsya Mirror — AI Try-On route
 * Calls our own Matsya AI server (port 8001).
 * Falls back to canvas composite signal if server is unreachable.
 */
import { NextRequest, NextResponse } from 'next/server'
import fs   from 'fs'
import path from 'path'

export const maxDuration = 120

const AI_URL = process.env.MATSYA_AI_URL || 'http://localhost:8001'

function toBase64(filePath: string): string | null {
  try {
    const buf  = fs.readFileSync(filePath)
    const ext  = filePath.split('.').pop()?.toLowerCase() ?? 'jpg'
    const mime = ext === 'png' ? 'image/png' : 'image/jpeg'
    return `data:${mime};base64,${buf.toString('base64')}`
  } catch { return null }
}

export async function POST(req: NextRequest) {
  const { userImageBase64, garmentImagePath } = await req.json()

  const garmentFull = path.join(process.cwd(), 'public', garmentImagePath)
  const garmentB64  = toBase64(garmentFull)

  if (!garmentB64) {
    return NextResponse.json({ status: 'fallback', error: 'Garment file not found' })
  }

  if (!userImageBase64) {
    return NextResponse.json({ status: 'fallback', error: 'No user image provided' })
  }

  try {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 115_000)

    const res = await fetch(`${AI_URL}/tryon`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({
        person_image:  userImageBase64,
        garment_image: garmentB64,
      }),
      signal: controller.signal,
    })
    clearTimeout(timer)

    if (!res.ok) {
      const text = await res.text()
      throw new Error(`AI server ${res.status}: ${text.slice(0, 200)}`)
    }

    const data = await res.json() as { result_image: string; time_ms: number }
    console.log(`[matsya-ai] done in ${data.time_ms}ms`)

    return NextResponse.json({
      status:    'done',
      resultUrl: `data:image/jpeg;base64,${data.result_image}`,
      time_ms:   data.time_ms,
    })

  } catch (err: any) {
    if (err?.name === 'AbortError') {
      console.error('[matsya-ai] timeout after 115s')
    } else {
      console.error('[matsya-ai] error:', err?.message)
    }
    return NextResponse.json({ status: 'fallback', error: err?.message })
  }
}
