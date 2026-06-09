<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { reservationApi } from '../api'
import FeedbackBanner from '../../../shared/components/common/FeedbackBanner.vue'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { useAuthStore } from '../../auth/store'
import type { ReservationItem } from '../../../shared/types/api'

const auth = useAuthStore()
const reservations = ref<ReservationItem[]>([])
const form = ref({
  reservationId: '',
  code: '',
})
const message = ref('')

async function loadReservations() {
  reservations.value = await reservationApi.currentReservations(auth.token)
  if (!form.value.reservationId && reservations.value.length > 0) {
    form.value.reservationId = String(reservations.value[0].reservationId)
  }
}

async function submit() {
  message.value = ''
  const result = await reservationApi.signIn(auth.token, Number(form.value.reservationId), form.value.code)
  message.value = `签到成功，当前状态：${String(result.status)}`
  await loadReservations()
}

onMounted(loadReservations)
</script>

<template>
  <div class="page">
    <PageHeader title="预约签到" description="输入自习室当天动态编码完成签到。">
      <button class="secondary-button" @click="loadReservations">刷新预约</button>
    </PageHeader>

    <section class="panel">
      <div class="form-grid">
        <label class="field">
          <span>预约编号</span>
          <select v-model="form.reservationId">
            <option v-for="item in reservations" :key="String(item.reservationId)" :value="String(item.reservationId)">
              {{ item.reservationId }} · 座位 {{ item.seatId }}
            </option>
          </select>
        </label>
        <label class="field">
          <span>签到编码</span>
          <input v-model="form.code" placeholder="管理员生成的 6 位编码" />
        </label>
      </div>
      <p class="hint-text">签到窗口按系统时间判定，请以上方显示的系统时间为准。</p>
      <div class="button-row">
        <button class="primary-button" @click="submit">提交签到</button>
      </div>
      <FeedbackBanner v-if="message" kind="success" :message="message" />
    </section>

    <section class="panel">
      <h3>待签到预约</h3>
      <table class="table">
        <thead>
          <tr>
            <th>预约编号</th>
            <th>座位</th>
            <th>时间</th>
            <th>状态</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in reservations" :key="String(item.reservationId)">
            <td>{{ item.reservationId }}</td>
            <td>{{ item.seatId }}</td>
            <td>{{ item.startTime }} ~ {{ item.endTime }}</td>
            <td>{{ item.status }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<style scoped>
.hint-text {
  margin: 12px 0 0;
  color: #6b7280;
  font-size: 13px;
}
</style>
