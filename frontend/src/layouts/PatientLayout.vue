<template>
  <el-container class="layout">
    <el-header class="header gradient-bg">
      <div class="brand">
        <el-icon :size="26"><FirstAidKit /></el-icon>
        <span>AI智慧医疗平台</span>
      </div>
      <el-menu mode="horizontal" :default-active="route.path" router
        background-color="transparent" text-color="#ffffffcc" active-text-color="#fff"
        class="nav">
        <el-menu-item index="/patient/home">首页</el-menu-item>
        <el-menu-item index="/patient/booking">预约挂号</el-menu-item>
        <el-menu-item index="/patient/appointments">我的预约</el-menu-item>
        <el-menu-item index="/patient/billing">缴费/医保</el-menu-item>
        <el-menu-item index="/patient/center">病人中心</el-menu-item>
      </el-menu>
      <div class="right">
        <span>{{ auth.realName }}</span>
        <el-button link style="color: #fff" @click="onLogout">退出</el-button>
      </div>
    </el-header>
    <el-main>
      <router-view />
    </el-main>

    <!-- 右下角 AI 智能助手 -->
    <AiChat scene="consult" />
  </el-container>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../store/auth'
import AiChat from '../components/AiChat.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

function onLogout() {
  auth.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  height: 100%;
}
.header {
  display: flex;
  align-items: center;
  color: #fff;
  padding: 0 24px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: 600;
}
.nav {
  margin-left: 40px;
  border-bottom: none;
  flex: 1;
}
.right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.el-main {
  background: #f0f2f5;
}
</style>
