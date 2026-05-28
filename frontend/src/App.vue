<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'

import AppShell from './components/layout/AppShell.vue'
import { useAuthStore } from './stores/auth'

const route = useRoute()
const auth = useAuthStore()

const showShell = computed(() => route.name !== 'login' && auth.isAuthenticated)
</script>

<template>
  <AppShell v-if="showShell" />

  <RouterView v-else />
</template>
