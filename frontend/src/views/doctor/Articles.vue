<template>
  <div class="page-container">
    <div class="page-title">我的作品</div>
    <el-card>
      <el-button type="primary" @click="$router.push('/doctor/editor')" style="margin-bottom: 16px">
        <el-icon><EditPen /></el-icon> 新建文档
      </el-button>
      <el-table :data="list" stripe>
        <el-table-column prop="title" label="标题" />
        <el-table-column label="类型" width="110">
          <template #default="{ row }">{{ typeText(row.article_type) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'published' ? 'success' : 'info'">
              {{ row.status === 'published' ? '已发布' : '草稿' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="已同步知识库" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.synced" type="success" size="small">已同步</el-tag>
            <span v-else>—</span>
          </template>
        </el-table-column>
        <el-table-column label="更新时间" width="170">
          <template #default="{ row }">{{ fmt(row.updated_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button link type="primary" @click="view(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dlg" :title="currentArticle?.title" width="700px">
      <div class="content">{{ currentArticle?.content }}</div>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { articleApi, doctorApi } from '../../api'

const list = ref([])
const dlg = ref(false)
const currentArticle = ref(null)

const typeMap = { article: '医疗文章', case: '病例总结', paper: '学术论文', guideline: '诊疗规范' }
const typeText = (t) => typeMap[t] || t
const fmt = (t) => (t ? new Date(t).toLocaleString('zh-CN') : '')

onMounted(async () => {
  const me = await doctorApi.myProfile()
  list.value = await articleApi.list({ doctor_id: me.id })
})

function view(row) {
  currentArticle.value = row
  dlg.value = true
}
</script>

<style scoped>
.content {
  white-space: pre-wrap;
  line-height: 1.7;
  max-height: 60vh;
  overflow-y: auto;
}
</style>
