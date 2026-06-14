import http from './http'

// ---------- 认证 ----------
export const authApi = {
  login(username, password) {
    // OAuth2 表单格式
    const form = new URLSearchParams()
    form.append('username', username)
    form.append('password', password)
    return http.post('/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
  },
  register(data) {
    return http.post('/auth/register', data)
  },
  me() {
    return http.get('/auth/me')
  },
}

// ---------- 科室 / 医生 ----------
export const doctorApi = {
  departments: () => http.get('/departments'),
  createDepartment: (data) => http.post('/departments', data),
  list: (params) => http.get('/doctors', { params }),
  get: (id) => http.get(`/doctors/${id}`),
  create: (data) => http.post('/doctors', data),
  update: (id, data) => http.put(`/doctors/${id}`, data),
  remove: (id) => http.delete(`/doctors/${id}`),
  myProfile: () => http.get('/doctors/me/profile'),
}

// ---------- 病人 ----------
export const patientApi = {
  list: (params) => http.get('/patients', { params }),
  get: (id) => http.get(`/patients/${id}`),
  create: (data) => http.post('/patients', data),
  update: (id, data) => http.put(`/patients/${id}`, data),
  remove: (id) => http.delete(`/patients/${id}`),
  myProfile: () => http.get('/patients/me/profile'),
}

// ---------- 预约 ----------
export const appointmentApi = {
  list: (params) => http.get('/appointments', { params }),
  create: (data) => http.post('/appointments', data),
  update: (id, data) => http.put(`/appointments/${id}`, data),
  remove: (id) => http.delete(`/appointments/${id}`),
}

// ---------- 病历 ----------
export const recordApi = {
  list: (params) => http.get('/medical-records', { params }),
  get: (id) => http.get(`/medical-records/${id}`),
  create: (data) => http.post('/medical-records', data),
  update: (id, data) => http.put(`/medical-records/${id}`, data),
}

// ---------- 知识库 ----------
export const knowledgeApi = {
  list: (params) => http.get('/knowledge', { params }),
  get: (id) => http.get(`/knowledge/${id}`),
  create: (data) => http.post('/knowledge', data),
  search: (data) => http.post('/knowledge/search', data),
  remove: (id) => http.delete(`/knowledge/${id}`),
  reindex: (id) => http.post(`/knowledge/${id}/reindex`),
  vectorStats: () => http.get('/knowledge/vector/stats'),
  uploadUrl: '/api/v1/knowledge/upload',
}

// ---------- 药品物品 ----------
export const medicineApi = {
  list: (params) => http.get('/medicines', { params }),
  create: (data) => http.post('/medicines', data),
  update: (id, data) => http.put(`/medicines/${id}`, data),
  remove: (id) => http.delete(`/medicines/${id}`),
  changeStock: (id, data) => http.post(`/medicines/${id}/stock`, data),
  logs: (id) => http.get(`/medicines/${id}/logs`),
  importUrl: '/api/v1/medicines/import',
  templateUrl: '/api/v1/medicines/template/download',
}

// ---------- 处方 ----------
export const prescriptionApi = {
  medicineOptions: (params) => http.get('/prescriptions/medicine-options', { params }),
  list: (params) => http.get('/prescriptions', { params }),
  get: (id) => http.get(`/prescriptions/${id}`),
  create: (data) => http.post('/prescriptions', data),
}

// ---------- 缴费账单 ----------
export const billApi = {
  list: (params) => http.get('/bills', { params }),
  create: (data) => http.post('/bills', data),
  pay: (id) => http.post(`/bills/${id}/pay`),
  update: (id, data) => http.put(`/bills/${id}`, data),
  remove: (id) => http.delete(`/bills/${id}`),
}

// ---------- 账号凭证（管理员重置医生/病人账号密码）----------
export const credentialApi = {
  resetDoctor: (doctorId, data) => http.put(`/admin/credentials/doctor/${doctorId}`, data),
  resetPatient: (patientId, data) => http.put(`/admin/credentials/patient/${patientId}`, data),
}

// ---------- 医生作品 ----------
export const articleApi = {
  list: (params) => http.get('/articles', { params }),
  get: (id) => http.get(`/articles/${id}`),
  create: (data) => http.post('/articles', data),
  update: (id, data) => http.put(`/articles/${id}`, data),
}

// ---------- AI ----------
export const aiApi = {
  chat: (data) => http.post('/ai/chat', data),
  diagnose: (data) => http.post('/ai/diagnose', data),
  similarCases: (data) => http.post('/ai/similar-cases', data),
  history: (params) => http.get('/ai/history', { params }),
}

// ---------- 医保 ----------
export const insuranceApi = {
  me: () => http.get('/insurance/me'),
  list: (params) => http.get('/insurance', { params }),
  upsert: (patientId, data) => http.put(`/insurance/${patientId}`, data),
}

// ---------- 统计 ----------
export const statsApi = {
  doctor: () => http.get('/stats/doctor'),
  admin: () => http.get('/stats/admin'),
}
