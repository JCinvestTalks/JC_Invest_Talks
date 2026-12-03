import typography from '@tailwindcss/typography';

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{astro,html,js,jsx,md,mdx,svelte,ts,tsx,vue}'],
  theme: {
    extend: {
      colors: {
        navy: {
          950: '#0A1424',
          900: '#0F1E36',
          800: '#162A4A',
          700: '#1F3B66',
        },
        paper: '#F7F8FA',
        ink: '#0F172A',
        accent: {
          gold: '#B58A3A',
          goldLight: '#F4ECDC',
        },
        risk: {
          green: '#15803D',
          yellow: '#B45309',
          red: '#B91C1C',
        },
      },
      fontFamily: {
        sans: [
          '"Noto Sans TC"',
          '"PingFang HK"',
          '"PingFang TC"',
          '"Microsoft JhengHei"',
          'system-ui',
          'sans-serif',
        ],
        serif: [
          '"Noto Serif TC"',
          '"Songti TC"',
          'Georgia',
          'serif',
        ],
        mono: [
          '"JetBrains Mono"',
          'ui-monospace',
          'SFMono-Regular',
          'Menlo',
          'monospace',
        ],
      },
    },
  },
  plugins: [typography],
};
