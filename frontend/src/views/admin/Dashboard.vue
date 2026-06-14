<template>
  <div class="page-container">
    <div class="page-title">数据看板</div>
    <el-row :gutter="20">
      <el-col :span="6" v-for="c in cards" :key="c.label">
        <el-card class="stat-card gradient-bg" shadow="hover">
          <div class="stat-label">{{ c.label }}</div>
          <div class="stat-number">{{ c.value }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>预约状态分布</template>
          <div ref="statusChart" style="height: 320px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>各科室医生数量</template>
          <div ref="deptChart" style="height: 320px"></div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { statsApi } from '../../api'

const data = ref({ totals: {}, appointment_status: [], doctor_by_department: [] })
const statusChart = ref(null)
const deptChart = ref(null)

const cards = computed(() => [
  { label: '医生总数', value: data.value.totals.doctors || 0 },
  { label: '病人总数', value: data.value.totals.patients || 0 },
  { label: '预约总数', value: data.value.totals.appointments || 0 },
  { label: '知识文档', value: data.value.totals.knowledge_docs || 0 },
])

onMounted(async () => {
  data.value = await statsApi.admin()
  await nextTick()
  renderCharts()
})

function renderCharts() {
  const s = echarts.init(statusChart.value)
  s.setOption({
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [{ type: 'pie', radius: '65%', data: data.value.appointment_status }],
  })
  const d = echarts.init(deptChart.value)
  d.setOption({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: data.value.doctor_by_department.map((x) => x.name) },
    yAxis: { type: 'value' },
    series: [{ type: 'bar', data: data.value.doctor_by_department.map((x) => x.value),
      itemStyle: { color: '#1e88e5' }, barWidth: '50%' }],
  })
}
</script>

<style scoped>
.stat-card {
  color: #fff;
}
.stat-label {
  font-size: 14px;
  opacity: 0.9;
}
:deep(.stat-card .el-card__body) {
  background: linear-gradient(135deg, #1e88e5, #26a69a);
}
</style>
