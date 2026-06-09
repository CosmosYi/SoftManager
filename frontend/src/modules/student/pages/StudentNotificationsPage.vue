<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { reservationApi } from '../api'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { useAuthStore } from '../../auth/store'
import type { NotificationItem } from '../../../shared/types/api'

const auth = useAuthStore()
const notifications = ref<NotificationItem[]>([])

async function load() {
  notifications.value = await reservationApi.notifications(auth.token)
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="站内通知" description="查看预约提醒、迟到提醒和后续系统通知。">
      <button class="secondary-button" @click="load">刷新</button>
    </PageHeader>

    <section class="panel">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>类型</th>
            <th>标题</th>
            <th>内容</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in notifications" :key="item.id">
            <td>{{ item.id }}</td>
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
