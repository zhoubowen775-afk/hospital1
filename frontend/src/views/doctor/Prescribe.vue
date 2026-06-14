<template>
  <div class="page-container">
    <div class="page-title">开处方</div>
    <el-row :gutter="20">
      <!-- 左：开方表单 -->
      <el-col :span="15">
        <el-card>
          <template #header>新建处方</template>
          <el-form label-width="80px">
            <el-form-item label="病人" required>
              <el-select v-model="form.patient_id" filterable placeholder="选择病人" style="width: 100%">
                <el-option v-for="p in patients" :key="p.id" :label="p.name" :value="p.id" />
              </el-select>
            </el-form-item>
            <el-form-item label="诊断">
              <el-input v-model="form.diagnosis" placeholder="临床诊断" />
            </el-form-item>

            <el-divider content-position="left">药品明细</el-divider>
            <div class="add-row">
              <el-select v-model="picker.medicine_id" filterable placeholder="选择药品（仅显示有库存）"
                style="flex: 1" @change="onPick">
                <el-option v-for="m in options" :key="m.id"
                  :label="`${m.name} ${m.spec}（库存${m.stock}·¥${m.price}）`" :value="m.id" />
              </el-select>
              <el-input-number v-model="picker.quantity" :min="1" :max="pickerMaxStock" style="width: 130px" />
              <el-button type="primary" :icon="Plus" @click="addItem">添加</el-button>
            </div>

            <el-table :data="form.items" style="margin-top: 12px" size="small" border>
              <el-table-column prop="medicine_name" label="药品" />
              <el-table-column prop="spec" label="规格" width="110" />
              <el-table-column label="单价" width="80">
                <template #default="{ row }">¥{{ row.price }}</template>
              </el-table-column>
              <el-table-column label="数量" width="80">
                <template #default="{ row }">{{ row.quantity }}{{ row.unit }}</template>
              </el-table-column>
              <el-table-column label="小计" width="90">
                <template #default="{ row }">¥{{ (row.price * row.quantity).toFixed(2) }}</template>
              </el-table-column>
              <el-table-column label="用法用量">
                <template #default="{ row }">
                  <el-input v-model="row.usage" size="small" placeholder="如：每日3次" />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="70">
                <template #default="{ $index }">
                  <el-button link type="danger" @click="form.items.splice($index, 1)">移除</el-button>
                </template>
              </el-table-column>
            </el-table>

            <div class="total-row">
              合计：<b class="total">¥{{ total.toFixed(2) }}</b>
              <el-checkbox v-model="form.generate_bill" style="margin-left: 20px">
                自动生成缴费账单（按医保比例）
              </el-checkbox>
            </div>

            <el-form-item label="备注" style="margin-top: 12px">
              <el-input v-model="form.note" type="textarea" :rows="2" />
            </el-form-item>

            <el-button type="primary" size="large" :loading="loading"
              :disabled="!form.patient_id || form.items.length === 0" @click="submit">
              开具处方（提交后自动扣减库存）
            </el-button>
          </el-form>
        </el-card>
      </el-col>

      <!-- 右：我开的处方 -->
      <el-col :span="9">
        <el-card>
          <template #header>我开具的处方</template>
          <el-empty v-if="history.length === 0" description="暂无处方" :image-size="80" />
          <el-timeline v-else>
            <el-timeline-item v-for="pres in history" :key="pres.id"
              :timestamp="fmt(pres.created_at)" placement="top">
              <el-card shadow="never" class="pres-card">
                <div class="pres-head">
                  <b>{{ pres.patient_name }}</b>
                  <span class="pres-total">¥{{ pres.total_amount.toFixed(2) }}</span>
                </div>
                <div class="pres-diag">{{ pres.diagnosis || '—' }}</div>
                <div v-for="it in pres.items" :key="it.id" class="pres-item">
                  {{ it.medicine_name }} ×{{ it.quantity }}{{ it.unit }}
                  <span v-if="it.usage" class="usage">（{{ it.usage }}）</span>
                </div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { patientApi, prescriptionApi } from '../../api'

const patients = ref([])
const options = ref([])
const history = ref([])
const loading = ref(false)
const picker = reactive({ medicine_id: null, quantity: 1 })
const form = reactive({ patient_id: null, diagnosis: '', note: '', generate_bill: true, items: [] })

const total = computed(() => form.items.reduce((s, i) => s + i.price * i.quantity, 0))
const pickerMaxStock = computed(() => {
  const m = options.value.find((o) => o.id === picker.medicine_id)
  return m ? m.stock : 9999
})
const fmt = (t) => (t ? new Date(t).toLocaleString('zh-CN') : '')

async function loadAll() {
  patients.value = await patientApi.list()
  options.value = await prescriptionApi.medicineOptions()
  history.value = await prescriptionApi.list()
}
onMounted(loadAll)

function onPick() {
  picker.quantity = 1
}

function addItem() {
  if (!picker.medicine_id) return ElMessage.warning('请选择药品')
  const m = options.value.find((o) => o.id === picker.medicine_id)
  if (!m) return
  const existing = form.items.find((i) => i.medicine_id === m.id)
  if (existing) {
    existing.quantity += picker.quantity
  } else {
    form.items.push({
      medicine_id: m.id, medicine_name: m.name, spec: m.spec,
      unit: m.unit, price: m.price, quantity: picker.quantity, usage: '',
    })
  }
  picker.medicine_id = null
  picker.quantity = 1
}

async function submit() {
  loading.value = true
  try {
    await prescriptionApi.create({
      patient_id: form.patient_id,
      diagnosis: form.diagnosis,
      note: form.note,
      generate_bill: form.generate_bill,
      items: form.items.map((i) => ({
        medicine_id: i.medicine_id, quantity: i.quantity, usage: i.usage,
      })),
    })
    ElMessage.success('处方已开具，库存已扣减' + (form.generate_bill ? '，已生成待缴账单' : ''))
    form.patient_id = null
    form.diagnosis = ''
    form.note = ''
    form.items = []
    await loadAll()
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.add-row {
  display: flex;
  gap: 10px;
}
.total-row {
  margin-top: 14px;
  font-size: 15px;
}
.total {
  color: #f56c6c;
  font-size: 20px;
}
.pres-card {
  background: #f7f8fa;
}
.pres-head {
  display: flex;
  justify-content: space-between;
}
.pres-total {
  color: #f56c6c;
  font-weight: 700;
}
.pres-diag {
  color: #909399;
  font-size: 12px;
  margin: 4px 0;
}
.pres-item {
  font-size: 13px;
  line-height: 1.6;
}
.usage {
  color: #909399;
  font-size: 12px;
}
</style>
