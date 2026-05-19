<template>
  <div class="main-shell">
    <!-- ========== TOP BAR ========== -->
    <header class="top-bar">
      <div class="top-left">
        <div class="logo">
          <span class="logo-name">文档内容提取器</span>
        </div>
        <nav class="breadcrumb">
          <span class="bc-label">当前会话</span>
          <span class="bc-cur">{{ currentSessionLabel }}</span>
        </nav>
      </div>

      <div class="top-right">
        <el-dropdown
          trigger="click"
          :disabled="!messages.length"
          @command="onExportSession"
        >
          <button
            class="ghost-btn"
            :disabled="!messages.length"
            title="把当前会话导出"
          >
            导出会话 <span class="caret">▾</span>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="md">Markdown (.md)</el-dropdown-item>
              <el-dropdown-item command="txt">纯文本 (.txt)</el-dropdown-item>
              <el-dropdown-item command="doc">Word (.doc)</el-dropdown-item>
              <el-dropdown-item command="pdf">PDF (打印另存)</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <span class="user-tag">
          <span class="u-dot">●</span>
          {{ userStore.displayName }}
        </span>
        <button
          v-if="userStore.isAuthenticated"
          class="ghost-btn"
          @click="logout"
        >
          退出登录
        </button>
        <button v-else class="ghost-btn" @click="$router.push('/auth')">
          登录
        </button>
      </div>
    </header>

    <!-- ========== THREE COLUMNS ========== -->
    <div class="three-cols">
      <SessionList
        :sessions="sessions"
        :current="currentSessionId"
        @select="onSelectSession"
        @new="onNewSession"
        @delete="onDeleteSession"
      />

      <ChatStream
        :messages="messages"
        :streaming="streaming"
        :current-session-id="currentSessionId"
        @send="onSend"
      />

      <DocumentPanel
        :documents="documents"
        :uploading="uploading"
        @upload="onUploadDocument"
        @delete="onDeleteDocument"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import SessionList from '@/components/SessionList.vue'
import ChatStream from '@/components/ChatStream.vue'
import DocumentPanel from '@/components/DocumentPanel.vue'
import { useUserStore } from '@/stores/user'
import * as chatApi from '@/api/chat'
import * as docApi from '@/api/documents'
import { exportSession } from '@/utils/export'

const router = useRouter()
const userStore = useUserStore()

const sessions = ref([])
const currentSessionId = ref(null)
const messages = ref([])
const documents = ref([])
const streaming = ref(false)
const uploading = ref(false)

const currentSessionLabel = computed(() => {
  if (!currentSessionId.value) return '新会话(未保存)'
  return `第 ${currentSessionId.value} 号`
})

onMounted(async () => {
  userStore.ensureIdentity()
  await Promise.all([loadSessions(), loadDocuments()])
})

async function loadSessions() {
  try {
    sessions.value = await chatApi.listSessions()
  } catch {
    sessions.value = []
  }
}

async function loadDocuments() {
  try {
    documents.value = await docApi.listDocuments()
  } catch {
    documents.value = []
  }
}

async function onSelectSession(sid) {
  currentSessionId.value = sid
  try {
    messages.value = await chatApi.listMessages(sid)
  } catch {
    messages.value = []
  }
}

function onNewSession() {
  currentSessionId.value = null
  messages.value = []
}

async function onDeleteSession(sid) {
  try {
    await ElMessageBox.confirm('确认删除此会话?该会话下的所有消息将一并清除。', '删除会话', {
      type: 'warning',
      confirmButtonText: 'DELETE',
      cancelButtonText: 'CANCEL',
    })
  } catch {
    return
  }
  await chatApi.deleteSession(sid)
  if (currentSessionId.value === sid) {
    currentSessionId.value = null
    messages.value = []
  }
  await loadSessions()
}

async function onSend(query) {
  if (!query.trim() || streaming.value) return

  messages.value.push({
    id: `u-${Date.now()}`,
    role: 'user',
    content: query,
    created_at: new Date().toISOString(),
  })

  messages.value.push({
    id: `a-${Date.now()}`,
    role: 'assistant',
    content: '',
    sources: null,
    created_at: new Date().toISOString(),
    streaming: true,
  })
  // 取 reactive proxy 引用,后续修改才会触发依赖 (vue3 数组项 set trap)
  const asst = messages.value[messages.value.length - 1]

  streaming.value = true

  await chatApi.chatStream(
    {
      query,
      session_id: currentSessionId.value,
      mode: 'deepseek',
    },
    {
      onMeta: (p) => {
        if (p?.session_id && !currentSessionId.value) {
          currentSessionId.value = p.session_id
          loadSessions()
        }
      },
      onContent: (chunk) => {
        asst.content += chunk
      },
      onSources: (srcs) => {
        asst.sources = srcs
      },
      onError: (e) => {
        asst.content += `\n\n[ERROR] ${e.message}`
      },
      onDone: () => {
        asst.streaming = false
        streaming.value = false
      },
    },
  )
}

async function onUploadDocument(file) {
  uploading.value = true
  try {
    const res = await docApi.uploadDocument(file)
    ElMessage.success(`已入库: ${res.filename} (${res.chunks} chunks)`)
    await loadDocuments()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '上传失败')
  } finally {
    uploading.value = false
  }
}

async function onDeleteDocument(filename) {
  try {
    await ElMessageBox.confirm(`确认从档案中移除 "${filename}"?`, '删除文档', {
      type: 'warning',
      confirmButtonText: 'DELETE',
      cancelButtonText: 'CANCEL',
    })
  } catch {
    return
  }
  await docApi.deleteDocument(filename)
  ElMessage.success('已移除')
  await loadDocuments()
}

function logout() {
  userStore.logout()
  router.push('/auth')
}

function onExportSession(format) {
  if (!messages.value.length) {
    ElMessage.warning('当前会话还没有内容')
    return
  }
  const currentSession = sessions.value.find(
    (s) => s.id === currentSessionId.value,
  )
  const title = currentSession?.title || '会话记录'
  exportSession(messages.value, title, format)
  if (format === 'pdf') {
    ElMessage.info('已打开打印窗口,请选择「另存为 PDF」')
  } else {
    ElMessage.success(`已导出 ${String(format).toUpperCase()} 文件`)
  }
}
</script>

<style scoped>
.main-shell {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--paper);
}

/* ============ TOP BAR ============ */
.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 52px;
  padding: 0 20px;
  background: var(--ink);
  color: var(--paper);
  flex-shrink: 0;
  border-bottom: 2px solid var(--vermillion);
}

.top-left,
.top-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
}
.logo-num {
  font-family: var(--font-display);
  font-style: italic;
  font-weight: 500;
  font-size: 22px;
  color: var(--ochre);
}
.logo-divider {
  width: 1px;
  height: 16px;
  background: rgba(245, 241, 232, 0.3);
}
.logo-name {
  font-family: var(--font-body);
  font-size: 14px;
  letter-spacing: 0.18em;
  font-weight: 500;
}

.breadcrumb {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-left: 20px;
  border-left: 1px solid rgba(245, 241, 232, 0.15);
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.16em;
}
.bc-label {
  color: var(--ash-soft);
}
.bc-sep {
  color: var(--ash-soft);
  opacity: 0.5;
}
.bc-cur {
  color: var(--paper);
  font-weight: 500;
}

.user-tag {
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--paper);
  letter-spacing: 0.08em;
}
.u-dot {
  color: var(--moss);
  font-size: 8px;
}

.ghost-btn {
  background: transparent;
  border: 1px solid rgba(245, 241, 232, 0.3);
  color: var(--paper);
  padding: 6px 14px;
  font-family: var(--font-body);
  font-size: 12px;
  letter-spacing: 0.08em;
  cursor: pointer;
  transition: all 0.2s;
}
.ghost-btn:hover:not(:disabled) {
  background: var(--vermillion);
  border-color: var(--vermillion);
}
.ghost-btn:disabled {
  opacity: 0.35;
  cursor: not-allowed;
}
.ghost-btn .caret {
  margin-left: 4px;
  font-size: 9px;
  opacity: 0.75;
}

/* ============ THREE COLUMNS ============ */
.three-cols {
  display: grid;
  grid-template-columns: 280px 1fr 320px;
  flex: 1;
  min-height: 0;
}

@media (max-width: 1100px) {
  .three-cols {
    grid-template-columns: 240px 1fr 280px;
  }
}
@media (max-width: 880px) {
  .three-cols {
    grid-template-columns: 1fr;
  }
  .three-cols > :first-child,
  .three-cols > :last-child {
    display: none;
  }
}
</style>
