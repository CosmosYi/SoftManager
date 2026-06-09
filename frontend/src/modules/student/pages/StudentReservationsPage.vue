<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Calendar, Clock } from '@element-plus/icons-vue'
import { reservationApi } from '../api'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { buildRebookQuery, formatReservationRange } from '../../../features/student/rebook'
import { useAuthStore } from '../../auth/store'
import type { ReservationItem } from '../../../shared/types/api'

const auth = useAuthStore()
const router = useRouter()
const currentReservations = ref<ReservationItem[]>([])
const historyReservations = ref<ReservationItem[]>([])
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    currentReservations.value = await reservationApi.currentReservations(auth.token)
    historyReservations.value = await reservationApi.historyReservations(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载预约失败')
  } finally {
    loading.value = false
  }
}

async function cancelReservation(id: number) {
  try {
    await ElMessageBox.confirm('确定要取消这个预约吗？', '确认取消', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await reservationApi.cancelReservation(auth.token, id)
    ElMessage.success(`预约 ${id} 已取消`)
    await load()
  } catch (err) {
    if (err !== 'cancel') {
      ElMessage.error(err instanceof Error ? err.message : '取消预约失败')
    }
  }
}

async function rebook(item: ReservationItem) {
  await router.push({ path: '/student/seats', query: buildRebookQuery(item) })
}

function getStatusType(status: string) {
  const map: Record<string, 'success' | 'warning' | 'danger' | 'info'> = {
    'confirmed': 'success',
    'pending': 'warning',
    'cancelled': 'info',
    'completed': 'success',
    'violated': 'danger'
  }
  return map[status] || 'info'
}

function getStatusText(status: string) {
  const map: Record<string, string> = {
    'confirmed': '已确认',
    'pending': '待确认',
    'cancelled': '已取消',
    'completed': '已完成',
    'violated': '违约'
  }
  return map[status] || status
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="我的预约" description="查看当前预约、取消预约，并查看历史记录。">
      <el-button type="primary" :icon="Refresh" @click="load">刷新</el-button>
    </PageHeader>

    <el-card shadow="never" style="margin-bottom: 24px;">
      <template #header>
        <div style="display: flex; align-items: center; gap: 8px;">
          <el-icon color="#3b82f6"><Calendar /></el-icon>
          <span style="font-weight: 600;">当前预约</span>
          <el-tag size="small" type="primary">{{ currentReservations.length }}</el-tag>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="currentReservations"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="reservationId" label="预约编号" width="120" />
        <el-table-column prop="seatId" label="座位" width="100" />
        <el-table-column label="时间" min-width="200">
          <template #default="{ row }">
            {{ formatReservationRange(row) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              size="small"
              plain
              @click="cancelReservation(row.reservationId)"
            >
              取消
            </el-button>
          </template>
        </el-table-column>

        <template #empty>
          <el-empty description="当前没有进行中的预约" :image-size="120">
            <el-button type="primary" @click="router.push('/student/seats')">
              立即预约
            </el-button>
          </el-empty>
        </template>
      </el-table>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div style="display: flex; align-items: center; gap: 8px;">
          <el-icon color="#6b7280"><Clock /></el-icon>
          <span style="font-weight: 600;">历史预约</span>
          <el-tag size="small" type="info">{{ historyReservations.length }}</el-tag>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="historyReservations"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="reservationId" label="预约编号" width="120" />
        <el-table-column prop="seatId" label="座位" width="100" />
        <el-table-column label="时间" min-width="200">
          <template #default="{ row }">
            {{ formatReservationRange(row) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="120">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              plain
              @click="rebook(row)"
            >
              再次预约
            </el-button>
          </template>
        </el-table-column>

        <template #empty>
          <el-empty description="还没有历史预约记录" :image-size="120" />
        </template>
      </el-table>
    </el-card>
  </div>
</template>
