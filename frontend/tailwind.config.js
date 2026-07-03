/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: '#2F4BF6',
          dark: '#1E2A78',
          light: '#EEF1FF',
        },
        surface: '#F7F8FC',
        card: '#FFFFFF',
        ink: '#101828',
        'ink-soft': '#667085',
        'ink-faint': '#98A2B3',
        line: '#EAECF0',
        success: '#12B76A',
        'success-bg': '#ECFDF3',
        warning: '#F79009',
        'warning-bg': '#FFFAEB',
        danger: '#F04438',
        'danger-bg': '#FEF3F2',
        violet: '#7A5AF8',
        'violet-bg': '#F4F3FF',
        nba: {
          50: '#eef2ff',
          100: '#e0e7ff',
          200: '#c7d2fe',
          300: '#a5b4fc',
          400: '#818cf8',
          500: '#1a5cff',
          600: '#1448cc',
          700: '#1035a0',
          800: '#0c2674',
          900: '#081848',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      borderRadius: {
        card: '16px',
      },
      boxShadow: {
        'card': '0 1px 3px rgba(0,0,0,0.06)',
        'card-hover': '0 4px 12px rgba(0,0,0,0.07)',
        'panel': '0 8px 30px rgba(0,0,0,0.08)',
      },
    },
  },
  plugins: [],
}
