<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { adminApi } from '../api'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { useAuthStore } from '../../auth/store'
import type { NotificationItem } from '../../../shared/types/api'

const auth = useAuthStore()
const notifications = ref<NotificationItem[]>([])
const filters = ref({
  receiverId: '' as string | number,
  type: '',
  keyword: '',
})

const filteredNotifications = computed(() =>
  notifications.value.filter((item) => {
    if (!filters.value.keyword.trim()) {
      return true
    }

    const keyword = filters.value.keyword.trim().toLowerCase()
    return [item.title, item.content, item.createdAt, item.reservationId, item.receiverId]
      .some((value) => String(value ?? '').toLowerCase().includes(keyword))
  }),
)

async function load() {
  try {
    notifications.value = await adminApi.listNotifications(
      auth.token,
      filters.value.receiverId === '' ? undefined : Number(filters.value.receiverId),
      filters.value.type || undefined,
    )
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载通知失败')
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="通知管理" description="查看预约提醒、迟到提醒和后续站内通知记录。">
      <button class="secondary-button" @click="load">刷新</button>
    </PageHeader>

    <section class="panel">
      <div class="form-grid">
        <label class="field"><span>接收人 ID</span><input v-model.number="filters.receiverId" type="number" /></label>
        <label class="field">
          <span>通知类型</span>
          <select v-model="filters.type">
            <option value="">全部</option>
            <option value="BEFORE_REMIND">BEFORE_REMIND</option>
            <option value="LATE_REMIND">LATE_REMIND</option>
          </select>
        </label>
        <label class="field"><span>关键词</span><input v-model="filters.keyword" placeholder="标题 / 内容 / 时间" /></label>
      </div>
      <div class="button-row">
        <button class="primary-button" @click="load">筛选通知</button>
      </div>
    </section>

    <section class="panel">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>接收人</th>
            <th>预约</th>
            <th>类型</th>
            <th>标题</th>
            <th>内容</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredNotifications.length === 0">
            <td colspan="7">没有匹配的通知记录。</td>
          </tr>
          <tr v-for="item in filteredNotifications" :key="item.id">
            <td>{{ item.id }}</td>
            <td>{{ item.receiverId }}</td>
            <td>{{ item.reservationId }}</td>
            <td>{{ item.type }}</td>
            <td>{{ item.title }}</td>
            <td>{{ item.content }}</td>
            <td>{{ item.createdAt }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
