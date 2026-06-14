<template>
  <el-container class="layout">
    <el-aside :width="collapsed ? '64px' : '220px'" class="aside">
      <div class="logo">
        <el-icon :size="24"><FirstAidKit /></el-icon>
        <span v-show="!collapsed">智慧医疗</span>
      </div>
      <el-menu :default-active="route.path" :collapse="collapsed" router
        background-color="transparent" text-color="#fff0e8" active-text-color="#ffffff">
        <el-menu-item v-for="m in menus" :key="m.path" :index="m.path">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.label }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <el-icon class="collapse-btn" @click="collapsed = !collapsed"><Fold /></el-icon>
        <span class="title">{{ roleTitle }}</span>
        <div class="right">
          <span>{{ auth.realName }}（{{ roleTitle }}）</span>
          <el-button link type="primary" @click="onLogout">退出</el-button>
        </div>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../store/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const collapsed = ref(false)

const roleTitle = computed(() => (auth.role === 'admin' ? '管理员' : '医生'))

const adminMenus = [
  { path: '/admin/dashboard', label: '数据看板', icon: 'DataBoard' },
  { path: '/admin/doctors', label: '医生管理', icon: 'UserFilled' },
  { path: '/admin/patients', label: '病人管理', icon: 'User' },
  { path: '/admin/appointments', label: '预约管理', icon: 'Calendar' },
  { path: '/admin/medicines', label: '药品管理', icon: 'FirstAidKit' },
  { path: '/admin/billing', label: '缴费医保', icon: 'Money' },
  { path: '/admin/knowledge', label: '知识库管理', icon: 'Collection' },
]
const doctorMenus = [
  { path: '/doctor/home', label: '工作台', icon: 'HomeFilled' },
  { path: '/doctor/appointments', label: '预约管理', icon: 'Calendar' },
  { path: '/doctor/records', label: '病历管理', icon: 'Document' },
  { path: '/doctor/prescribe', label: '开处方', icon: 'FirstAidKit' },
  { path: '/doctor/ai', label: 'AI辅助诊疗', icon: 'MagicStick' },
  { path: '/doctor/editor', label: '在线创作', icon: 'EditPen' },
  { path: '/doctor/articles', label: '我的作品', icon: 'Notebook' },
]
const menus = computed(() => (auth.role === 'admin' ? adminMenus : doctorMenus))

function onLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  height: 100%;
}
.aside {
  background: linear-gradient(180deg, #ff9a6c 0%, #f2795b 100%);
  transition: width 0.2s;
  box-shadow: 2px 0 12px rgba(242, 121, 91, 0.18);
}
.aside :deep(.el-menu) {
  border-right: none;
}
.aside :deep(.el-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.22) !important;
  border-radius: 10px;
  margin: 4px 8px;
}
.aside :deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.12) !important;
  border-radius: 10px;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding-left: 20px;
  color: #fff;
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 1px;
}
.header {
  display: flex;
  align-items: center;
  background: #fff;
  border-bottom: 1px solid #f7e8e0;
  box-shadow: 0 2px 8px rgba(242, 121, 91, 0.05);
}
.collapse-btn {
  cursor: pointer;
  font-size: 20px;
}
.header .title {
  margin-left: 16px;
  font-weight: 600;
}
.header .right {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 12px;
}
.el-main {
  background: #fdf6f1;
}
</style>
