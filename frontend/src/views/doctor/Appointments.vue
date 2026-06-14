<template>
  <div class="page-container">
    <div class="page-title">预约管理</div>
    <el-card>
      <el-radio-group v-model="filter" @change="load" style="margin-bottom: 16px">
        <el-radio-button label="">全部</el-radio-button>
        <el-radio-button label="pending">待就诊</el-radio-button>
        <el-radio-button label="visiting">就诊中</el-radio-button>
        <el-radio-button label="done">已完成</el-radio-button>
      </el-radio-group>

      <el-table :data="list" stripe>
        <el-table-column prop="patient_name" label="病人" width="100" />
        <el-table-column prop="cause" label="病因" show-overflow-tooltip />
        <el-table-column label="预约时间" width="170">
          <template #default="{ row }">{{ fmt(row.appoint_time) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240">
          <template #default="{ row }">
            <el-button link type="primary" @click="setStatus(row, 'visiting')">就诊</el-button>
            <el-button link type="success" @click="setStatus(row, 'done')">完成</el-button>
            <el-button link type="warning" @click="addAdvice(row)">治疗建议</el-button>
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
const filter = ref('')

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
  list.value = await appointmentApi.list(filter.value ? { status: filter.value } : {})
}
onMounted(load)

async function setStatus(row, status) {
  await appointmentApi.update(row.id, { status })
  ElMessage.success('状态已更新')
  load()
}

async function addAdvice(row) {
  const { value } = await ElMessageBox.prompt('请输入治疗建议', '治疗建议', {
    inputType: 'textarea',
    inputValue: row.advice,
  })
  await appointmentApi.update(row.id, { advice: value })
  ElMessage.success('已保存')
  load()
}
</script>
