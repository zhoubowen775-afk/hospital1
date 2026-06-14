<template>
  <div class="page-container">
    <div class="page-title">预约挂号</div>

    <!-- 第一步：选择科室 -->
    <el-card style="margin-bottom: 20px">
      <template #header>
        <span class="step">①</span> 选择科室
      </template>
      <el-radio-group v-model="deptId" @change="onDeptChange">
        <el-radio-button :label="null">全部科室</el-radio-button>
        <el-radio-button v-for="d in departments" :key="d.id" :label="d.id">
          {{ d.name }}
        </el-radio-button>
      </el-radio-group>
    </el-card>

    <!-- 第二步：选择医生并预约 -->
    <el-card v-loading="loading">
      <template #header>
        <span class="step">②</span> 选择医生（{{ currentDeptName }}）
        <span class="count">共 {{ doctors.length }} 位医生</span>
      </template>

      <el-empty v-if="doctors.length === 0" description="该科室暂无医生" />
      <el-row v-else :gutter="20">
        <el-col v-for="d in doctors" :key="d.id" :span="8">
          <el-card class="doc-card" shadow="hover">
            <div class="doc-head">
              <el-avatar :size="56" :src="d.photo">{{ d.name[0] }}</el-avatar>
              <div class="doc-info">
                <div class="doc-name">
                  {{ d.name }}
                  <el-tag v-if="d.is_featured" type="danger" size="small" effect="plain">优秀医生</el-tag>
                </div>
                <div class="doc-title">{{ d.title }} · {{ deptName(d.department_id) }}</div>
              </div>
            </div>
            <p class="doc-spec"><b>擅长：</b>{{ d.specialty || '—' }}</p>
            <el-button type="primary" style="width: 100%" @click="book(d)">
              预约该医生
            </el-button>
          </el-card>
        </el-col>
      </el-row>
    </el-card>

    <BookDialog ref="bookRef" @booked="onBooked" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { doctorApi } from '../../api'
import BookDialog from './BookDialog.vue'

const departments = ref([])
const doctors = ref([])
const deptId = ref(null)
const loading = ref(false)
const bookRef = ref(null)

const currentDeptName = computed(() =>
  deptId.value ? deptName(deptId.value) : '全部科室')

function deptName(id) {
  return departments.value.find((d) => d.id === id)?.name || '—'
}

async function loadDoctors() {
  loading.value = true
  try {
    doctors.value = await doctorApi.list(deptId.value ? { department_id: deptId.value } : {})
  } finally {
    loading.value = false
  }
}

function onDeptChange() {
  loadDoctors()
}

onMounted(async () => {
  departments.value = await doctorApi.departments()
  await loadDoctors()
})

function book(doctor) {
  bookRef.value.open(doctor)
}

function onBooked() {
  // 预约成功后可在此刷新；此处无需额外操作
}
</script>

<style scoped>
.step {
  display: inline-block;
  color: #1e88e5;
  font-weight: 700;
  margin-right: 6px;
}
.count {
  color: #909399;
  font-size: 13px;
  margin-left: 10px;
}
.doc-card {
  margin-bottom: 20px;
  border-radius: 12px;
}
.doc-head {
  display: flex;
  gap: 12px;
  align-items: center;
}
.doc-name {
  font-size: 16px;
  font-weight: 600;
}
.doc-title {
  color: #909399;
  font-size: 12px;
  margin-top: 4px;
}
.doc-spec {
  font-size: 13px;
  color: #606266;
  margin: 10px 0;
  min-height: 38px;
}
</style>
