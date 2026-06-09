<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { ElMessage } from 'element-plus'

import { adminApi } from '../api'
import FeedbackBanner from '../../../shared/components/common/FeedbackBanner.vue'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { filterUsers } from '../../../features/admin/adminFilters'
import { validateUserCreateForm } from '../../../features/admin/formValidation'
import { useAuthStore } from '../../auth/store'
import type { CreateUserPayload, UserAdminItem } from '../../../shared/types/api'

const auth = useAuthStore()
const users = ref<UserAdminItem[]>([])
const editingId = ref<number | null>(null)
const updateForm = ref({
  departmentId: 1,
  status: 'ENABLED',
  realName: '',
})
const createForm = ref<CreateUserPayload>({
  username: '',
  password: '',
  departmentId: 1,
  roles: ['student'],
  realName: '',
  userType: 'STUDENT',
  status: 'ENABLED',
})
const message = ref('')
const error = ref('')
const filters = ref({
  keyword: '',
  role: '',
  userType: '',
  status: '',
})

const filteredUsers = computed(() => filterUsers(users.value, filters.value))
const roleOptions = computed(() => [...new Set(users.value.flatMap((user) => user.roles))].sort())

async function load() {
  try {
    users.value = await adminApi.listUsers(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载用户失败')
  }
}

function edit(user: UserAdminItem) {
  editingId.value = user.id
  updateForm.value = {
    departmentId: user.departmentId,
    status: user.status,
    realName: user.realName,
  }
  error.value = ''
}

async function submitUpdate() {
  if (editingId.value === null) return
  try {
    const result = await adminApi.updateUser(auth.token, editingId.value, updateForm.value)
    message.value = `用户 ${result.username} 已更新`
    error.value = ''
    editingId.value = null
    await load()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '更新用户失败'
  }
}

async function submitCreate() {
  try {
    const payload: CreateUserPayload = {
      ...createForm.value,
      username: createForm.value.username.trim(),
      realName: createForm.value.realName.trim(),
      roles: createForm.value.roles.filter(Boolean),
    }
    const errors = validateUserCreateForm(payload)
    if (errors.length > 0) {
      error.value = errors[0]
      return
    }
    const result = await adminApi.createUser(auth.token, payload)
    message.value = `用户 ${result.username} 已创建`
    error.value = ''
    createForm.value = {
      username: '',
      password: '',
      departmentId: 1,
      roles: ['student'],
      realName: '',
      userType: 'STUDENT',
      status: 'ENABLED',
    }
    await load()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '创建用户失败'
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="用户管理" description="系统管理员维护用户状态、院系信息和基础资料。">
      <button class="secondary-button" @click="load">刷新</button>
    </PageHeader>

    <section class="panel section-stack">
      <div class="form-grid">
        <label class="field"><span>关键词</span><input v-model="filters.keyword" placeholder="用户名 / 姓名 / ID / 院系" /></label>
        <label class="field">
          <span>角色</span>
          <select v-model="filters.role">
            <option value="">全部</option>
            <option v-for="role in roleOptions" :key="role" :value="role">{{ role }}</option>
          </select>
        </label>
        <label class="field">
          <span>用户类型</span>
          <select v-model="filters.userType">
            <option value="">全部</option>
            <option value="STUDENT">STUDENT</option>
            <option value="ADMIN">ADMIN</option>
          </select>
        </label>
        <label class="field">
          <span>状态</span>
          <select v-model="filters.status">
            <option value="">全部</option>
            <option value="ENABLED">ENABLED</option>
            <option value="DISABLED">DISABLED</option>
          </select>
        </label>
      </div>
    </section>

    <section class="panel section-stack">
      <div class="section-heading">
        <h3>创建用户</h3>
        <p>录入账号、初始密码、角色和状态。</p>
      </div>
      <div class="form-grid">
        <label class="field"><span>用户名</span><input v-model="createForm.username" /></label>
        <label class="field"><span>初始密码</span><input v-model="createForm.password" type="password" /></label>
        <label class="field"><span>姓名</span><input v-model="createForm.realName" /></label>
        <label class="field"><span>院系 ID</span><input v-model.number="createForm.departmentId" type="number" /></label>
        <label class="field"><span>角色</span><input v-model="createForm.roles[0]" placeholder="student / admin / sysadmin" /></label>
        <label class="field">
          <span>用户类型</span>
          <select v-model="createForm.userType">
            <option value="STUDENT">STUDENT</option>
            <option value="ADMIN">ADMIN</option>
          </select>
        </label>
        <label class="field">
          <span>状态</span>
          <select v-model="createForm.status">
            <option value="ENABLED">ENABLED</option>
            <option value="DISABLED">DISABLED</option>
          </select>
        </label>
      </div>
      <div class="button-row">
        <button class="primary-button" @click="submitCreate">创建用户</button>
      </div>
      <FeedbackBanner v-if="message" kind="success" :message="message" />
      <FeedbackBanner v-if="error" kind="error" :message="error" />
    </section>

    <section class="panel section-stack">
      <div class="section-heading">
        <h3>编辑用户</h3>
        <p>先从下方列表选择用户，再修改院系、姓名和状态。</p>
      </div>
      <div class="form-grid">
        <label class="field"><span>院系 ID</span><input v-model.number="updateForm.departmentId" type="number" /></label>
        <label class="field"><span>姓名</span><input v-model="updateForm.realName" /></label>
        <label class="field">
          <span>状态</span>
          <select v-model="updateForm.status">
            <option value="ENABLED">ENABLED</option>
            <option value="DISABLED">DISABLED</option>
          </select>
        </label>
      </div>
      <div class="button-row">
        <button class="primary-button" :disabled="editingId === null" @click="submitUpdate">保存用户</button>
      </div>
    </section>

    <section class="panel">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>用户名</th>
            <th>姓名</th>
            <th>院系</th>
            <th>角色</th>
            <th>状态</th>
            <th>类型</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="filteredUsers.length === 0">
            <td colspan="8">当前还没有用户记录。</td>
          </tr>
          <tr v-for="user in filteredUsers" :key="user.id">
            <td>{{ user.id }}</td>
            <td>{{ user.username }}</td>
            <td>{{ user.realName }}</td>
            <td>{{ user.departmentId }}</td>
            <td>{{ user.roles.join(', ') }}</td>
            <td>{{ user.status }}</td>
            <td>{{ user.userType }}</td>
            <td><button class="secondary-button" @click="edit(user)">编辑</button></td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
