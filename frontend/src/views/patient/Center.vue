<template>
  <div class="page-container">
    <div class="page-title">病人中心</div>
    <el-tabs v-model="tab" type="border-card">
      <!-- 治疗情况 -->
      <el-tab-pane label="治疗情况" name="condition">
        <el-empty v-if="records.length === 0" description="暂无病历记录" />
        <el-timeline v-else>
          <el-timeline-item v-for="r in records" :key="r.id" :timestamp="fmt(r.created_at)"
            placement="top">
            <el-card>
              <p><b>当前病情：</b>{{ r.condition || '—' }}</p>
              <p><b>诊断结果：</b>{{ r.diagnosis || '—' }}</p>
              <p><b>恢复情况：</b>{{ r.recovery || '—' }}</p>
            </el-card>
          </el-timeline-item>
        </el-timeline>
      </el-tab-pane>

      <!-- 相似病例 + 病因分析 -->
      <el-tab-pane label="相似病例 / 病因分析" name="similar">
        <el-input v-model="symptoms" type="textarea" :rows="3"
          placeholder="输入您的症状，AI 将分析病因并推荐相似病例" />
        <el-button type="primary" style="margin-top: 12px" :loading="aiLoading" @click="analyze">
          AI 分析
        </el-button>

        <div v-if="analysis" class="ai-result">
          <h4>AI 病因分析</h4>
          <div class="analysis-text">{{ analysis }}</div>
        </div>

        <div v-if="similar.length" style="margin-top: 16px">
          <h4>相似历史病例</h4>
          <el-table :data="similar" stripe>
            <el-table-column prop="title" label="病例" />
            <el-table-column prop="disease" label="疾病" width="120" />
            <el-table-column prop="treatment" label="治疗方案" show-overflow-tooltip />
            <el-table-column prop="outcome" label="治疗结果" show-overflow-tooltip />
            <el-table-column prop="score" label="相似度" width="90" />
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 医保信息 -->
      <el-tab-pane label="医保信息" name="insurance">
        <el-descriptions v-if="insurance" :column="2" border>
          <el-descriptions-item label="医保类型">{{ insurance.insurance_type }}</el-descriptions-item>
          <el-descriptions-item label="报销比例">
            {{ (insurance.reimburse_ratio * 100).toFixed(0) }}%
          </el-descriptions-item>
          <el-descriptions-item label="累计费用">¥{{ insurance.total_amount }}</el-descriptions-item>
          <el-descriptions-item label="已报销">¥{{ insurance.reimbursed_amount }}</el-descriptions-item>
        </el-descriptions>
        <el-empty v-else description="暂无医保信息" />
      </el-tab-pane>

      <!-- 遗嘱管理 -->
      <el-tab-pane label="遗嘱管理" name="will">
        <el-alert type="info" :closable="false"
          title="遗嘱管理（演示）" description="支持上传 / 查看 / 下载遗嘱文件。此处为占位界面。" />
        <el-upload style="margin-top: 16px" :auto-upload="false" drag>
          <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
          <div class="el-upload__text">拖拽文件到此或<em>点击上传</em></div>
        </el-upload>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { aiApi, insuranceApi, recordApi } from '../../api'

const tab = ref('condition')
const records = ref([])
const insurance = ref(null)
const symptoms = ref('')
const analysis = ref('')
const similar = ref([])
const aiLoading = ref(false)

const fmt = (t) => (t ? new Date(t).toLocaleString('zh-CN') : '')

onMounted(async () => {
  records.value = await recordApi.list()
  try {
    insurance.value = await insuranceApi.me()
  } catch (e) {
    insurance.value = null
  }
})

async function analyze() {
  if (!symptoms.value.trim()) return
  aiLoading.value = true
  try {
    const res = await aiApi.diagnose({ symptoms: symptoms.value })
    analysis.value = res.analysis
    similar.value = res.similar_cases
  } finally {
    aiLoading.value = false
  }
}
</script>

<style scoped>
.ai-result {
  margin-top: 16px;
  background: #f0f9ff;
  padding: 16px;
  border-radius: 8px;
}
.analysis-text {
  white-space: pre-wrap;
  line-height: 1.6;
  color: #303133;
}
</style>
