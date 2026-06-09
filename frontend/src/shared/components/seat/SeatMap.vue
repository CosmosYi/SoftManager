<script setup lang="ts">
import { ref } from 'vue'
import { Connection, Sunny } from '@element-plus/icons-vue'

interface Seat {
  id: number
  seatNo: string
  status: 'available' | 'occupied' | 'selected'
  nearPower: boolean
  nearWindow: boolean
  roomId: number
}

const props = defineProps<{
  seats: Seat[]
  selectedSeatId?: number | null
}>()

const emit = defineEmits<{
  select: [seatId: number]
}>()

const localSelectedId = ref(props.selectedSeatId)

function selectSeat(seat: Seat) {
  if (seat.status === 'occupied') return
  localSelectedId.value = seat.id
  emit('select', seat.id)
}

function getSeatClass(seat: Seat) {
  if (localSelectedId.value === seat.id) return 'seat-selected'
  if (seat.status === 'occupied') return 'seat-occupied'
  return 'seat-available'
}
</script>

<template>
  <div class="seat-map">
    <div class="seat-legend">
      <div class="legend-item">
        <div class="legend-box seat-available"></div>
        <span>可用</span>
      </div>
      <div class="legend-item">
        <div class="legend-box seat-occupied"></div>
        <span>已占用</span>
      </div>
      <div class="legend-item">
        <div class="legend-box seat-selected"></div>
        <span>已选择</span>
      </div>
    </div>

    <div class="seat-grid">
      <div
        v-for="seat in seats"
        :key="seat.id"
        :class="['seat-item', getSeatClass(seat)]"
        @click="selectSeat(seat)"
      >
        <div class="seat-number">{{ seat.seatNo }}</div>
        <div class="seat-icons">
          <el-tooltip v-if="seat.nearPower" content="靠近插座" placement="top">
            <el-icon color="#10b981"><Connection /></el-icon>
          </el-tooltip>
          <el-tooltip v-if="seat.nearWindow" content="靠窗座位" placement="top">
            <el-icon color="#3b82f6"><Sunny /></el-icon>
          </el-tooltip>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.seat-map {
  padding: 20px;
  background: #f9fafb;
  border-radius: 12px;
}

.seat-legend {
  display: flex;
  gap: 24px;
  margin-bottom: 20px;
  justify-content: center;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #6b7280;
}

.legend-box {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  border: 2px solid;
}

.seat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(80px, 1fr));
  gap: 12px;
  padding: 20px;
  background: #fff;
  border-radius: 8px;
}

.seat-item {
  aspect-ratio: 1;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
  position: relative;
  border: 2px solid;
}

.seat-available {
  background: linear-gradient(135deg, #d1fae5 0%, #a7f3d0 100%);
  border-color: #10b981;
}

.seat-available:hover {
  transform: scale(1.05);
  box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
}

.seat-occupied {
  background: #f3f4f6;
  border-color: #d1d5db;
  cursor: not-allowed;
  opacity: 0.6;
}

.seaselected {
  background: linear-gradient(135deg, #dbeafe 0%, #bfdbfe 100%);
  border-color: #3b82f6;
  transform: scale(1.1);
  box-shadow: 0 8px 16px rgba(59, 130, 246, 0.3);
}

.seat-number {
  font-weight: 600;
  font-size: 16px;
  color: #374151;
}

.seat-icons {
  display: flex;
  gap: 4px;
  margin-top: 4px;
  font-size: 14px;
}
</style>
