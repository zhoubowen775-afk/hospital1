<template>
  <div class="page-container">
    <div class="page-title">AI 辅助诊疗</div>
    <el-row :gutter="20">
      <el-col :span="10">
        <el-card>
          <template #header>输入患者病情</template>
          <el-input v-model="symptoms" type="textarea" :rows="8"
            placeholder="请详细描述患者症状、体征、病史等信息…" />
          <el-button type="primary" size="large" style="width: 100%; margin-top: 12px"
            :loading="loading" @click="run">
            <el-icon><MagicStick /></el-icon> 开始 AI 分析
          </el-button>
          <p class="hint">系统将自动检索历史病例 + 医疗知识库 + 大模型综合分析</p>
        </el-card>
      </el-col>

      <el-col :span="14">
        <el-card v-loading="loading">
          <template #header>诊疗分析结果</template>
          <el-empty v-if="!result" description="等待分析…" />
          <template v-else>
            <div class="analysis">{{ result.analysis }}</div>

            <el-divider>相似历史病例</el-divider>
            <el-table :data="result.similar_cases" size="small">
              <el-table-column prop="title" label="病例" />
              <el-table-column prop="disease" label="疾病" width="110" />
              <el-table-column prop="treatment" label="治疗方案" show-overflow-tooltip />
              <el-table-column prop="score" label="相似度" width="80" />
            </el-table>

            <el-divider>知识库引用</el-divider>
            <el-tag v-for="(r, i) in result.references" :key="i" style="margin: 4px"
              type="info">{{ r.title }}</el-tag>
          </template>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { aiApi } from '../../api'

const symptoms = ref('')
const result = ref(null)
const loading = ref(false)

async function run() {
  if (!symptoms.value.trim()) return
  loading.value = true
  result.value = null
  try {
    result.value = await aiApi.diagnose({ symptoms: symptoms.value })
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.hint {
  color: #909399;
  font-size: 12px;
  margin-top: 10px;
}
.analysis {
  white-space: pre-wrap;
  line-height: 1.7;
  background: #f0f9ff;
  padding: 16px;
  border-radius: 8px;
}
</style>
