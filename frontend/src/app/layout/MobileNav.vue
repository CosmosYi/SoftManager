<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { buildNavigationItems } from '../navigation'
import { useAuthStore } from '../../modules/auth/store'

const route = useRoute()
const auth = useAuthStore()
const props = withDefaults(defineProps<{ unreadCount?: number }>(), {
  unreadCount: 0,
})
const navItems = computed(() => buildNavigationItems(auth.roles))

const mobileNavItems = computed(() => {
  // 只显示最常用的4个导航项
  const items = navItems.value.slice(0, 4)
  return items.map(item => ({
    ...item,
    icon: getIconForRoute(item.to)
  }))
})

function getIconForRoute(path: string) {
  if (path.includes('reservations')) return 'Calendar'
  if (path.includes('seats')) return 'Location'
  if (path.includes('notifications')) return 'Bell'
  if (path.includes('dashboard') || path === '/') return 'HomeFilled'
  return 'Grid'
}

const unreadCount = computed(() => props.unreadCount)
</script>

<template>
  <div class="mobile-nav">
    <router-link
      v-for="item in mobileNavItems"
      :key="item.to"
      :to="item.to"
      class="nav-item"
      :class="{ active: route.path === item.to }"
    >
      <el-icon :size="20">
        <component :is="item.icon" />
      </el-icon>
      <span>{{ item.label }}</span>
      <el-badge
        v-if="item.to.includes('notifications') && unreadCount > 0"
        :value="unreadCount"
        class="badge"
      />
    </router-link>
  </div>
</template>

<style scoped>
.mobile-nav {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  display: none;
  background: #fff;
  border-top: 1px solid #e5e7eb;
  padding: 8px 0 calc(8px + env(safe-area-inset-bottom));
  z-index: 1000;
  box-shadow: 0 -2px 8px rgba(0, 0, 0, 0.05);
}

.nav-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  color: #6b7280;
  font-size: 12px;
  position: relative;
  padding: 4px 0;
  transition: all 0.3s ease;
}

.nav-item:active {
  transform: scale(0.95);
}

.nav-item.active {
  color: #3b82f6;
  font-weight: 600;
}

.nav-item.active .el-icon {
  transform: scale(1.1);
}

.badge {
  position: absolute;
  top: 0;
  right: 20%;
}

@media (max-width: 768px) {
  .mobile-nav {
    display: flex;
  }
}
</style>
