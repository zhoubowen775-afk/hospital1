<template>
  <div class="page-container">
    <div class="page-title">我的预约</div>
    <el-card>
      <el-table :data="list" stripe>
        <el-table-column prop="patient_name" label="病人" width="100" />
        <el-table-column prop="cause" label="病因" show-overflow-tooltip />
        <el-table-column prop="appoint_time" label="预约时间" width="180">
          <template #default="{ row }">{{ fmt(row.appoint_time) }}</template>
        </el-table-column>
        <el-table-column prop="advice" label="治疗建议" show-overflow-tooltip />
        <el-table-column label="状态" width="140">
          <template #default="{ row }">
            <el-tag v-if="row.is_urgent" type="danger" effect="dark" size="small"
              style="margin-right: 4px">紧急</el-tag>
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" link type="danger"
              @click="cancel(row)">取消</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { appointmentApi } from '../../api'

const list = ref([])

const statusMap = {
  pending: ['待就诊', 'warning'],
  visiting: ['就诊中', 'primary'],
  done: ['已完成', 'success'],
  canceled: ['已取消', 'info'],
}
const statusText = (s) => (statusMap[s] || [s])[0]
const statusType = (s) => (statusMap[s] || ['', 'info'])[1]
const fmt = (t) => (t ? new Date(t).toLocaleString('zh-CN') : '—')

async function load() {
  list.value = await appointmentApi.list()
}
onMounted(load)

async function cancel(row) {
  await ElMessageBox.confirm('确认取消该预约？', '提示', { type: 'warning' })
  await appointmentApi.update(row.id, { status: 'canceled' })
  ElMessage.success('已取消')
  load()
}
</script>
