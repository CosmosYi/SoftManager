<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { adminApi } from '../api'
import FeedbackBanner from '../../../shared/components/common/FeedbackBanner.vue'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { groupParameterEntries, isBooleanParameter } from '../../../features/admin/parameterCatalog'
import { useAuthStore } from '../../auth/store'

const auth = useAuthStore()
const parameters = ref<Record<string, string>>({})
const message = ref('')

const groups = computed(() => groupParameterEntries(parameters.value))

async function load() {
  parameters.value = await adminApi.listParameters(auth.token)
}

async function save(key: string) {
  message.value = ''
  await adminApi.updateParameter(auth.token, key, parameters.value[key])
  message.value = `${key} 已保存`
  await load()
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="系统参数" description="只有系统管理员可见，用于维护预约和提醒参数。" />

    <FeedbackBanner v-if="message" kind="success" :message="message" />

    <section v-for="group in groups" :key="group.key" class="panel">
      <h3>{{ group.title }}</h3>
      <div class="card-grid">
        <article v-for="field in group.fields" :key="field.key" class="card">
          <h3>{{ field.label }}</h3>
          <p class="sidebar-user" style="margin: 0 0 12px">{{ field.description }}</p>

          <label class="field">
            <span>{{ field.key }}</span>
            <select v-if="isBooleanParameter(field)" v-model="parameters[field.key]">
              <option value="1">启用</option>
              <option value="0">关闭</option>
            </select>
            <input
              v-else
              v-model="parameters[field.key]"
              :type="field.kind === 'number' ? 'number' : 'text'"
            />
          </label>

          <div class="button-row">
            <button class="secondary-button" @click="save(field.key)">保存</button>
          </div>
        </article>
      </div>
    </section>
  </div>
</template>
