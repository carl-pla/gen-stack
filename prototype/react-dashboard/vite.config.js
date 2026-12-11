import react from '@vitejs/plugin-react';
import {defineConfig} from 'vite';

// Gebaut wird für den Python-Server, der die Dateien unter /neu/ ausliefert.
export default defineConfig(({command}) => ({
  plugins: [react()],
  base: command === 'build' ? '/neu/' : '/',
  build: {outDir: '../../src/brain/dashboard_ui', emptyOutDir: true},
}));
