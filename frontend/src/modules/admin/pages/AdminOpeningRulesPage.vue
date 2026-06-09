<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { adminApi } from '../api'
import FeedbackBanner from '../../../shared/components/common/FeedbackBanner.vue'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { useAuthStore } from '../../auth/store'
import type { OpeningRuleAdminItem } from '../../../shared/types/api'

const auth = useAuthStore()
const rules = ref<OpeningRuleAdminItem[]>([])
const editingRoomId = ref<number | null>(null)
const form = ref({
  openStart: '07:00',
  openEnd: '22:00',
  status: 'ENABLED',
})
const message = ref('')

async function load() {
  try {
    rules.value = await adminApi.listOpeningRules(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载开放规则失败')
  }
}

function edit(rule: OpeningRuleAdminItem) {
  editingRoomId.value = rule.roomId
  form.value = {
    openStart: rule.openStart.slice(0, 5),
    openEnd: rule.openEnd.slice(0, 5),
    status: rule.status,
  }
}

async function submit() {
  if (editingRoomId.value === null) return
  try {
    const result = await adminApi.updateOpeningRule(auth.token, editingRoomId.value, form.value)
    message.value = `已更新 ${result.roomName} 的开放规则`
    editingRoomId.value = null
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '更新开放规则失败')
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="开放规则" description="独立维护自习室开放时间和开放状态。">
      <button class="secondary-button" @click="load">刷新</button>
    </PageHeader>

    <section class="panel">
      <div class="form-grid">
        <label class="field"><span>开始开放</span><input v-model="form.openStart" type="time" /></label>
        <label class="field"><span>结束开放</span><input v-model="form.openEnd" type="time" /></label>
        <label class="field">
          <span>状态</span>
          <select v-model="form.status">
            <option value="ENABLED">ENABLED</option>
            <option value="DISABLED">DISABLED</option>
          </select>
        </label>
      </div>
      <div class="button-row">
        <button class="primary-button" :disabled="editingRoomId === null" @click="submit">保存开放规则</button>
      </div>
      <FeedbackBanner v-if="message" kind="success" :message="message" />
    </section>

    <section class="panel">
      <table class="table">
        <thead>
          <tr>
            <th>自习室 ID</th>
            <th>名称</th>
            <th>开始</th>
            <th>结束</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="rules.length === 0">
            <td colspan="6">没有匹配的开放规则。</td>
          </tr>
          <tr v-for="item in rules" :key="item.roomId">
            <td>{{ item.roomId }}</td>
            <td>{{ item.roomName }}</td>
            <td>{{ item.openStart }}</td>
            <td>{{ item.openEnd }}</td>
            <td>{{ item.status }}</td>
            <td><button class="secondary-button" @click="edit(item)">编辑</button></td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
