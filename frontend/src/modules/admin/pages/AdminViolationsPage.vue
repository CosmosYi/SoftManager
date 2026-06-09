<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '../api'
import FeedbackBanner from '../../../shared/components/common/FeedbackBanner.vue'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { formatDateInput, formatDateTimeLocalInput } from '../../../shared/utils/date'
import { useAuthStore } from '../../auth/store'
import type { ReservationItem, SignCodeItem, ViolationItem } from '../../../shared/types/api'

const auth = useAuthStore()
const signCodeForm = ref({ roomId: 10, date: formatDateInput(new Date()) })
const autoCancelForm = ref({ now: formatDateTimeLocalInput(new Date()) })
const latestCode = ref<SignCodeItem | null>(null)
const cancelled = ref<ReservationItem[]>([])
const violations = ref<ViolationItem[]>([])

async function generateCode() {
  try {
    latestCode.value = await adminApi.generateSignCode(auth.token, signCodeForm.value.roomId, signCodeForm.value.date)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '生成签到码失败')
  }
}

async function runAutoCancel() {
  try {
    cancelled.value = await adminApi.runAutoCancel(auth.token, autoCancelForm.value.now)
    await loadViolations()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '执行自动取消失败')
  }
}

async function loadViolations() {
  try {
    violations.value = await adminApi.listViolations(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载违约记录失败')
  }
}

onMounted(loadViolations)
</script>

<template>
  <div class="page">
    <PageHeader title="违约与签到管理" description="生成自习室签到码，处理未签到预约并查看违约记录。">
      <button class="secondary-button" @click="loadViolations">刷新违约记录</button>
    </PageHeader>

    <div class="card-grid">
      <section class="panel">
        <h3>生成签到码</h3>
        <div class="form-grid">
          <label class="field"><span>自习室 ID</span><input v-model.number="signCodeForm.roomId" type="number" /></label>
          <label class="field"><span>日期</span><input v-model="signCodeForm.date" type="date" /></label>
        </div>
        <button class="primary-button" @click="generateCode">生成编码</button>
        <FeedbackBanner v-if="latestCode" kind="success" :message="`签到编码：${latestCode.code}`" />
      </section>

      <section class="panel">
        <h3>自动取消未签到</h3>
        <label class="field">
          <span>扫描时间</span>
          <input v-model="autoCancelForm.now" type="datetime-local" />
        </label>
        <button class="primary-button" @click="runAutoCancel">执行扫描</button>
        <FeedbackBanner v-if="cancelled.length" kind="success" :message="`本次取消 ${cancelled.length} 条预约`" />
      </section>
    </div>

    <section class="panel">
      <h3>违约记录</h3>
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>学生</th>
            <th>预约</th>
            <th>类型</th>
            <th>时间</th>
            <th>说明</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="violations.length === 0">
            <td colspan="6">没有匹配的违约记录。</td>
          </tr>
          <tr v-for="item in violations" :key="String(item.id)">
            <td>{{ item.id }}</td>
            <td>{{ item.studentId }}</td>
            <td>{{ item.reservationId }}</td>
            <td>{{ item.violationType }}</td>
            <td>{{ item.occurredAt }}</td>
            <td>{{ item.description }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
