<template>
  <div class="page-container">
    <div class="page-title">缴费 / 医保管理</div>

    <el-tabs v-model="tab" type="border-card">
      <!-- 缴费账单管理 -->
      <el-tab-pane label="缴费账单" name="bills">
        <div class="toolbar">
          <el-select v-model="patientFilter" placeholder="按病人筛选" clearable filterable
            style="width: 200px" @change="loadBills">
            <el-option v-for="p in patients" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
          <el-button type="primary" @click="openCreateBill">开具账单</el-button>
        </div>

        <el-table :data="bills" stripe>
          <el-table-column prop="id" label="ID" width="60" />
          <el-table-column prop="patient_name" label="病人" width="100" />
          <el-table-column prop="item" label="项目" show-overflow-tooltip />
          <el-table-column label="总费用" width="100">
            <template #default="{ row }">¥{{ row.total_amount.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column label="医保报销" width="100">
            <template #default="{ row }">¥{{ row.insurance_covered.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column label="自付" width="100">
            <template #default="{ row }">¥{{ row.self_paid.toFixed(2) }}</template>
          </el-table-column>
          <el-table-column label="来源" width="80">
            <template #default="{ row }">
              <el-tag size="small" :type="row.source === 'auto' ? 'info' : ''">
                {{ row.source === 'auto' ? '自动' : '手动' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="row.status === 'paid' ? 'success' : 'warning'">
                {{ row.status === 'paid' ? '已缴费' : '待缴费' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="180">
            <template #default="{ row }">
              <el-button v-if="row.status === 'unpaid'" link type="success"
                @click="payBill(row)">代缴</el-button>
              <el-button v-if="row.status === 'unpaid'" link type="primary"
                @click="openEditBill(row)">编辑</el-button>
              <el-button link type="danger" @click="removeBill(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- 医保管理 -->
      <el-tab-pane label="医保管理" name="insurance">
        <el-table :data="patients" stripe v-loading="insLoading">
          <el-table-column prop="id" label="ID" width="60" />
          <el-table-column prop="name" label="病人" width="120" />
          <el-table-column label="医保类型" width="160">
            <template #default="{ row }">
              {{ insMap[row.id]?.insurance_type || '未录入' }}
            </template>
          </el-table-column>
          <el-table-column label="报销比例" width="120">
            <template #default="{ row }">
              <span v-if="insMap[row.id]">{{ (insMap[row.id].reimburse_ratio * 100).toFixed(0) }}%</span>
              <span v-else>—</span>
            </template>
          </el-table-column>
          <el-table-column label="累计费用" width="120">
            <template #default="{ row }">
              ¥{{ (insMap[row.id]?.total_amount || 0).toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column label="累计报销" width="120">
            <template #default="{ row }">
              ¥{{ (insMap[row.id]?.reimbursed_amount || 0).toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="{ row }">
              <el-button link type="primary" @click="openInsurance(row)">
                {{ insMap[row.id] ? '修改医保' : '录入医保' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- 开具/编辑账单弹窗 -->
    <el-dialog v-model="billDlg" :title="billForm.id ? '编辑账单' : '开具账单'" width="460px">
      <el-form :model="billForm" label-width="90px">
        <el-form-item label="病人" required>
          <el-select v-model="billForm.patient_id" filterable placeholder="选择病人"
            style="width: 100%" :disabled="!!billForm.id">
            <el-option v-for="p in patients" :key="p.id" :label="p.name" :value="p.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="缴费项目" required>
          <el-input v-model="billForm.item" placeholder="如：门诊检查费、药费" />
        </el-form-item>
        <el-form-item label="总费用(元)" required>
          <el-input-number v-model="billForm.total_amount" :min="0" :precision="2" :step="50"
            style="width: 100%" />
        </el-form-item>
        <el-alert type="info" :closable="false"
          title="保存后将根据该病人的医保比例自动计算医保报销额和个人自付额。" />
      </el-form>
      <template #footer>
        <el-button @click="billDlg = false">取消</el-button>
        <el-button type="primary" @click="saveBill">保存</el-button>
      </template>
    </el-dialog>

    <!-- 医保编辑弹窗 -->
    <el-dialog v-model="insDlg" title="医保信息" width="440px">
      <el-form :model="insForm" label-width="90px">
        <el-form-item label="病人">
          <el-input :value="insForm.patient_name" disabled />
        </el-form-item>
        <el-form-item label="医保类型">
          <el-select v-model="insForm.insurance_type" style="width: 100%">
            <el-option label="城镇职工医保" value="城镇职工医保" />
            <el-option label="城乡居民医保" value="城乡居民医保" />
            <el-option label="新农合" value="新农合" />
            <el-option label="自费" value="自费" />
          </el-select>
        </el-form-item>
        <el-form-item label="报销比例">
          <el-slider v-model="insForm.ratioPercent" :max="100" :step="5" show-input />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="insDlg = false">取消</el-button>
        <el-button type="primary" @click="saveInsurance">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { billApi, insuranceApi, patientApi } from '../../api'

const tab = ref('bills')
const bills = ref([])
const patients = ref([])
const patientFilter = ref(null)
const insMap = reactive({})
const insLoading = ref(false)

const billDlg = ref(false)
const billForm = reactive({ id: null, patient_id: null, item: '', total_amount: 0 })
const insDlg = ref(false)
const insForm = reactive({
  patient_id: null, patient_name: '', insurance_type: '城乡居民医保', ratioPercent: 70,
})

async function loadBills() {
  bills.value = await billApi.list(patientFilter.value ? { patient_id: patientFilter.value } : {})
}

async function loadInsurance() {
  insLoading.value = true
  try {
    const list = await insuranceApi.list()
    Object.keys(insMap).forEach((k) => delete insMap[k])
    list.forEach((i) => (insMap[i.patient_id] = i))
  } finally {
    insLoading.value = false
  }
}

onMounted(async () => {
  patients.value = await patientApi.list()
  await loadBills()
  await loadInsurance()
})

// ----- 账单 -----
function openCreateBill() {
  Object.assign(billForm, { id: null, patient_id: null, item: '', total_amount: 0 })
  billDlg.value = true
}
function openEditBill(row) {
  Object.assign(billForm, { id: row.id, patient_id: row.patient_id, item: row.item, total_amount: row.total_amount })
  billDlg.value = true
}
async function saveBill() {
  if (!billForm.patient_id || !billForm.item) {
    ElMessage.warning('请填写病人和项目')
    return
  }
  if (billForm.id) {
    await billApi.update(billForm.id, billForm)
  } else {
    await billApi.create(billForm)
  }
  ElMessage.success('保存成功')
  billDlg.value = false
  loadBills()
}
async function payBill(row) {
  await ElMessageBox.confirm(`确认为「${row.patient_name}」代缴账单（实付 ¥${row.self_paid.toFixed(2)}）？`, '提示', { type: 'warning' })
  await billApi.pay(row.id)
  ElMessage.success('缴费成功')
  loadBills()
  loadInsurance()
}
async function removeBill(row) {
  await ElMessageBox.confirm('确认删除该账单？', '提示', { type: 'warning' })
  await billApi.remove(row.id)
  ElMessage.success('已删除')
  loadBills()
}

// ----- 医保 -----
function openInsurance(row) {
  const ins = insMap[row.id]
  Object.assign(insForm, {
    patient_id: row.id,
    patient_name: row.name,
    insurance_type: ins?.insurance_type || '城乡居民医保',
    ratioPercent: ins ? Math.round(ins.reimburse_ratio * 100) : 70,
  })
  insDlg.value = true
}
async function saveInsurance() {
  await insuranceApi.upsert(insForm.patient_id, {
    insurance_type: insForm.insurance_type,
    reimburse_ratio: insForm.ratioPercent / 100,
  })
  ElMessage.success('医保信息已保存')
  insDlg.value = false
  loadInsurance()
}
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
}
</style>
