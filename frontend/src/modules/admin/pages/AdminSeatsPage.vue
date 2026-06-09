<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '../api'
import FeedbackBanner from '../../../shared/components/common/FeedbackBanner.vue'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { useAuthStore } from '../../auth/store'
import type { SeatAdminItem, SeatFormPayload } from '../../../shared/types/api'

const auth = useAuthStore()
const seats = ref<SeatAdminItem[]>([])
const form = ref<SeatFormPayload>({ roomId: 10, seatNo: 'A-09', nearPower: false, nearWindow: false, status: 'ENABLED' })
const editingId = ref<number | null>(null)
const message = ref('')
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    seats.value = await adminApi.listSeats(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载座位失败')
  } finally {
    loading.value = false
  }
}

async function submit() {
  if (!form.value.seatNo.trim()) {
    ElMessage.error('座位号不能为空')
    return
  }

  message.value = ''
  try {
    if (editingId.value) {
      await adminApi.updateSeat(auth.token, editingId.value, form.value)
    } else {
      await adminApi.createSeat(auth.token, form.value)
    }
    message.value = editingId.value ? '座位已更新' : '座位已创建'
    editingId.value = null
    resetForm()
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '保存座位失败')
  }
}

async function changeStatus(seat: SeatAdminItem, status: string) {
  try {
    await adminApi.updateSeatStatus(auth.token, seat.id, { status })
    message.value = `座位 ${seat.seatNo} 状态已更新为 ${status}`
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '更新座位状态失败')
  }
}

function edit(seat: SeatAdminItem) {
  editingId.value = seat.id
  form.value = {
    roomId: seat.roomId,
    seatNo: seat.seatNo,
    nearPower: seat.nearPower,
    nearWindow: seat.nearWindow,
    status: seat.status,
  }
}

function resetForm() {
  form.value = { roomId: 10, seatNo: 'A-09', nearPower: false, nearWindow: false, status: 'ENABLED' }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="座位管理" description="维护座位编号和属性。" />

    <section class="panel">
      <div class="form-grid">
        <label class="field"><span>房间 ID</span><input v-model.number="form.roomId" type="number" /></label>
        <label class="field"><span>座位号</span><input v-model="form.seatNo" /></label>
        <label class="field-check"><input v-model="form.nearPower" type="checkbox" /><span>插座</span></label>
        <label class="field-check"><input v-model="form.nearWindow" type="checkbox" /><span>靠窗</span></label>
        <label class="field">
          <span>状态</span>
          <select v-model="form.status">
            <option value="ENABLED">ENABLED</option>
            <option value="DISABLED">DISABLED</option>
          </select>
        </label>
      </div>
      <div class="button-row">
        <button class="primary-button" @click="submit">{{ editingId ? '更新座位' : '新增座位' }}</button>
        <button class="secondary-button" @click="resetForm">重置表单</button>
        <button class="secondary-button" @click="load">刷新列表</button>
      </div>
      <FeedbackBanner v-if="message" kind="success" :message="message" />
    </section>

    <section class="panel">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>房间 ID</th>
            <th>座位号</th>
            <th>插座</th>
            <th>靠窗</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && seats.length === 0">
            <td colspan="7">没有匹配的座位记录。</td>
          </tr>
          <tr v-for="seat in seats" :key="seat.id">
            <td>{{ seat.id }}</td>
            <td>{{ seat.roomId }}</td>
            <td>{{ seat.seatNo }}</td>
            <td>{{ seat.nearPower ? '是' : '否' }}</td>
            <td>{{ seat.nearWindow ? '是' : '否' }}</td>
            <td>{{ seat.status }}</td>
            <td>
              <div class="button-row">
                <button class="secondary-button" @click="edit(seat)">编辑</button>
                <button class="secondary-button" @click="changeStatus(seat, 'ENABLED')">启用</button>
                <button class="secondary-button" @click="changeStatus(seat, 'DISABLED')">停用</button>
                <button class="secondary-button" @click="changeStatus(seat, 'RETIRED')">注销</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
