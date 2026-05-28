import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return
          if (id.includes('/echarts/') || id.includes('/vue-echarts/')) return 'charts'
          if (id.includes('/element-plus/') || id.includes('/@element-plus/')) return 'element-plus'
          if (id.includes('/vue-router/') || id.includes('/pinia/') || id.includes('/vue/')) return 'vue-core'
          if (id.includes('/qrcode/')) return 'qrcode'
        },
      },
    },
  },
  server: {
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        timeout: 10000,
      },
    },
  },
  test: {
    environment: 'jsdom',
  },
})
