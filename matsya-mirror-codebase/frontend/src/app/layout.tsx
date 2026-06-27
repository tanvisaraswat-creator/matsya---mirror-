import type { Metadata } from 'next'
import { Cormorant_Garamond, Jost } from 'next/font/google'
import './globals.css'
import { QueryProvider } from '@/components/ui/QueryProvider'

const cormorant = Cormorant_Garamond({
  subsets: ['latin'],
  weight: ['300','400','500','600','700'],
  variable: '--font-serif',
})

const jost = Jost({
  subsets: ['latin'],
  weight: ['200','300','400','500','600'],
  variable: '--font-sans',
})

export const metadata: Metadata = {
  title: 'Matsya Mirror — AI Virtual Trial Room',
  description: 'See It. Try It. Love It. — Identity-preserving AI virtual try-on for luxury Indian fashion.',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${cormorant.variable} ${jost.variable}`}>
      <body className="bg-ivory text-maroon-deep font-sans">
        <QueryProvider>{children}</QueryProvider>
      </body>
    </html>
  )
}
