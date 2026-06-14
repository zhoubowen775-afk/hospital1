<template>
  <div class="page-container">
    <div class="page-title">预约管理</div>
    <el-card>
      <div class="toolbar">
        <el-select v-model="deptFilter" placeholder="按科室筛选" clearable style="width: 180px" @change="load">
          <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
        </el-select>
        <el-select v-model="statusFilter" placeholder="按状态筛选" clearable style="width: 160px; margin-left: 12px" @change="load">
          <el-option label="待就诊" value="pending" />
          <el-option label="就诊中" value="visiting" />
          <el-option label="已完成" value="done" />
          <el-option label="已取消" value="canceled" />
        </el-select>
      </div>

      <el-table :data="list" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="patient_name" label="病人姓名" width="110" />
        <el-table-column prop="cause" label="病因" show-overflow-tooltip />
        <el-table-column label="预约时间" width="170">
          <template #default="{ row }">{{ fmt(row.appoint_time) }}</template>
        </el-table-column>
        <el-table-column prop="advice" label="治疗建议" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="90">
          <template #default="{ row }">
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { appointmentApi, doctorApi } from '../../api'

const list = ref([])
const departments = ref([])
const deptFilter = ref(null)
const statusFilter = ref(null)

const statusMap = {
  pending: ['待就诊', 'warning'], visiting: ['就诊中', 'primary'],
  done: ['已完成', 'success'], canceled: ['已取消', 'info'],
}
const statusText = (s) => (statusMap[s] || [s])[0]
const statusType = (s) => (statusMap[s] || ['', 'info'])[1]
const fmt = (t) => (t ? new Date(t).toLocaleString('zh-CN') : '—')

async function load() {
  const params = {}
  if (deptFilter.value) params.department_id = deptFilter.value
  if (statusFilter.value) params.status = statusFilter.value
  list.value = await appointmentApi.list(params)
}
onMounted(async () => {
  departments.value = await doctorApi.departments()
  load()
})

async function remove(row) {
  await ElMessageBox.confirm('确认删除该预约？', '提示', { type: 'warning' })
  await appointmentApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}
</script>

<style scoped>
.toolbar {
  margin-bottom: 16px;
}
</style>
