<template>
  <div class="login-wrap gradient-bg">
    <el-card class="login-card">
      <div class="brand">
        <el-icon :size="40" color="#f2795b"><FirstAidKit /></el-icon>
        <h2>AI智慧医疗平台</h2>
        <p>用心守护每一份健康 · 智能问诊 · 贴心诊疗</p>
      </div>

      <el-tabs v-model="form.role" class="role-tabs">
        <el-tab-pane label="病人登录" name="patient" />
        <el-tab-pane label="医生登录" name="doctor" />
        <el-tab-pane label="管理员登录" name="admin" />
      </el-tabs>

      <el-form :model="form" @submit.prevent="onLogin">
        <el-form-item>
          <el-input v-model="form.username" placeholder="用户名" size="large" :prefix-icon="User" />
        </el-form-item>
        <el-form-item>
          <el-input v-model="form.password" type="password" placeholder="密码" size="large"
            :prefix-icon="Lock" show-password @keyup.enter="onLogin" />
        </el-form-item>
        <el-button type="primary" size="large" style="width: 100%" :loading="loading" @click="onLogin">
          登 录
        </el-button>
      </el-form>

      <div class="register-link">
        还没有账号？<el-link type="primary" :underline="false" @click="registerVisible = true">立即注册</el-link>
        <span class="register-hint">（仅支持病人注册）</span>
      </div>

      <div class="tips">
        <p>演示账号（密码见括号）：</p>
        <el-tag size="small" @click="fill('admin', 'admin123')">admin / admin123</el-tag>
        <el-tag size="small" type="success" @click="fill('doctor1', '123456')">doctor1 / 123456</el-tag>
        <el-tag size="small" type="warning" @click="fill('patient1', '123456')">patient1 / 123456</el-tag>
      </div>
    </el-card>

    <!-- 病人注册 -->
    <el-dialog v-model="registerVisible" title="病人注册" width="420px" append-to-body>
      <el-form ref="regFormRef" :model="regForm" :rules="regRules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="regForm.username" placeholder="用于登录，4-20位" />
        </el-form-item>
        <el-form-item label="姓名" prop="real_name">
          <el-input v-model="regForm.real_name" placeholder="真实姓名" />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="regForm.phone" placeholder="选填" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="regForm.password" type="password" show-password placeholder="至少6位" />
        </el-form-item>
        <el-form-item label="确认密码" prop="confirm">
          <el-input v-model="regForm.confirm" type="password" show-password placeholder="再次输入密码"
            @keyup.enter="onRegister" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="registerVisible = false">取消</el-button>
        <el-button type="primary" :loading="regLoading" @click="onRegister">注 册</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '../store/auth'
import { authApi } from '../api'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const form = reactive({ username: '', password: '', role: 'patient' })

function fill(u, p) {
  form.username = u
  form.password = p
}

// ---------- 注册 ----------
const registerVisible = ref(false)
const regLoading = ref(false)
const regFormRef = ref(null)
const regForm = reactive({
  username: '', real_name: '', phone: '', password: '', confirm: '',
})
const regRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 4, max: 20, message: '用户名长度 4-20 位', trigger: 'blur' },
  ],
  real_name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码至少 6 位', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    {
      validator: (_rule, value, cb) =>
        value === regForm.password ? cb() : cb(new Error('两次密码不一致')),
      trigger: 'blur',
    },
  ],
}

async function onRegister() {
  await regFormRef.value.validate()
  regLoading.value = true
  try {
    await authApi.register({
      username: regForm.username,
      password: regForm.password,
      role: 'patient',
      real_name: regForm.real_name,
      phone: regForm.phone,
    })
    ElMessage.success('注册成功，请登录')
    // 自动回填到登录框
    form.role = 'patient'
    form.username = regForm.username
    form.password = regForm.password
    registerVisible.value = false
    Object.assign(regForm, { username: '', real_name: '', phone: '', password: '', confirm: '' })
  } catch (e) {
    // 错误已由 http 拦截器提示（如用户名已存在）
  } finally {
    regLoading.value = false
  }
}

async function onLogin() {
  if (!form.username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    ElMessage.success('登录成功')
    router.push(auth.homeRoute())
  } catch (e) {
    // 错误已由拦截器提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.login-card {
  width: 420px;
  border-radius: 16px;
  padding: 10px 20px 20px;
}
.brand {
  text-align: center;
  margin-bottom: 10px;
}
.brand h2 {
  margin: 8px 0 4px;
  color: #303133;
}
.brand p {
  margin: 0;
  color: #909399;
  font-size: 13px;
}
.role-tabs {
  margin-bottom: 10px;
}
.register-link {
  margin-top: 14px;
  text-align: center;
  font-size: 13px;
  color: #606266;
}
.register-hint {
  color: #c0c4cc;
  font-size: 12px;
}
.tips {
  margin-top: 16px;
  font-size: 12px;
  color: #909399;
}
.tips .el-tag {
  margin: 4px 6px 0 0;
  cursor: pointer;
}
</style>
