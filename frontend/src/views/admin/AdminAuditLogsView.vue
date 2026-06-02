<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { api } from '../../api'
import PageHeader from '../../components/common/PageHeader.vue'
import { filterAuditLogs } from '../../features/admin/adminFilters'
import { useAuthStore } from '../../stores/auth'
import type { AuditLogItem } from '../../types/api'

const auth = useAuthStore()
const logs = ref<AuditLogItem[]>([])
const pagination = ref({
  page: 1,
  pageSize: 10,
  total: 0,
})
const filters = ref({
  actorId: '' as string | number,
  action: '',
  keyword: '',
})

const filteredLogs = computed(() =>
  filterAuditLogs(logs.value, {
    actorId: null,
    action: '',
    keyword: filters.value.keyword,
  }),
)

async function load() {
  try {
    const page = await api.listAuditLogs(
      auth.token,
      filters.value.actorId === '' ? undefined : Number(filters.value.actorId),
      filters.value.action || undefined,
      pagination.value.page,
      pagination.value.pageSize,
    )
    logs.value = page.items
    pagination.value.total = page.total
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载审计日志失败')
  }
}

async function applyFilters() {
  pagination.value.page = 1
  await load()
}

async function handlePageChange(page: number) {
  pagination.value.page = page
  await load()
}

async function handleSizeChange(pageSize: number) {
  pagination.value.page = 1
  pagination.value.pageSize = pageSize
  await load()
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="审计日志" description="查看关键管理动作和系统执行轨迹。">
      <button class="secondary-button" @click="load">刷新</button>
    </PageHeader>

    <section class="panel">
      <div class="form-grid">
        <label class="field"><span>操作人 ID</span><input v-model.number="filters.actorId" type="number" /></label>
        <label class="field"><span>动作</span><input v-model="filters.action" placeholder="例如 ROOM_CREATED" /></label>
        <label class="field"><span>关键词</span><input v-model="filters.keyword" placeholder="详情 / 目标 / 时间" /></label>
      </div>
      <div class="button-row">
        <button class="primary-button" @click="applyFilters">筛选日志</button>
      </div>
    </section>

    <section class="panel">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>操作人</th>
            <th>动作</th>
            <th>目标类型</th>
            <th>目标 ID</th>
            <th>详情</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredLogs.length === 0">
            <td colspan="7">没有匹配的审计日志。</td>
          </tr>
          <tr v-for="item in filteredLogs" :key="item.id">
            <td>{{ item.id }}</td>
            <td>{{ item.actorId }}</td>
            <td>{{ item.action }}</td>
            <td>{{ item.targetType }}</td>
            <td>{{ item.targetId }}</td>
            <td>{{ item.detail }}</td>
            <td>{{ item.createdAt }}</td>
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
