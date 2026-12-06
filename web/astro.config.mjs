import { defineConfig } from 'astro/config';
import tailwind from '@astrojs/tailwind';

export default defineConfig({
  site: process.env.SITE_URL || 'https://jc-invest-talks-eight.vercel.app',
  output: 'static',
  integrations: [
    tailwind({
      applyBaseStyles: true,
    }),
  ],
  vite: {
    server: {
      fs: {
        allow: ['..'],
      },
    },
  },
});
