<template>
  <div class="page-container">
    <div class="page-title">缴费 / 医保</div>

    <!-- 医保信息卡片 -->
    <el-card style="margin-bottom: 20px">
      <template #header>我的医保</template>
      <el-descriptions v-if="insurance" :column="4" border>
        <el-descriptions-item label="医保类型">{{ insurance.insurance_type }}</el-descriptions-item>
        <el-descriptions-item label="报销比例">
          {{ (insurance.reimburse_ratio * 100).toFixed(0) }}%
        </el-descriptions-item>
        <el-descriptions-item label="累计费用">¥{{ insurance.total_amount.toFixed(2) }}</el-descriptions-item>
        <el-descriptions-item label="累计报销">¥{{ insurance.reimbursed_amount.toFixed(2) }}</el-descriptions-item>
      </el-descriptions>
      <el-empty v-else description="暂无医保信息，请联系管理员录入" :image-size="80" />
    </el-card>

    <!-- 缴费统计 -->
    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="8">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">待缴费</div>
          <div class="stat-val unpaid">¥{{ unpaidTotal.toFixed(2) }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">已缴费</div>
          <div class="stat-val paid">¥{{ paidTotal.toFixed(2) }}</div>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">累计医保报销</div>
          <div class="stat-val cover">¥{{ coveredTotal.toFixed(2) }}</div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 账单列表 -->
    <el-card>
      <template #header>
        <div class="card-head">
          <span>我的账单</span>
          <el-radio-group v-model="filter" size="small" @change="load">
            <el-radio-button label="">全部</el-radio-button>
            <el-radio-button label="unpaid">待缴费</el-radio-button>
            <el-radio-button label="paid">已缴费</el-radio-button>
          </el-radio-group>
        </div>
      </template>

      <el-table :data="bills" stripe>
        <el-table-column prop="item" label="缴费项目" show-overflow-tooltip />
        <el-table-column label="总费用" width="110">
          <template #default="{ row }">¥{{ row.total_amount.toFixed(2) }}</template>
        </el-table-column>
        <el-table-column label="医保报销" width="110">
          <template #default="{ row }">
            <span class="cover-text">-¥{{ row.insurance_covered.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="应付金额" width="110">
          <template #default="{ row }">
            <b class="self-text">¥{{ row.self_paid.toFixed(2) }}</b>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'paid' ? 'success' : 'warning'">
              {{ row.status === 'paid' ? '已缴费' : '待缴费' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="开单时间" width="170">
          <template #default="{ row }">{{ fmt(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button v-if="row.status === 'unpaid'" type="primary" size="small"
              @click="pay(row)">立即缴费</el-button>
            <span v-else style="color: #909399">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { billApi, insuranceApi } from '../../api'

const bills = ref([])
const insurance = ref(null)
const filter = ref('')

const unpaidTotal = computed(() =>
  bills.value.filter((b) => b.status === 'unpaid').reduce((s, b) => s + b.self_paid, 0))
const paidTotal = computed(() =>
  bills.value.filter((b) => b.status === 'paid').reduce((s, b) => s + b.self_paid, 0))
const coveredTotal = computed(() =>
  bills.value.filter((b) => b.status === 'paid').reduce((s, b) => s + b.insurance_covered, 0))

const fmt = (t) => (t ? new Date(t).toLocaleString('zh-CN') : '—')

async function load() {
  bills.value = await billApi.list(filter.value ? { status: filter.value } : {})
}

onMounted(async () => {
  await load()
  try {
    insurance.value = await insuranceApi.me()
  } catch (e) {
    insurance.value = null
  }
})

async function pay(row) {
  await ElMessageBox.confirm(
    `确认缴费？总费用 ¥${row.total_amount.toFixed(2)}，医保报销 ¥${row.insurance_covered.toFixed(2)}，` +
      `实付 ¥${row.self_paid.toFixed(2)}`,
    '缴费确认',
    { type: 'warning', confirmButtonText: '确认缴费' }
  )
  await billApi.pay(row.id)
  ElMessage.success('缴费成功')
  await load()
  insurance.value = await insuranceApi.me()
}
</script>

<style scoped>
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.stat-card .stat-label {
  color: #909399;
  font-size: 14px;
}
.stat-val {
  font-size: 28px;
  font-weight: 700;
  margin-top: 8px;
}
.stat-val.unpaid {
  color: #e6a23c;
}
.stat-val.paid {
  color: #67c23a;
}
.stat-val.cover {
  color: #409eff;
}
.cover-text {
  color: #67c23a;
}
.self-text {
  color: #f56c6c;
}
</style>
