<template>
  <div class="page-container">
    <div class="page-title">病人管理</div>
    <el-card>
      <div class="toolbar">
        <el-input v-model="kw" placeholder="搜索病人姓名" style="width: 220px" clearable @input="load" />
        <div>
          <el-button type="primary" @click="openCreate">新增病人</el-button>
          <el-button @click="downloadExcel('patients')">导出 Excel</el-button>
          <el-upload :action="importUrl" :headers="authHeader" :show-file-list="false"
            :on-success="onImported" accept=".xlsx" style="display: inline-block; margin-left: 12px">
            <el-button>导入 Excel</el-button>
          </el-upload>
        </div>
      </div>

      <el-table :data="list" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="gender" label="性别" width="70" />
        <el-table-column prop="phone" label="电话" width="140" />
        <el-table-column prop="id_card" label="身份证" width="170" />
        <el-table-column prop="address" label="住址" show-overflow-tooltip />
        <el-table-column label="操作" width="140">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dlg" :title="form.id ? '编辑病人' : '新增病人'" width="520px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="性别">
          <el-radio-group v-model="form.gender">
            <el-radio label="男" />
            <el-radio label="女" />
          </el-radio-group>
        </el-form-item>
        <el-form-item label="电话"><el-input v-model="form.phone" /></el-form-item>
        <el-form-item label="身份证"><el-input v-model="form.id_card" /></el-form-item>
        <el-form-item label="住址"><el-input v-model="form.address" /></el-form-item>
        <el-form-item label="过敏史"><el-input v-model="form.allergy" type="textarea" /></el-form-item>
        <template v-if="!form.id">
          <el-form-item label="登录账号"><el-input v-model="form.username" placeholder="留空自动生成" /></el-form-item>
          <el-form-item label="初始密码"><el-input v-model="form.password" placeholder="默认 123456" /></el-form-item>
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
import { patientApi } from '../../api'

const list = ref([])
const kw = ref('')
const dlg = ref(false)
const importUrl = '/api/v1/admin/import/patients'
const authHeader = { Authorization: `Bearer ${localStorage.getItem('token')}` }

const empty = () => ({
  id: null, name: '', gender: '男', phone: '', id_card: '',
  address: '', allergy: '', username: '', password: '',
})
const form = reactive(empty())

async function load() {
  list.value = await patientApi.list(kw.value ? { keyword: kw.value } : {})
}
onMounted(load)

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
    await patientApi.update(form.id, form)
  } else {
    await patientApi.create(form)
  }
  ElMessage.success('保存成功')
  dlg.value = false
  load()
}
async function remove(row) {
  await ElMessageBox.confirm(`确认删除病人「${row.name}」？`, '提示', { type: 'warning' })
  await patientApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}
function onImported(res) {
  ElMessage.success(`导入成功 ${res.imported} 条`)
  load()
}
async function downloadExcel(entity) {
  const resp = await fetch(`/api/v1/admin/export/${entity}`, {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
  })
  if (!resp.ok) return ElMessage.error('导出失败')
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
