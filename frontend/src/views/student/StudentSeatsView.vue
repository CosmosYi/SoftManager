<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search, Connection, Sunny, Location, OfficeBuilding } from '@element-plus/icons-vue'
import { api } from '../../api'
import PageHeader from '../../components/common/PageHeader.vue'
import { useAuthStore } from '../../stores/auth'
import type { SeatSearchItem } from '../../types/api'

const auth = useAuthStore()
const route = useRoute()

function todayString() {
  const now = new Date()
  const year = now.getFullYear()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

const filters = ref({
  date: todayString(),
  startTime: '18:00',
  endTime: '20:00',
  campus: '',
  roomId: undefined as number | undefined,
  nearPower: false,
  nearWindow: false,
})
const seats = ref<SeatSearchItem[]>([])
const loading = ref(false)
const preferredSeatId = ref<number | null>(null)

async function search() {
  loading.value = true
  try {
    seats.value = await api.searchSeats(
      auth.token,
      filters.value.date,
      filters.value.startTime,
      filters.value.endTime,
      filters.value.nearPower,
      filters.value.nearWindow,
      filters.value.campus || undefined,
      filters.value.roomId,
    )
    ElMessage.success(`找到 ${seats.value.length} 个可用座位`)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '查询座位失败')
  } finally {
    loading.value = false
  }
}

async function reserve(seatId: number) {
  try {
    const result = await api.createReservation(auth.token, {
      seatId,
      date: filters.value.date,
      startTime: filters.value.startTime,
      endTime: filters.value.endTime,
    })
    ElMessage.success(`预约成功，预约编号 ${String(result.reservationId)}`)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '预约失败')
  }
}

onMounted(() => {
  if (typeof route.query.date === 'string') filters.value.date = route.query.date
  if (typeof route.query.startTime === 'string') filters.value.startTime = route.query.startTime
  if (typeof route.query.endTime === 'string') filters.value.endTime = route.query.endTime
  if (typeof route.query.campus === 'string') filters.value.campus = route.query.campus
  if (typeof route.query.roomId === 'string') filters.value.roomId = Number(route.query.roomId)
  if (typeof route.query.preferredSeatId === 'string') preferredSeatId.value = Number(route.query.preferredSeatId)
  if (route.query.date || route.query.startTime || route.query.endTime) {
    search()
  }
})
</script>

<template>
  <div class="page">
    <PageHeader title="座位查询" description="按时间和座位属性筛选可预约座位。" />

    <el-card shadow="never" style="margin-bottom: 24px;">
      <el-form :model="filters" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="日期">
              <el-date-picker
                v-model="filters.date"
                type="date"
                placeholder="选择日期"
                format="YYYY-MM-DD"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="开始时间">
              <el-time-picker
                v-model="filters.startTime"
                placeholder="选择开始时间"
                format="HH:mm"
                value-format="HH:mm"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="结束时间">
              <el-time-picker
                v-model="filters.endTime"
                placeholder="选择结束时间"
                format="HH:mm"
                value-format="HH:mm"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="校区">
              <el-input v-model="filters.campus" placeholder="如：主校区" clearable />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="自习室 ID">
              <el-input-number
                v-model="filters.roomId"
                :min="1"
                placeholder="输入自习室 ID"
                clearable
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="座位偏好">
              <el-space>
                <el-checkbox v-model="filters.nearPower">
                  <el-icon><Connection /></el-icon>
                  靠近插座
                </el-checkbox>
                <el-checkbox v-model="filters.nearWindow">
                  <el-icon><Sunny /></el-icon>
                  靠窗座位
                </el-checkbox>
              </el-space>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label=" ">
              <el-button type="primary" :loading="loading" :icon="Search" @click="search">
                {{ loading ? '查询中...' : '查询座位' }}
              </el-button>
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <el-row :gutter="20" v-loading="loading">
      <el-col
        v-for="seat in seats"
        :key="seat.seatId"
        :xs="24"
        :sm="12"
        :md="8"
        :lg="6"
        style="margin-bottom: 20px;"
      >
        <el-card
          shadow="hover"
          :class="{ 'preferred-seat': preferredSeatId === seat.seatId }"
          class="seat-card"
        >
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span style="font-weight: 600;">{{ seat.roomName }}</span>
              <el-tag v-if="preferredSeatId === seat.seatId" type="success" size="small">
                上次使用
              </el-tag>
            </div>
          </template>

          <div class="seat-info">
            <div class="info-item">
              <el-icon><Location /></el-icon>
              <span>座位编号：{{ seat.seatNo }}</span>
            </div>
            <div class="info-item">
              <el-icon><OfficeBuilding /></el-icon>
              <span>房间 ID：{{ seat.roomId }}</span>
            </div>
            <div class="info-item">
              <el-icon :color="seat.nearPower ? '#10b981' : '#d1d5db'">
                <Connection />
              </el-icon>
              <span>插座：{{ seat.nearPower ? '是' : '否' }}</span>
            </div>
            <div class="info-item">
              <el-icon :color="seat.nearWindow ? '#10b981' : '#d1d5db'">
                <Sunny />
              </el-icon>
              <span>靠窗：{{ seat.nearWindow ? '是' : '否' }}</span>
            </div>
          </div>

          <el-button
            type="primary"
            style="width: 100%; margin-top: 16px;"
            @click="reserve(seat.seatId)"
          >
            预约该座位
          </el-button>
        </el-card>
      </el-col>
    </el-row>

    <el-empty
      v-if="!loading && seats.length === 0"
      description="当前没有符合条件的座位"
      :image-size="200"
    >
      <el-button type="primary" @click="search">重新查询</el-button>
    </el-empty>
  </div>
</template>

<style scoped>
.seat-card {
  transition: all 0.3s ease;
}

.seat-card:hover {
  transform: translateY(-4px);
}

.preferred-seat {
  border: 2px solid #3b82f6;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}

.seat-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #6b7280;
}
</style>
