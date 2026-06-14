<template>
  <div class="page-container">
    <div class="page-title">病历管理</div>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card>
          <template #header>病人列表</template>
          <el-input v-model="kw" placeholder="搜索病人" @input="loadPatients" clearable />
          <el-table :data="patients" highlight-current-row @current-change="selectPatient"
            style="margin-top: 10px" height="500">
            <el-table-column prop="name" label="姓名" />
            <el-table-column prop="gender" label="性别" width="60" />
            <el-table-column prop="phone" label="电话" />
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="rec-header">
              <span>病历编辑 {{ current ? '· ' + current.name : '' }}</span>
              <el-button v-if="current" type="primary" size="small" @click="save">保存病历</el-button>
            </div>
          </template>
          <el-empty v-if="!current" description="请从左侧选择病人" />
          <el-form v-else label-width="90px">
            <el-form-item label="当前病情">
              <el-input v-model="form.condition" type="textarea" :rows="2" />
            </el-form-item>
            <el-form-item label="诊断结果">
              <el-input v-model="form.diagnosis" type="textarea" :rows="2" />
            </el-form-item>
            <el-form-item label="药物治疗">
              <el-input v-model="form.drug_plan" type="textarea" :rows="2" />
            </el-form-item>
            <el-form-item label="手术治疗">
              <el-input v-model="form.surgery_plan" type="textarea" :rows="2" />
            </el-form-item>
            <el-form-item label="康复方案">
              <el-input v-model="form.rehab_plan" type="textarea" :rows="2" />
            </el-form-item>
            <el-form-item label="恢复情况">
              <el-input v-model="form.recovery" type="textarea" :rows="2" />
            </el-form-item>
            <el-form-item label="医嘱">
              <el-input v-model="form.advice" type="textarea" :rows="2" />
            </el-form-item>
          </el-form>

          <div v-if="history.length" class="history">
            <el-divider>历史病历</el-divider>
            <el-tag v-for="h in history" :key="h.id" style="margin: 4px" @click="loadRecord(h)">
              {{ fmt(h.created_at) }}：{{ h.diagnosis || '未诊断' }}
            </el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { patientApi, recordApi } from '../../api'

const patients = ref([])
const kw = ref('')
const current = ref(null)
const history = ref([])
const editingId = ref(null)
const form = reactive({
  condition: '', diagnosis: '', drug_plan: '', surgery_plan: '',
  rehab_plan: '', recovery: '', advice: '',
})

const fmt = (t) => (t ? new Date(t).toLocaleDateString('zh-CN') : '')

async function loadPatients() {
  patients.value = await patientApi.list(kw.value ? { keyword: kw.value } : {})
}
onMounted(loadPatients)

function resetForm() {
  Object.keys(form).forEach((k) => (form[k] = ''))
  editingId.value = null
}

async function selectPatient(p) {
  if (!p) return
  current.value = p
  resetForm()
  history.value = await recordApi.list({ patient_id: p.id })
}

async function loadRecord(h) {
  const detail = await recordApi.get(h.id)
  editingId.value = h.id
  form.condition = detail.record.condition
  form.diagnosis = detail.record.diagnosis
  form.recovery = detail.record.recovery
  form.drug_plan = detail.treatment.drug_plan
  form.surgery_plan = detail.treatment.surgery_plan
  form.rehab_plan = detail.treatment.rehab_plan
  form.advice = detail.advices?.[0]?.content || ''
}

async function save() {
  const payload = { patient_id: current.value.id, ...form }
  if (editingId.value) {
    await recordApi.update(editingId.value, payload)
  } else {
    await recordApi.create(payload)
  }
  ElMessage.success('病历已保存')
  history.value = await recordApi.list({ patient_id: current.value.id })
}
</script>

<style scoped>
.rec-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.history .el-tag {
  cursor: pointer;
}
</style>
