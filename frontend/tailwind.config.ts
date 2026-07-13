import type { Config } from 'tailwindcss'

export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          50: '#e8edf4',
          100: '#c5d0e3',
          500: '#3a5a8c',
          700: '#1e3a6e',
          900: '#0d1f3c',
        },
      },
    },
  },
  plugins: [],
} satisfies Config
