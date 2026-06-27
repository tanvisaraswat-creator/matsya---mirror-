import type { Config } from 'tailwindcss'
const config: Config = {
  content: ['./src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        ivory:    '#FAF6F0',
        cream:    '#F5EFE4',
        beige:    '#EDE4D5',
        champagne:'#C9A96E',
        gold:     '#B8902A',
        maroon:   '#6B1B2A',
        'maroon-deep': '#4A0E1A',
        'warm-brown': '#7A5C3A',
      },
      fontFamily: {
        serif: ['Cormorant Garamond', 'Georgia', 'serif'],
        sans:  ['Jost', 'Calibri', 'sans-serif'],
      },
    },
  },
}
export default config
