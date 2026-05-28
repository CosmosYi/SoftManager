<script setup lang="ts">
defineProps<{
  kind: 'success' | 'error'
  message: string
}>()
</script>

<template>
  <div :class="kind === 'error' ? 'error-box' : 'status-pill'">
    {{ message }}
  </div>
</template>
