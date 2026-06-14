<template>
  <div class="page-container">
    <div class="page-title">医生工作台 · {{ auth.realName }}</div>

    <el-row :gutter="20">
      <el-col :span="6" v-for="c in cards" :key="c.label">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">{{ c.label }}</div>
          <div class="stat-number" :style="{ color: c.color }">{{ c.value }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>科室预约分布</template>
          <div ref="chartRef" style="height: 300px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>AI 诊疗助手（快速）</template>
          <el-input v-model="symptoms" type="textarea" :rows="3" placeholder="输入患者病情描述" />
          <el-button type="primary" style="margin-top: 10px" :loading="loading" @click="quickDiagnose">
            生成初步诊断
          </el-button>
          <div v-if="result" class="ai-box">{{ result }}</div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import { aiApi, statsApi } from '../../api'
import { useAuthStore } from '../../store/auth'

const auth = useAuthStore()
const stats = ref({ today_appointments: 0, today_pending: 0, history_treated: 0, department_distribution: [] })
const chartRef = ref(null)
const symptoms = ref('')
const result = ref('')
const loading = ref(false)

const cards = computed(() => [
  { label: '今日预约', value: stats.value.today_appointments, color: '#1e88e5' },
  { label: '今日待诊', value: stats.value.today_pending, color: '#fb8c00' },
  { label: '历史诊疗', value: stats.value.history_treated, color: '#43a047' },
  { label: '科室数', value: stats.value.department_distribution.length, color: '#8e24aa' },
])

onMounted(async () => {
  stats.value = await statsApi.doctor()
  await nextTick()
  renderChart()
})

function renderChart() {
  if (!chartRef.value) return
  const chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'item' },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        data: stats.value.department_distribution.length
          ? stats.value.department_distribution
          : [{ name: '暂无数据', value: 1 }],
      },
    ],
  })
}

async function quickDiagnose() {
  if (!symptoms.value.trim()) return
  loading.value = true
  try {
    const res = await aiApi.diagnose({ symptoms: symptoms.value })
    result.value = res.analysis
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.stat-label {
  color: #909399;
  font-size: 14px;
}
.ai-box {
  margin-top: 12px;
  background: #f0f9ff;
  padding: 12px;
  border-radius: 8px;
  white-space: pre-wrap;
  max-height: 200px;
  overflow-y: auto;
  font-size: 13px;
}
</style>
