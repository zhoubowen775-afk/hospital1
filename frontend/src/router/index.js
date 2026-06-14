import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/login', component: () => import('../views/Login.vue'), meta: { public: true } },
  { path: '/', redirect: '/login' },

  // 病人端
  {
    path: '/patient',
    component: () => import('../layouts/PatientLayout.vue'),
    meta: { role: 'patient' },
    children: [
      { path: '', redirect: '/patient/home' },
      { path: 'home', component: () => import('../views/patient/Home.vue') },
      { path: 'booking', component: () => import('../views/patient/Booking.vue') },
      { path: 'appointments', component: () => import('../views/patient/Appointments.vue') },
      { path: 'billing', component: () => import('../views/patient/Billing.vue') },
      { path: 'center', component: () => import('../views/patient/Center.vue') },
    ],
  },

  // 医生端
  {
    path: '/doctor',
    component: () => import('../layouts/MainLayout.vue'),
    meta: { role: 'doctor' },
    children: [
      { path: '', redirect: '/doctor/home' },
      { path: 'home', component: () => import('../views/doctor/Home.vue') },
      { path: 'appointments', component: () => import('../views/doctor/Appointments.vue') },
      { path: 'records', component: () => import('../views/doctor/Records.vue') },
      { path: 'prescribe', component: () => import('../views/doctor/Prescribe.vue') },
      { path: 'ai', component: () => import('../views/doctor/AiAssist.vue') },
      { path: 'editor', component: () => import('../views/doctor/Editor.vue') },
      { path: 'articles', component: () => import('../views/doctor/Articles.vue') },
    ],
  },

  // 管理员端
  {
    path: '/admin',
    component: () => import('../layouts/MainLayout.vue'),
    meta: { role: 'admin' },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', component: () => import('../views/admin/Dashboard.vue') },
      { path: 'doctors', component: () => import('../views/admin/Doctors.vue') },
      { path: 'patients', component: () => import('../views/admin/Patients.vue') },
      { path: 'appointments', component: () => import('../views/admin/Appointments.vue') },
      { path: 'knowledge', component: () => import('../views/admin/Knowledge.vue') },
      { path: 'medicines', component: () => import('../views/admin/Medicines.vue') },
      { path: 'billing', component: () => import('../views/admin/Billing.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 全局守卫：登录态 + 角色控制
router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  const role = localStorage.getItem('role')
  if (to.meta.public) return true
  if (!token) return '/login'
  if (to.meta.role && to.meta.role !== role) {
    if (role === 'admin') return '/admin'
    if (role === 'doctor') return '/doctor'
    return '/patient'
  }
  return true
})

export default router
