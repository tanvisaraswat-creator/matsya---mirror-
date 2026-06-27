import { NextResponse } from 'next/server'

export async function GET() {
  const FAL_KEY = process.env.FAL_KEY || ''

  if (!FAL_KEY) return NextResponse.json({ error: 'No FAL_KEY in .env.local' })

  try {
    const { fal } = await import('@fal-ai/client')
    fal.config({ credentials: FAL_KEY })

    // Minimal test — tiny 1x1 pixel image
    const testHuman   = 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Camponotus_flavomarginatus_ant.jpg/400px-Camponotus_flavomarginatus_ant.jpg'
    const testGarment = 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a7/Camponotus_flavomarginatus_ant.jpg/400px-Camponotus_flavomarginatus_ant.jpg'

    const result: any = await fal.subscribe('fal-ai/cat-vton', {
      input: { human_image_url: testHuman, garment_image_url: testGarment, cloth_type: 'overall' },
      logs: true,
    })

    return NextResponse.json({ success: true, result })
  } catch (e: any) {
    return NextResponse.json({ success: false, error: e?.message, body: e?.body ?? null })
  }
}
