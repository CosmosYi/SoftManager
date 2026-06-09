<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '../api'
import FeedbackBanner from '../../../shared/components/common/FeedbackBanner.vue'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { useAuthStore } from '../../auth/store'
import type { RbacRoleItem, UserAdminItem } from '../../../shared/types/api'

const auth = useAuthStore()
const roles = ref<RbacRoleItem[]>([])
const users = ref<UserAdminItem[]>([])
const roleForm = ref({ role: 'admin', permissions: 'room:view,seat:view' })
const userForm = ref({ userId: 2, roles: 'student,admin' })
const message = ref('')

async function load() {
  try {
    const [roleItems, userItems] = await Promise.all([
      adminApi.listRoles(auth.token),
      adminApi.listUsers(auth.token),
    ])
    roles.value = roleItems
    users.value = userItems
    if (!roleItems.some((item) => item.code === roleForm.value.role) && roleItems[0]) {
      roleForm.value.role = roleItems[0].code
      roleForm.value.permissions = roleItems[0].permissions.join(',')
    }
    if (!userItems.some((item) => item.id === userForm.value.userId) && userItems[0]) {
      userForm.value.userId = userItems[0].id
      userForm.value.roles = userItems[0].roles.join(',')
    }
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载权限信息失败')
  }
}

function fillRole(item: RbacRoleItem) {
  roleForm.value = {
    role: item.code,
    permissions: item.permissions.join(','),
  }
}

function fillUser(user: UserAdminItem) {
  userForm.value = {
    userId: user.id,
    roles: user.roles.join(','),
  }
}

async function updateRole() {
  const permissions = roleForm.value.permissions.split(',').map((item) => item.trim()).filter(Boolean)
  try {
    const result = await adminApi.updateRolePermissions(auth.token, roleForm.value.role, permissions)
    message.value = `角色 ${String(result.code)} 权限已更新`
    fillRole(result)
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '更新角色权限失败')
  }
}

async function updateUserRoles() {
  const rolesValue = userForm.value.roles.split(',').map((item) => item.trim()).filter(Boolean)
  try {
    const result = await adminApi.updateUserRoles(auth.token, userForm.value.userId, rolesValue)
    message.value = `用户 ${String(result.username)} 角色已更新`
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '更新用户角色失败')
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="权限管理" description="维护角色权限和用户角色关系。">
      <button class="secondary-button" @click="load">刷新角色</button>
    </PageHeader>

    <div class="card-grid">
      <section class="panel">
        <h3>角色权限</h3>
        <label class="field">
          <span>角色编码</span>
          <select v-model="roleForm.role">
            <option v-for="item in roles" :key="item.code" :value="item.code">{{ item.code }}</option>
          </select>
        </label>
        <label class="field"><span>权限列表，用逗号分隔</span><input v-model="roleForm.permissions" /></label>
        <button class="primary-button" @click="updateRole">更新角色权限</button>
      </section>

      <section class="panel">
        <h3>用户角色</h3>
        <label class="field">
          <span>用户 ID</span>
          <select v-model.number="userForm.userId">
            <option v-for="user in users" :key="user.id" :value="user.id">{{ user.id }} - {{ user.username }}</option>
          </select>
        </label>
        <label class="field"><span>角色列表，用逗号分隔</span><input v-model="userForm.roles" /></label>
        <button class="primary-button" @click="updateUserRoles">更新用户角色</button>
      </section>
    </div>

    <FeedbackBanner v-if="message" kind="success" :message="message" />

    <section class="panel">
      <h3>当前角色权限</h3>
      <table class="table">
        <thead>
          <tr>
            <th>角色</th>
            <th>权限</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in roles" :key="item.code">
            <td>
              <button class="link-button" @click="fillRole(item)">{{ item.code }}</button>
            </td>
            <td>{{ item.permissions.join(', ') }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section class="panel">
      <h3>当前用户角色</h3>
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>用户名</th>
            <th>角色</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>{{ user.id }}</td>
            <td>
              <button class="link-button" @click="fillUser(user)">{{ user.username }}</button>
            </td>
            <td>{{ user.roles.join(', ') }}</td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>

<style scoped>
.link-button {
  background: none;
  border: none;
  color: #2563eb;
  cursor: pointer;
  padding: 0;
  font: inherit;
}
</style>
