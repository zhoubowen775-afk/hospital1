<template>
  <div class="page-container">
    <div class="page-title">知识库管理</div>

    <el-row :gutter="20">
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">向量库驱动</div>
          <div class="stat-val">{{ stats.vector_driver }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">文档数</div>
          <div class="stat-val">{{ stats.document_count }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">切片数</div>
          <div class="stat-val">{{ stats.chunk_count }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card" shadow="hover">
          <div class="stat-label">向量数</div>
          <div class="stat-val">{{ stats.vector_count }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 20px">
      <div class="toolbar">
        <el-select v-model="cat" placeholder="知识类别" clearable style="width: 160px" @change="load">
          <el-option label="医学知识" value="medical" />
          <el-option label="病例知识" value="case" />
          <el-option label="医生知识" value="doctor" />
          <el-option label="医保知识" value="insurance" />
        </el-select>
        <div>
          <el-button type="primary" @click="onlineDlg = true">在线录入</el-button>
          <el-upload :action="uploadUrl" :headers="authHeader" :show-file-list="false"
            :data="{ category: cat || 'medical' }" :on-success="onUploaded"
            accept=".pdf,.docx,.doc,.md,.txt" style="display: inline-block; margin-left: 12px">
            <el-button>上传文档</el-button>
          </el-upload>
        </div>
      </div>

      <el-table :data="list" stripe>
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="title" label="标题" show-overflow-tooltip />
        <el-table-column label="类别" width="110">
          <template #default="{ row }">{{ catText(row.category) }}</template>
        </el-table-column>
        <el-table-column prop="file_type" label="类型" width="80" />
        <el-table-column prop="chunk_count" label="切片数" width="80" />
        <el-table-column label="向量化" width="100">
          <template #default="{ row }">
            <el-tag :type="row.embed_status === 'done' ? 'success' : 'warning'" size="small">
              {{ row.embed_status === 'done' ? '已完成' : '处理中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160">
          <template #default="{ row }">
            <el-button link type="primary" @click="reindex(row)">重建索引</el-button>
            <el-button link type="danger" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 语义检索测试 -->
    <el-card style="margin-top: 20px">
      <template #header>语义检索测试（RAG 召回）</template>
      <el-input v-model="query" placeholder="输入查询，测试向量检索效果" @keyup.enter="search">
        <template #append><el-button @click="search">检索</el-button></template>
      </el-input>
      <el-table v-if="results.length" :data="results" style="margin-top: 12px" size="small">
        <el-table-column label="来源" width="160">
          <template #default="{ row }">{{ row.metadata.title }}</template>
        </el-table-column>
        <el-table-column label="内容" show-overflow-tooltip>
          <template #default="{ row }">{{ row.document }}</template>
        </el-table-column>
        <el-table-column label="相似度" width="90">
          <template #default="{ row }">{{ row.score.toFixed(3) }}</template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="onlineDlg" title="在线录入知识" width="600px">
      <el-form label-width="70px">
        <el-form-item label="标题"><el-input v-model="online.title" /></el-form-item>
        <el-form-item label="类别">
          <el-select v-model="online.category" style="width: 100%">
            <el-option label="医学知识" value="medical" />
            <el-option label="病例知识" value="case" />
            <el-option label="医生知识" value="doctor" />
            <el-option label="医保知识" value="insurance" />
          </el-select>
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="online.content" type="textarea" :rows="10" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="onlineDlg = false">取消</el-button>
        <el-button type="primary" @click="saveOnline">保存并向量化</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { knowledgeApi } from '../../api'

const list = ref([])
const stats = ref({})
const cat = ref(null)
const query = ref('')
const results = ref([])
const onlineDlg = ref(false)
const online = reactive({ title: '', category: 'medical', content: '' })

const uploadUrl = knowledgeApi.uploadUrl
const authHeader = { Authorization: `Bearer ${localStorage.getItem('token')}` }
const catMap = { medical: '医学知识', case: '病例知识', doctor: '医生知识', insurance: '医保知识' }
const catText = (c) => catMap[c] || c

async function load() {
  list.value = await knowledgeApi.list(cat.value ? { category: cat.value } : {})
  stats.value = await knowledgeApi.vectorStats()
}
onMounted(load)

async function saveOnline() {
  if (!online.title || !online.content) return ElMessage.warning('请填写标题与内容')
  await knowledgeApi.create({ ...online })
  ElMessage.success('已保存并向量化')
  onlineDlg.value = false
  online.title = ''
  online.content = ''
  load()
}

function onUploaded() {
  ElMessage.success('上传并向量化成功')
  load()
}

async function reindex(row) {
  await knowledgeApi.reindex(row.id)
  ElMessage.success('索引已重建')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除「${row.title}」？`, '提示', { type: 'warning' })
  await knowledgeApi.remove(row.id)
  ElMessage.success('已删除')
  load()
}

async function search() {
  if (!query.value.trim()) return
  const res = await knowledgeApi.search({ query: query.value, top_k: 5 })
  results.value = res.results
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
</style>
