<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useAuthStore } from '../stores/auth'
import { ElMessage } from 'element-plus'
import { Bell, Calendar, Lock, MagicStick, Setting, User, UserFilled } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'

const auth = useAuthStore()
const loading = ref(false)
const formRef = ref<FormInstance>()

const form = reactive({
  username: 'student001',
  password: 'pass123'
})

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度在 3 到 20 个字符', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少 6 个字符', trigger: 'blur' }
  ]
}

async function submit() {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (!valid) return

    loading.value = true
    try {
      await auth.login(form.username, form.password)
      ElMessage.success('登录成功！')
    } catch (err) {
      ElMessage.error(err instanceof Error ? err.message : '登录失败')
    } finally {
      loading.value = false
    }
  })
}

function fillStudent() {
  form.username = 'student001'
  form.password = 'pass123'
}

function fillAdmin() {
  form.username = 'admin001'
  form.password = 'admin123'
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card">
      <section class="auth-hero">
        <div class="auth-hero-copy">
          <p class="eyebrow">软件过程管理 26-30组</p>
          <h1>智能自习室座位预约系统</h1>
        </div>
        <div class="auth-feature-list">
          <div class="auth-feature-item">
            <el-icon><Calendar /></el-icon>
            <span>预约座位与历史记录</span>
          </div>
          <div class="auth-feature-item">
            <el-icon><Bell /></el-icon>
            <span>签到、通知与违约处理</span>
          </div>
          <div class="auth-feature-item">
            <el-icon><Setting /></el-icon>
            <span>自习室、座位与权限管理</span>
          </div>
          <div class="auth-feature-item">
            <el-icon><MagicStick /></el-icon>
            <span>智能助手与 Agent 自动预约</span>
          </div>
        </div>
        <div class="auth-account-list">
          <el-alert type="info" :closable="false" show-icon>
            <template #title>
              <div style="font-size: 14px; font-weight: normal;">
                <div><strong>学生账号：</strong>student001 / pass123</div>
                <div><strong>管理员账号：</strong>admin001 / admin123</div>
                <div><strong>系统管理员：</strong>sysadmin / admin123</div>
              </div>
            </template>
          </el-alert>
        </div>
      </section>

      <section class="auth-panel">
        <div class="page-header">
          <div>
            <h2>登录</h2>
            <p>根据账号角色自动进入学生端或管理端。</p>
          </div>
        </div>

        <el-space :size="12" style="width: 100%; margin-bottom: 24px;">
          <el-button style="flex: 1;" @click="fillStudent">
            <el-icon><User /></el-icon>
            填入学生账号
          </el-button>
          <el-button style="flex: 1;" @click="fillAdmin">
            <el-icon><UserFilled /></el-icon>
            填入管理员账号
          </el-button>
        </el-space>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-width="0"
          size="large"
          @submit.prevent="submit"
        >
          <el-form-item prop="username" style="margin-bottom: 20px;">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              :prefix-icon="User"
              clearable
            />
          </el-form-item>

          <el-form-item prop="password" style="margin-bottom: 24px;">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              :prefix-icon="Lock"
              show-password
              @keyup.enter="submit"
            />
          </el-form-item>

          <el-form-item style="margin-bottom: 0;">
            <el-button
              type="primary"
              :loading="loading"
              style="width: 100%; margin-top: 8px;"
              size="large"
              @click="submit"
            >
              {{ loading ? '登录中...' : '登录系统' }}
            </el-button>
          </el-form-item>
        </el-form>
      </section>
    </div>
  </div>
</template>

<style scoped>
.auth-feature-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.auth-feature-item .el-icon {
  color: #2563eb;
}
</style>
