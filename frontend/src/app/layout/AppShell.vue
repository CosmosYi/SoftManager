<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { SwitchButton } from '@element-plus/icons-vue'

import { useSystemClock } from '../../shared/composables/useSystemClock'
import { buildNavigationItems } from '../navigation'
import { useAuthStore } from '../../modules/auth/store'
import MobileNav from './MobileNav.vue'
import AssistantWidget from '../../modules/assistant/components/AssistantWidget.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const { formattedCurrentTime, timezone, ready } = useSystemClock()
const navItems = computed(() => buildNavigationItems(auth.roles))

const groupedItems = computed(() => {
  const groups = new Map<string, typeof navItems.value>()
  navItems.value.forEach((item) => {
    const current = groups.get(item.section) ?? []
    current.push(item)
    groups.set(item.section, current)
  })
  return Array.from(groups.entries()).map(([section, items]) => ({ section, items }))
})

const breadcrumbs = computed(() => {
  const current = navItems.value.find(item => item.to === route.path)
  if (!current) return []

  return [
    { label: '首页', path: '/' },
    { label: current.label, path: current.to }
  ]
})

function logout() {
  auth.logout()
  ElMessage.success('已退出登录')
}

function handleMenuSelect(path: string) {
  router.push(path)
}
</script>

<template>
  <el-container class="app-shell">
    <el-aside width="280px" class="sidebar">
      <div class="sidebar-header">
        <p class="eyebrow">自习座位预约系统</p>
        <h1 class="sidebar-title">Study Seat</h1>
        <el-tag type="info" size="small" style="margin-top: 8px;">
          {{ auth.realName }} · {{ auth.roles.join(', ') }}
        </el-tag>
        <el-tag
          v-if="auth.roles.includes('student')"
          :type="auth.creditScore >= 80 ? 'success' : auth.creditScore >= 60 ? 'warning' : 'danger'"
          size="small"
          style="margin-top: 8px;"
        >
          ⭐ 信用分: {{ auth.creditScore || 100 }}
        </el-tag>
      </div>

      <el-scrollbar class="nav-scrollbar">
        <el-menu
          :default-active="route.path"
          class="sidebar-menu"
          @select="handleMenuSelect"
        >
          <template v-for="group in groupedItems" :key="group.section">
            <el-menu-item-group :title="group.section === 'student' ? '学生端' : '管理端'">
              <el-menu-item
                v-for="item in group.items"
                :key="item.to"
                :index="item.to"
              >
                <template #title>
                  <div class="menu-item-content">
                    <span class="menu-label">{{ item.label }}</span>
                    <small class="menu-desc">{{ item.description }}</small>
                  </div>
                </template>
              </el-menu-item>
            </el-menu-item-group>
          </template>
        </el-menu>
      </el-scrollbar>

      <div class="sidebar-footer">
        <el-button type="danger" plain style="width: 100%;" @click="logout">
          <el-icon><SwitchButton /></el-icon>
          退出登录
        </el-button>
      </div>
    </el-aside>

    <el-container class="main-container">
      <el-header height="60px" class="page-header">
        <div class="header-content">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item
              v-for="crumb in breadcrumbs"
              :key="crumb.path"
              :to="crumb.path === route.path ? undefined : crumb.path"
            >
              {{ crumb.label }}
            </el-breadcrumb-item>
          </el-breadcrumb>
          <div class="system-clock">
            <span class="system-clock-label">系统时间</span>
            <span>{{ ready ? formattedCurrentTime : '同步中...' }}</span>
            <span class="system-clock-timezone">{{ timezone }}</span>
          </div>
        </div>
      </el-header>

      <el-main class="page-content">
        <RouterView />
      </el-main>
    </el-container>

    <MobileNav />

    <!-- 智能助手桌宠 -->
    <AssistantWidget />
  </el-container>
</template>

<style scoped>
.app-shell {
  height: 100vh;
}

.sidebar {
  background: linear-gradient(180deg, #1e293b 0%, #0f172a 100%);
  display: flex;
  flex-direction: column;
  border-right: 1px solid rgba(255, 255, 255, 0.1);
}

.sidebar-header {
  padding: 24px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.eyebrow {
  color: rgba(255, 255, 255, 0.6);
  font-size: 12px;
  margin: 0 0 4px 0;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.sidebar-title {
  color: #fff;
  font-size: 24px;
  font-weight: 700;
  margin: 0;
}

.nav-scrollbar {
  flex: 1;
  padding: 12px 0;
}

.sidebar-menu {
  border: none;
  background: transparent;
}

.sidebar-menu :deep(.el-menu-item-group__title) {
  color: rgba(255, 255, 255, 0.5);
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  padding: 12px 20px 8px;
}

.sidebar-menu :deep(.el-menu-item) {
  color: rgba(255, 255, 255, 0.8);
  margin: 4px 12px;
  border-radius: 8px;
  transition: all 0.3s ease;
  height: auto;
  min-height: 56px;
  padding: 8px 16px;
  line-height: 1.4;
}

.sidebar-menu :deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
}

.sidebar-menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: #fff;
  font-weight: 600;
}

.menu-item-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
}

.menu-label {
  font-size: 14px;
  line-height: 1.4;
}

.menu-desc {
  font-size: 11px;
  opacity: 0.7;
  line-height: 1.3;
  white-space: normal;
  word-break: break-word;
}

.sidebar-footer {
  padding: 16px 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.main-container {
  background: #f5f7fa;
}

.page-header {
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  padding: 0 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.header-content {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.system-clock {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #475569;
  font-size: 13px;
  white-space: nowrap;
}

.system-clock-label {
  color: #0f172a;
  font-weight: 600;
}

.system-clock-timezone {
  color: #64748b;
}

.page-content {
  padding: 24px;
  overflow-y: auto;
}

@media (max-width: 768px) {
  .sidebar {
    display: none;
  }

  .page-content {
    padding: 16px;
    padding-bottom: calc(16px + 60px + env(safe-area-inset-bottom));
  }

  .page-header {
    padding: 0 16px;
  }

  .header-content {
    flex-direction: column;
    align-items: flex-start;
    justify-content: center;
    gap: 6px;
  }

  .system-clock {
    font-size: 12px;
  }
}
</style>
