import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';

const backend={target:'http://127.0.0.1:8000',changeOrigin:true};
export default defineConfig({
  plugins:[react()],
  server:{host:'0.0.0.0',proxy:{
    '/api':backend,
    '/admin':backend,
    '/static':backend,
    // Let Django return 404 instead of rendering the SPA at the retired URL.
    '^/owner-admin(?:/|$)':backend,
  }},
});
