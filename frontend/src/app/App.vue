<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'

import AppShell from '../shared/components/layout/AppShell.vue'
import { useAuthStore } from '../modules/auth/store'

const route = useRoute()
const auth = useAuthStore()

const showShell = computed(() => route.name !== 'login' && auth.isAuthenticated)
</script>

<template>
  <AppShell v-if="showShell" />

  <RouterView v-else />
</template>
