<template>
  <div class="page-container">
    <el-card class="banner gradient-bg" body-style="padding:30px">
      <h1>您好，{{ auth.realName }}！</h1>
      <p>欢迎使用AI智慧医疗平台，点击右下角 🤖 随时咨询病情、疾病分析与医保政策。</p>
    </el-card>

    <div class="page-title" style="margin-top: 24px">优秀医生推荐</div>
    <el-row :gutter="20">
      <el-col v-for="d in doctors" :key="d.id" :span="8">
        <el-card class="doc-card" shadow="hover">
          <div class="doc-head">
            <el-avatar :size="60" :src="d.photo">{{ d.name[0] }}</el-avatar>
            <div class="doc-info">
              <div class="doc-name">{{ d.name }}
                <el-tag size="small" type="danger" effect="plain">优秀医生</el-tag>
              </div>
              <div class="doc-title">{{ d.title }} · {{ d.education }}</div>
            </div>
          </div>
          <p class="doc-spec"><b>擅长：</b>{{ d.specialty || '—' }}</p>
          <p class="doc-honor"><b>荣誉：</b>{{ d.honor || '—' }}</p>
          <el-button type="primary" plain size="small" @click="book(d)">预约挂号</el-button>
        </el-card>
      </el-col>
    </el-row>

    <BookDialog ref="bookRef" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { doctorApi } from '../../api'
import { useAuthStore } from '../../store/auth'
import BookDialog from './BookDialog.vue'

const auth = useAuthStore()
const doctors = ref([])
const bookRef = ref(null)

onMounted(async () => {
  doctors.value = await doctorApi.list({ featured: true })
})

function book(doctor) {
  bookRef.value.open(doctor)
}
</script>

<style scoped>
.banner {
  color: #fff;
  border-radius: 12px;
}
.banner h1 {
  margin: 0 0 8px;
}
.doc-card {
  margin-bottom: 20px;
  border-radius: 12px;
}
.doc-head {
  display: flex;
  gap: 14px;
  align-items: center;
}
.doc-name {
  font-size: 17px;
  font-weight: 600;
}
.doc-title {
  color: #909399;
  font-size: 13px;
  margin-top: 4px;
}
.doc-spec,
.doc-honor {
  font-size: 13px;
  color: #606266;
  margin: 8px 0;
}
</style>
