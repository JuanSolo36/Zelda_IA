/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        zelda: {
          50: '#fbf7ee',
          100: '#f5ecd6',
          200: '#ebd7ab',
          300: '#dfbc79',
          400: '#d5a14d',
          500: '#c5842f',
          600: '#ab6625',
          700: '#894b21',
          800: '#703c20',
          900: '#5e331d',
          accent: '#10b981', // Zelda green accent
          purple: '#8b5cf6',
          dark: '#0f172a',
          card: '#1e293b',
          border: '#334155'
        }
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'float': 'float 4s ease-in-out infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-6px)' },
        }
      }
    },
  },
  plugins: [],
}
