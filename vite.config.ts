import { resolve } from 'node:path';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

// Trois pages HTML : `/` (choix de la langue), `/fr/` et `/en/` (même application).
export default defineConfig({
  plugins: [react()],
  build: {
    // three.js pèse à lui seul environ 700 ko minifié (moins de 350 ko compressé avec le reste).
    chunkSizeWarningLimit: 1400,
    rolldownOptions: {
      input: {
        racine: resolve(import.meta.dirname, 'index.html'),
        fr: resolve(import.meta.dirname, 'fr/index.html'),
        en: resolve(import.meta.dirname, 'en/index.html'),
      },
    },
  },
});
