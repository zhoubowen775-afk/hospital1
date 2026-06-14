<template>
  <div class="page-container">
    <div class="page-title">医生管理</div>
    <el-card>
      <div class="toolbar">
        <el-input v-model="kw" placeholder="搜索医生姓名" style="width: 220px" clearable @input="load" />
        <div class="right">
          <el-button type="primary" @click="openCreate">新增医生</el-button>
          <el-button @click="exportExcel">导出 Excel</el-button>
          <el-upload :action="importUrl" :headers="authHeader" :show-file-list="false"
            :on-success="onImported" accept=".xlsx" style="display: inline-block; margin-left: 12px">
            <el-button>导入 Excel</el-button>
          </el-upload>
        </div>
      </div>

      <el-table :data="list" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="title" label="职称" width="120" />
        <el-table-column prop="education" label="学历" width="80" />
        <el-table-column prop="specialty" label="擅长领域" show-overflow-tooltip />
        <el-table-column label="优秀医生" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.is_featured" type="danger" size="small">推荐</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dlg" :title="form.id ? '编辑医生' : '新增医生'" width="560px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="科室">
          <el-select v-model="form.department_id" style="width: 100%">
            <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="职称"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="学历"><el-input v-model="form.education" /></el-form-item>
        <el-form-item label="擅长领域"><el-input v-model="form.specialty" /></el-form-item>
        <el-form-item label="荣誉"><el-input v-model="form.honor" /></el-form-item>
        <el-form-item label="优秀医生">
          <el-switch v-model="form.is_featured" :active-value="1" :inactive-value="0" />
        </el-form-item>
        <template v-if="!form.id">
          <el-divider content-position="left">医生登录账号</el-divider>
          <el-form-item label="登录账号">
            <el-input v-model="form.username" placeholder="留空则自动生成（doc_姓名）" />
          </el-form-item>
          <el-form-item label="初始密码">
            <el-input v-model="form.password" type="password" show-password
              placeholder="留空默认 123456" />
          </el-form-item>
          <el-alert type="info" :closable="false"
            title="创建后该医生即可用此账号密码登录系统（医生角色）。" />
        </template>
      </el-form>
      <template #footer>
        <el-button @click="dlg = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { doctorApi, knowledgeApi } from '../../api'

const list = ref([])
const departments = ref([])
const kw = ref('')
const dlg = ref(false)
const importUrl = '/api/v1/admin/import/doctors'
const authHeader = { Authorization: `Bearer ${localStorage.getItem('token')}` }

const empty = () => ({
  id: null, name: '', department_id: null, title: '', education: '',
  specialty: '', honor: '', is_featured: 0, username: '', password: '',
})
const form = reactive(empty())

async function load() {
  list.value = await doctorApi.list(kw.value ? { keyword: kw.value } : {})
}
onMounted(async () => {
  departments.value = await doctorApi.departments()
  load()
})

function openCreate() {
  Object.assign(form, empty())
  dlg.value = true
}
function openEdit(row) {
  Object.assign(form, { ...empty(), ...row })
  dlg.value = true
}

async function save() {
  if (form.id) {
    await doctorApi.update(form.id, form)
    ElMessage.success('保存成功')
  } else {
    // 记录提交的账号密码，用于创建成功后提示管理员
    const acc = form.username || `doc_${form.name}`
    const pwd = form.password || '123456'
    await doctorApi.create(form)
    ElMessageBox.alert(
      `医生「${form.name}」账号创建成功，请将以下登录信息告知该医生：<br/><br/>` +
        `<b>登录账号：</b>${acc}<br/><b>初始密码：</b>${pwd}`,
      '创建成功',
      { dangerouslyUseHTMLString: true, confirmButtonText: '我知道了' }
    )
  }
  dlg.value = false
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除医生「${row.name}」？`, '提示', { type: 'warning' })
  await doctorApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}

function onImported(res) {
  ElMessage.success(`导入成功 ${res.imported} 条`)
  load()
}

function exportExcel() {
  downloadExcel('doctors')
}

async function downloadExcel(entity) {
  const resp = await fetch(`/api/v1/admin/export/${entity}`, {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
  })
  if (!resp.ok) {
    ElMessage.error('导出失败')
    return
  }
  const blob = await resp.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${entity}.xlsx`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
}
</style>
