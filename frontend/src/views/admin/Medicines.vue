<template>
  <div class="page-container">
    <div class="page-title">医药物品管理</div>

    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">物品总数</div>
          <div class="stat-val">{{ list.length }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">库存预警</div>
          <div class="stat-val warn">{{ lowStockCount }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">库存总值(元)</div>
          <div class="stat-val">¥{{ totalValue.toFixed(2) }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">药品/耗材/器械</div>
          <div class="stat-val">{{ catCount.drug }}/{{ catCount.consumable }}/{{ catCount.device }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card>
      <div class="toolbar">
        <div>
          <el-input v-model="kw" placeholder="搜索名称" style="width: 200px" clearable @input="load" />
          <el-select v-model="catFilter" placeholder="类别" clearable style="width: 130px; margin-left: 10px" @change="load">
            <el-option label="药品" value="drug" />
            <el-option label="耗材" value="consumable" />
            <el-option label="器械" value="device" />
          </el-select>
          <el-checkbox v-model="onlyLow" style="margin-left: 12px" @change="load">只看预警</el-checkbox>
        </div>
        <div>
          <el-button @click="downloadTemplate">下载模板</el-button>
          <el-upload :action="importUrl" :headers="authHeader" :show-file-list="false"
            :on-success="onImported" :on-error="onImportError" accept=".xlsx"
            style="display: inline-block; margin: 0 10px">
            <el-button>Excel 导入</el-button>
          </el-upload>
          <el-button type="primary" @click="openCreate">新增物品</el-button>
        </div>
      </div>

      <el-table :data="list" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="name" label="名称" show-overflow-tooltip />
        <el-table-column label="类别" width="80">
          <template #default="{ row }">{{ catText(row.category) }}</template>
        </el-table-column>
        <el-table-column prop="spec" label="规格" width="120" />
        <el-table-column prop="unit" label="单位" width="60" />
        <el-table-column label="单价" width="90">
          <template #default="{ row }">¥{{ row.price.toFixed(2) }}</template>
        </el-table-column>
        <el-table-column label="库存" width="100">
          <template #default="{ row }">
            <span :class="{ 'low-stock': row.stock <= row.warn_threshold }">
              {{ row.stock }}
            </span>
            <el-tag v-if="row.stock <= row.warn_threshold" type="danger" size="small" style="margin-left: 4px">预警</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="manufacturer" label="厂家" show-overflow-tooltip />
        <el-table-column label="操作" width="220">
          <template #default="{ row }">
            <el-button link type="success" @click="openStock(row, 'in')">入库</el-button>
            <el-button link type="warning" @click="openStock(row, 'out')">出库</el-button>
            <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑 -->
    <el-dialog v-model="dlg" :title="form.id ? '编辑物品' : '新增物品'" width="520px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="类别">
          <el-select v-model="form.category" style="width: 100%">
            <el-option label="药品" value="drug" />
            <el-option label="耗材" value="consumable" />
            <el-option label="器械" value="device" />
          </el-select>
        </el-form-item>
        <el-form-item label="规格"><el-input v-model="form.spec" /></el-form-item>
        <el-form-item label="单位"><el-input v-model="form.unit" placeholder="盒/瓶/支" /></el-form-item>
        <el-form-item label="厂家"><el-input v-model="form.manufacturer" /></el-form-item>
        <el-form-item label="单价">
          <el-input-number v-model="form.price" :min="0" :precision="2" :step="1" />
        </el-form-item>
        <el-form-item label="初始库存" v-if="!form.id">
          <el-input-number v-model="form.stock" :min="0" :step="10" />
        </el-form-item>
        <el-form-item label="预警线">
          <el-input-number v-model="form.warn_threshold" :min="0" :step="5" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dlg = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>

    <!-- 出入库 -->
    <el-dialog v-model="stockDlg" :title="stockForm.change_type === 'in' ? '入库' : '出库'" width="420px">
      <el-form label-width="80px">
        <el-form-item label="物品">
          <el-input :value="stockForm.name" disabled />
        </el-form-item>
        <el-form-item label="当前库存">
          <el-input :value="stockForm.stock" disabled />
        </el-form-item>
        <el-form-item :label="stockForm.change_type === 'in' ? '入库数量' : '出库数量'">
          <el-input-number v-model="stockForm.quantity" :min="1" :step="1" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="stockForm.note" placeholder="如：采购入库 / 发药出库" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="stockDlg = false">取消</el-button>
        <el-button type="primary" @click="submitStock">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { medicineApi } from '../../api'

const list = ref([])
const kw = ref('')
const catFilter = ref(null)
const onlyLow = ref(false)
const dlg = ref(false)
const stockDlg = ref(false)
const importUrl = medicineApi.importUrl
const authHeader = { Authorization: `Bearer ${localStorage.getItem('token')}` }

const catMap = { drug: '药品', consumable: '耗材', device: '器械' }
const catText = (c) => catMap[c] || c

const lowStockCount = computed(() => list.value.filter((m) => m.stock <= m.warn_threshold).length)
const totalValue = computed(() => list.value.reduce((s, m) => s + m.price * m.stock, 0))
const catCount = computed(() => ({
  drug: list.value.filter((m) => m.category === 'drug').length,
  consumable: list.value.filter((m) => m.category === 'consumable').length,
  device: list.value.filter((m) => m.category === 'device').length,
}))

const empty = () => ({
  id: null, name: '', category: 'drug', spec: '', unit: '',
  manufacturer: '', price: 0, stock: 0, warn_threshold: 10,
})
const form = reactive(empty())
const stockForm = reactive({ id: null, name: '', stock: 0, change_type: 'in', quantity: 1, note: '' })

async function load() {
  const params = {}
  if (kw.value) params.keyword = kw.value
  if (catFilter.value) params.category = catFilter.value
  if (onlyLow.value) params.low_stock = true
  list.value = await medicineApi.list(params)
}
onMounted(load)

function openCreate() {
  Object.assign(form, empty())
  dlg.value = true
}
function openEdit(row) {
  Object.assign(form, { ...empty(), ...row })
  dlg.value = true
}
async function save() {
  if (!form.name) return ElMessage.warning('请填写名称')
  if (form.id) {
    await medicineApi.update(form.id, form)
  } else {
    await medicineApi.create(form)
  }
  ElMessage.success('保存成功')
  dlg.value = false
  load()
}
async function remove(row) {
  await ElMessageBox.confirm(`确认删除「${row.name}」？`, '提示', { type: 'warning' })
  await medicineApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}

function openStock(row, type) {
  Object.assign(stockForm, { id: row.id, name: row.name, stock: row.stock, change_type: type, quantity: 1, note: '' })
  stockDlg.value = true
}
async function submitStock() {
  await medicineApi.changeStock(stockForm.id, {
    change_type: stockForm.change_type,
    quantity: stockForm.quantity,
    note: stockForm.note,
  })
  ElMessage.success(stockForm.change_type === 'in' ? '入库成功' : '出库成功')
  stockDlg.value = false
  load()
}

function onImported(res) {
  ElMessage.success(`导入成功 ${res.imported} 项，跳过 ${res.skipped} 项（同名已存在）`)
  load()
}
function onImportError() {
  ElMessage.error('导入失败，请检查 Excel 格式')
}
async function downloadTemplate() {
  const resp = await fetch(medicineApi.templateUrl, {
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
  })
  if (!resp.ok) return ElMessage.error('下载失败')
  const blob = await resp.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'medicine_template.xlsx'
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
}
.stat-card .stat-label {
  color: #909399;
  font-size: 13px;
}
.stat-val {
  font-size: 24px;
  font-weight: 700;
  color: #1e88e5;
  margin-top: 6px;
}
.stat-val.warn {
  color: #f56c6c;
}
.low-stock {
  color: #f56c6c;
  font-weight: 700;
}
</style>
