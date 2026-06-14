<template>
  <div class="page-container">
    <div class="page-title">在线文档创作</div>
    <el-card>
      <el-form label-width="80px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="标题">
              <el-input v-model="form.title" placeholder="文章标题" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="类型">
              <el-select v-model="form.article_type" style="width: 100%">
                <el-option label="医疗文章" value="article" />
                <el-option label="病例总结" value="case" />
                <el-option label="学术论文" value="paper" />
                <el-option label="诊疗规范" value="guideline" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="状态">
              <el-select v-model="form.status" style="width: 100%">
                <el-option label="草稿" value="draft" />
                <el-option label="发布（同步知识库）" value="published" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="正文">
          <el-input v-model="form.content" type="textarea" :rows="16"
            placeholder="支持 Markdown 格式撰写医疗文章 / 病例 / 论文…" />
        </el-form-item>
      </el-form>

      <div class="actions">
        <el-button @click="saveDraft">保存草稿</el-button>
        <el-button type="primary" @click="publish">发布并同步知识库</el-button>
      </div>
      <el-alert type="info" :closable="false" style="margin-top: 16px"
        title="发布后，文章将自动解析、切片、向量化并写入 RAG 知识库，可被 AI 检索引用。" />
    </el-card>
  </div>
</template>

<script setup>
import { reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { articleApi } from '../../api'

const router = useRouter()
const form = reactive({ title: '', article_type: 'article', status: 'draft', content: '' })

async function persist(status) {
  if (!form.title.trim()) {
    ElMessage.warning('请填写标题')
    return
  }
  await articleApi.create({ ...form, status })
  ElMessage.success(status === 'published' ? '已发布并同步知识库' : '草稿已保存')
  router.push('/doctor/articles')
}
const saveDraft = () => persist('draft')
const publish = () => persist('published')
</script>

<style scoped>
.actions {
  text-align: right;
}
</style>
