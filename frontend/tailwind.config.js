/** @type {import('tailwindcss').Config} */
// Строгая корпоративная палитра — без ярких цветов, упор на читаемость таблиц
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // основной фон рабочей области
        canvas: '#f5f6f8',
        // sidebar / шапка
        sidebar: '#1f2937',
        sidebarHover: '#374151',
        // акцент (приглушённый корпоративный синий)
        accent: '#1e3a8a',
        accentHover: '#1e40af',
        // строки таблиц
        rowAlt: '#f9fafb',
        rowHover: '#eef2f7',
        // статусы
        statusOk: '#15803d',
        statusWarn: '#a16207',
        statusErr: '#b91c1c',
        statusNeutral: '#475569',
      },
      fontFamily: {
        sans: ['Inter', 'Segoe UI', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Consolas', 'monospace'],
      },
    },
  },
  plugins: [],
};
