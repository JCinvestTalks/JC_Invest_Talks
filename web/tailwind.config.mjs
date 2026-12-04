import typography from '@tailwindcss/typography';

/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{astro,html,js,jsx,md,mdx,svelte,ts,tsx,vue}'],
  theme: {
    extend: {
      colors: {
        espresso: {
          950: '#1E130C',
          900: '#2C1B12',
          800: '#3D261A',
          700: '#523525',
        },
        sand: {
          50: '#F5EFE6',
          100: '#EDE3D5',
          200: '#DECBB5',
          300: '#C9AE90',
          600: '#8C6D4F',
          700: '#6B513B',
        },
        gold: {
          300: '#E5C78B',
          400: '#D4AF5F',
          500: '#C59B48',
          600: '#A67C2E',
        },
        paper: '#FAF6F0',
        surface: '#FFFDF9',
        ink: '#24160E',
        risk: {
          green: '#15803D',
          yellow: '#B45309',
          red: '#B91C1C',
        },
      },
      fontFamily: {
        sans: [
          '"Noto Sans TC"',
          '"Noto Sans SC"',
          '"PingFang HK"',
          '"PingFang TC"',
          '"PingFang SC"',
          '"Microsoft JhengHei"',
          '"Microsoft YaHei"',
          'system-ui',
          'sans-serif',
        ],
        serif: [
          '"Noto Serif TC"',
          '"Noto Serif SC"',
          '"Songti TC"',
          '"Songti SC"',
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
      typography: {
        DEFAULT: {
          css: {
            color: '#3D261A',
            maxWidth: 'none',
            h1: { color: '#24160E' },
            h2: { color: '#24160E' },
            h3: { color: '#24160E' },
            h4: { color: '#2C1B12' },
            strong: { color: '#24160E' },
            a: {
              color: '#A67C2E',
              '&:hover': { color: '#2C1B12' },
            },
            blockquote: {
              color: '#523525',
              borderLeftColor: '#C59B48',
              backgroundColor: '#F5EFE6',
            },
            hr: { borderColor: '#DECBB5' },
            code: {
              color: '#2C1B12',
              backgroundColor: '#EDE3D5',
              padding: '0.15rem 0.35rem',
              borderRadius: '0.25rem',
            },
            'thead th': {
              color: '#24160E',
              borderBottomColor: '#C9AE90',
            },
            'tbody td': {
              borderBottomColor: '#EDE3D5',
            },
          },
        },
      },
    },
  },
  plugins: [typography],
};
