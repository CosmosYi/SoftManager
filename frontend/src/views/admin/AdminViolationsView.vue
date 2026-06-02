<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '../../api'
import FeedbackBanner from '../../components/common/FeedbackBanner.vue'
import PageHeader from '../../components/common/PageHeader.vue'
import { useAuthStore } from '../../stores/auth'
import type { ReservationItem, SignCodeItem, ViolationItem } from '../../types/api'

const auth = useAuthStore()
const signCodeForm = ref({ roomId: 10, date: todayString() })
const autoCancelForm = ref({ now: '2026-05-01T18:16:00' })
const latestCode = ref<SignCodeItem | null>(null)
const generatingCode = ref(false)
const cancelled = ref<ReservationItem[]>([])
const violations = ref<ViolationItem[]>([])
const pagination = ref({
  page: 1,
  pageSize: 10,
  total: 0,
})

function todayString(date = new Date()) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

async function generateCode() {
  if (!signCodeForm.value.roomId || !signCodeForm.value.date) {
    ElMessage.error('请填写自习室 ID 和日期')
    return
  }

  try {
    generatingCode.value = true
    latestCode.value = await api.generateSignCode(auth.token, signCodeForm.value.roomId, signCodeForm.value.date)
    ElMessage.success('签到码生成成功')
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '生成签到码失败')
  } finally {
    generatingCode.value = false
  }
}

async function runAutoCancel() {
  try {
    cancelled.value = await api.runAutoCancel(auth.token, autoCancelForm.value.now)
    pagination.value.page = 1
    await loadViolations()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '执行自动取消失败')
  }
}

async function loadViolations() {
  try {
    const page = await api.listViolations(auth.token, pagination.value.page, pagination.value.pageSize)
    violations.value = page.items
    pagination.value.total = page.total
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载违约记录失败')
  }
}

async function handlePageChange(page: number) {
  pagination.value.page = page
  await loadViolations()
}

async function handleSizeChange(pageSize: number) {
  pagination.value.page = 1
  pagination.value.pageSize = pageSize
  await loadViolations()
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
        <button class="primary-button" :disabled="generatingCode" @click="generateCode">
          {{ generatingCode ? '生成中...' : '生成编码' }}
        </button>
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
      <div class="pagination-row">
        <el-pagination
          background
          layout="total, sizes, prev, pager, next"
          :total="pagination.total"
          :current-page="pagination.page"
          :page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>
    </section>
  </div>
</template>

<style scoped>
.pagination-row {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
  overflow-x: auto;
}
</style>
