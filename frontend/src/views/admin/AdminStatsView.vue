<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { api } from '../../api'
import PageHeader from '../../components/common/PageHeader.vue'
import StatsDashboard from '../../components/stats/StatsDashboard.vue'
import { useAuthStore } from '../../stores/auth'

type StatsData = {
  totalSeats: number
  occupiedSeats: number
  availableSeats: number
  reservationRate: number
  signInRate: number
  violationRate: number
  dailyReservations: Array<{ date: string; count: number }>
  roomUsage: Array<{ name: string; value: number }>
}

const auth = useAuthStore()
const loading = ref(false)
const stats = ref<StatsData | null>(null)

async function load() {
  loading.value = true
  try {
    stats.value = await api.statsDashboard(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载统计数据失败')
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="统计看板" description="查看预约率、签到率和违约率。">
      <el-button :icon="Refresh" @click="load">刷新</el-button>
    </PageHeader>

    <div v-loading="loading">
      <StatsDashboard v-if="stats" :data="stats" />
      <el-empty v-else-if="!loading" description="暂无统计数据" :image-size="120" />
    </div>
  </div>
</template>
