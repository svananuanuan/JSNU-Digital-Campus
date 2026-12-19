import { defineConfig } from 'vite'
export default defineConfig({
  base: './',
  build: { rollupOptions: { output: {
    manualChunks(id) {
      if (id.includes('/node_modules/three/build/three.core')) return 'three-core'
      if (id.includes('/node_modules/three/build/')) return 'three-renderer'
      if (id.includes('/node_modules/three/')) return 'three-loaders'
      if (id.includes('/node_modules/hls.js/')) return 'film'
    }
  }}}
})
