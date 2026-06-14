<template>
  <div>
    <!-- 悬浮按钮 -->
    <div v-if="!open" class="chat-fab" @click="open = true">
      <el-icon :size="26"><ChatDotRound /></el-icon>
    </div>

    <!-- 聊天窗口 -->
    <el-card v-else class="chat-box" body-style="padding:0">
      <div class="chat-header gradient-bg">
        <span>🤖 AI智能助手</span>
        <el-icon class="close" @click="open = false"><Close /></el-icon>
      </div>

      <div ref="bodyRef" class="chat-body">
        <div v-if="messages.length === 0" class="welcome">
          您好！我是AI医疗助手，可咨询病情、疾病分析、治疗建议、医保政策等。
        </div>
        <div v-for="(m, i) in messages" :key="i" :class="['msg', m.role]">
          <div class="bubble">{{ m.content }}</div>

          <!-- 知识库建议 + 医生著作来源 -->
          <div v-if="m.references && m.references.length" class="panel">
            <div class="panel-title">📚 知识库依据</div>
            <div v-for="(r, ri) in m.references" :key="ri" class="ref-item">
              <span class="ref-dot">•</span>
              <span class="ref-title">{{ r.title }}</span>
              <el-tag v-if="r.author" size="small" type="success" effect="plain" class="ref-tag">
                {{ r.author }}医生著作
              </el-tag>
              <el-tag v-else size="small" type="info" effect="plain" class="ref-tag">
                {{ catText(r.category) }}
              </el-tag>
            </div>
          </div>

          <!-- 推荐主治医师 -->
          <div v-if="m.doctors && m.doctors.length" class="panel doctors">
            <div class="panel-title">👨‍⚕️ 推荐主治医师</div>
            <div v-for="doc in m.doctors" :key="doc.id" class="doc-item">
              <span class="doc-name">{{ doc.name }}</span>
              <span class="doc-meta">{{ doc.title }} · {{ doc.department }}</span>
              <div class="doc-spec">擅长：{{ doc.specialty }}</div>
            </div>
          </div>
        </div>
        <div v-if="loading" class="msg assistant">
          <div class="bubble">思考中…</div>
        </div>
      </div>

      <div class="chat-input">
        <el-input v-model="input" placeholder="请输入问题…" @keyup.enter="send" :disabled="loading">
          <template #append>
            <el-button :loading="loading" @click="send">发送</el-button>
          </template>
        </el-input>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { nextTick, ref } from 'vue'
import { aiApi } from '../api'

const props = defineProps({
  scene: { type: String, default: 'consult' },
})

const open = ref(false)
const input = ref('')
const loading = ref(false)
const messages = ref([])
const sessionId = ref(null)
const bodyRef = ref(null)

const catMap = { medical: '医学知识', case: '病例', doctor: '医生著作', insurance: '医保政策' }
const catText = (c) => catMap[c] || '资料'

async function scrollDown() {
  await nextTick()
  if (bodyRef.value) bodyRef.value.scrollTop = bodyRef.value.scrollHeight
}

async function send() {
  const text = input.value.trim()
  if (!text || loading.value) return
  messages.value.push({ role: 'user', content: text })
  input.value = ''
  scrollDown()
  loading.value = true
  try {
    const res = await aiApi.chat({
      message: text,
      scene: props.scene,
      session_id: sessionId.value,
    })
    sessionId.value = res.session_id
    messages.value.push({
      role: 'assistant',
      content: res.answer,
      references: res.references,
      doctors: res.recommended_doctors || [],
    })
  } catch (e) {
    messages.value.push({ role: 'assistant', content: '抱歉，服务暂时不可用。' })
  } finally {
    loading.value = false
    scrollDown()
  }
}
</script>

<style scoped>
.chat-fab {
  position: fixed;
  right: 30px;
  bottom: 30px;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(135deg, #1e88e5, #26a69a);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
  z-index: 2000;
}
.chat-box {
  position: fixed;
  right: 30px;
  bottom: 30px;
  width: 360px;
  height: 520px;
  display: flex;
  flex-direction: column;
  z-index: 2000;
  border-radius: 12px;
  overflow: hidden;
}
.chat-header {
  height: 48px;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  font-weight: 600;
}
.chat-header .close {
  cursor: pointer;
}
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
  background: #f7f8fa;
}
.welcome {
  color: #909399;
  font-size: 13px;
  text-align: center;
  margin-top: 20px;
}
.msg {
  margin-bottom: 12px;
  display: flex;
  flex-direction: column;
}
.msg.user {
  align-items: flex-end;
}
.msg.assistant {
  align-items: flex-start;
}
.bubble {
  max-width: 80%;
  padding: 8px 12px;
  border-radius: 10px;
  white-space: pre-wrap;
  font-size: 14px;
  line-height: 1.5;
}
.msg.user .bubble {
  background: #1e88e5;
  color: #fff;
}
.msg.assistant .bubble {
  background: #fff;
  border: 1px solid #ebeef5;
}
.panel {
  margin-top: 6px;
  width: 90%;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 8px 10px;
}
.panel.doctors {
  background: #f0f9ff;
  border-color: #d0e7ff;
}
.panel-title {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 6px;
}
.ref-item {
  font-size: 12px;
  line-height: 1.8;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
}
.ref-dot {
  color: #409eff;
}
.ref-title {
  color: #303133;
}
.ref-tag {
  transform: scale(0.85);
}
.doc-item {
  border-top: 1px dashed #e0e0e0;
  padding: 5px 0;
}
.doc-item:first-of-type {
  border-top: none;
}
.doc-name {
  font-weight: 600;
  color: #1e88e5;
  margin-right: 6px;
}
.doc-meta {
  font-size: 11px;
  color: #909399;
}
.doc-spec {
  font-size: 11px;
  color: #606266;
}
.chat-input {
  padding: 10px;
  border-top: 1px solid #ebeef5;
  background: #fff;
}
</style>
