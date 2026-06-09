<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, Calendar, Bell, Grid, Search, MagicStick, RefreshRight, WarningFilled, Message } from '@element-plus/icons-vue'

import { reservationApi } from '../api'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { useAuthStore } from '../../auth/store'
import { buildRebookQuery, formatReservationRange } from '../../../features/student/rebook'
import type { NotificationItem, ReservationItem } from '../../../shared/types/api'

const auth = useAuthStore()
const currentReservations = ref<ReservationItem[]>([])
const historyReservations = ref<ReservationItem[]>([])
const notifications = ref<NotificationItem[]>([])
const loading = ref(false)

const pendingSignInReservations = computed(() =>
  currentReservations.value.filter((item) => item.status === 'PENDING_SIGN_IN'),
)

const latestNotifications = computed(() => notifications.value.slice(0, 5))
const latestHistoryReservation = computed(() => historyReservations.value[0] ?? null)

async function load() {
  loading.value = true
  try {
    // 并行加载数据
    const [current, history, notifs] = await Promise.all([
      reservationApi.currentReservations(auth.token),
      reservationApi.historyReservations(auth.token),
      reservationApi.notifications(auth.token),
    ])
    currentReservations.value = current
    historyReservations.value = history
    notifications.value = notifs
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载学生首页失败')
  } finally {
    loading.value = false
  }
}

function getNotificationType(type: string) {
  const map: Record<string, 'success' | 'warning' | 'danger' | 'info'> = {
    'RESERVATION_REMINDER': 'warning',
    'SIGN_IN_REMINDER': 'warning',
    'VIOLATION_NOTICE': 'danger',
    'SYSTEM_ANNOUNCEMENT': 'info'
  }
  return map[type] || 'info'
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="学生首页" description="统一查看当前预约、待签到事项和最近通知。">
      <el-button type="primary" :icon="Refresh" @click="load">刷新</el-button>
    </PageHeader>

    <el-row :gutter="20" v-loading="loading">
      <el-col :xs="24" :sm="8">
        <el-card shadow="hover" class="quick-card">
          <template #header>
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon color="#3b82f6"><Calendar /></el-icon>
              <span style="font-weight: 600;">当前预约</span>
            </div>
          </template>
          <div style="display: flex; gap: 16px;">
            <el-statistic title="进行中" :value="currentReservations.length" />
            <el-statistic title="待签到" :value="pendingSignInReservations.length" />
          </div>
          <div style="margin-top: 16px; display: flex; gap: 8px;">
            <el-button type="primary" plain size="small" style="flex: 1;" @click="$router.push('/student/reservations')">
              查看预约
            </el-button>
            <el-button type="success" plain size="small" style="flex: 1;" @click="$router.push('/student/sign-in')">
              立即签到
            </el-button>
        </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="8">
        <el-card shadow="hover" class="quick-card">
          <template #header>
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon color="#f59e0b"><Bell /></el-icon>
              <span style="font-weight: 600;">最近通知</span>
            </div>
          </template>
          <div style="display: flex; gap: 16px;">
            <el-statistic title="最近 5 条" :value="latestNotifications.length" />
            <el-statistic title="全部通知" :value="notifications.length" />
          </div>
          <div style="margin-top: 16px;">
            <el-button type="warning" plain size="small" style="width: 100%;" @click="$router.push('/student/notifications')">
              查看通知
            </el-button>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="8">
        <el-card shadow="hover" class="quick-card">
          <template #header>
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon color="#10b981"><Grid /></el-icon>
              <span style="font-weight: 600;">快捷入口</span>
            </div>
          </template>
          <div style="display: flex; flex-direction: column; gap: 8px; margin-top: 8px;">
            <el-button type="primary" :icon="Search" @click="$router.push('/student/seats')">
              预约座位
            </el-button>
            <el-button type="success" :icon="MagicStick" @click="$router.push('/student/assistant')">
              智能助手
            </el-button>
            <el-button
              v-if="latestHistoryReservation"
              type="info"
              :icon="RefreshRight"
              @click="$router.push({ path: '/student/seats', query: buildRebookQuery(latestHistoryReservation) })"
            >
              再次预约
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>
    <el-row :gutter="20" style="margin-top: 24px;">
      <el-col :xs="24" :lg="12">
        <el-card shadow="never">
          <template #header>
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon color="#ef4444"><WarningFilled /></el-icon>
      <span style="font-weight: 600;">待签到预约</span>
              <el-tag size="small" type="danger">{{ pendingSignInReservations.length }}</el-tag>
            </div>
          </template>

          <el-table :data="pendingSignInReservations" stripe>
            <el-table-column prop="reservationId" label="预约编号" width="120" />
            <el-table-column prop="seatId" label="座位" width="100" />
            <el-table-column label="时间" min-width="180">
              <template #default="{ row }">
                {{ formatReservationRange(row) }}
              </template>
            </el-table-column>
            <el-table-column label="状态" width="120">
              <template #default="{ row }">
                <el-tag type="warning" size="small">{{ row.status }}</el-tag>
              </template>
            </el-table-column>

            <template #empty>
              <el-empty description="当前没有待签到预约" :image-size="100" />
            </template>
          </el-table>
        </el-card>
      </el-col>

      <el-col :xs="24" :lg="12">
        <el-card shadow="never">
          <template #header>
            <div style="display: flex; align-items: center; justify-content: space-between;">
              <div style="display: flex; align-items: center; gap: 8px;">
                <el-icon color="#3b82f6"><Message /></el-icon>
                <span style="font-weight: 600;">最近通知</span>
              </div>
              <el-link type="primary" :underline="false" @click="$router.push('/student/notifications')">
                查看全部
              </el-link>
            </div>
          </template>

          <el-timeline>
            <el-timeline-item
              v-for="item in latestNotifications"
              :key="item.id"
              :timestamp="item.createdAt"
              placement="top"
              :type="getNotificationType(item.type)"
            >
              <el-card shadow="hover" body-style="padding: 12px;">
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                  <el-tag :type="getNotificationType(item.type)" size="small">{{ item.type }}</el-tag>
                  <span style="font-weight: 600; font-size: 14px;">{{ item.title }}</span>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>

          <el-empty v-if="latestNotifications.length === 0" description="当前没有新的站内通知" :image-size="100" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.quick-card {
  transition: all 0.3s ease;
  height: 100%;
}

.quick-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
}
</style>
