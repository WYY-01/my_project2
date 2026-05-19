<template>
  <div :class="['bubble-row', msg.role]">
    <!-- 头部: 角色 + 时间 -->
    <div class="bubble-head">
      <span class="role-tag">
        <span class="role-dot">●</span>
        {{ msg.role === 'user' ? '我' : '助手' }}
      </span>
      <span class="hr"></span>
      <span class="ts">{{ formatTime(msg.created_at) }}</span>
    </div>

    <!-- 主体 -->
    <div class="bubble-body">
      <div class="text">
        <span>{{ msg.content }}</span>
        <span v-if="msg.streaming" class="caret">▍</span>
      </div>

      <!-- 来源卡片 (仅 assistant) -->
      <div v-if="msg.sources && msg.sources.length" class="sources">
        <div class="sources-head">
          <span class="sources-label">参考来源</span>
          <span class="sources-count">共 {{ msg.sources.length }} 段</span>
        </div>
        <div class="sources-scroll">
          <SourceCard
            v-for="(src, idx) in msg.sources"
            :key="idx"
            :index="idx + 1"
            :source="src"
          />
        </div>
      </div>

      <!-- 操作: 复制 / 导出 (仅助手回复 + 流结束) -->
      <div
        v-if="msg.role === 'assistant' && !msg.streaming && msg.content"
        class="bubble-actions"
      >
        <button class="act-btn" @click="onCopy">
          <span class="act-ico">⎘</span>
          {{ copied ? '已复制' : '复制回答' }}
        </button>
        <el-dropdown trigger="click" @command="onExport">
          <button class="act-btn">
            <span class="act-ico">↓</span>
            导出回答 <span class="act-caret">▾</span>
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
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import SourceCard from './SourceCard.vue'
import { copyText, exportMessage } from '@/utils/export'

const props = defineProps({
  msg: { type: Object, required: true },
  prevQuery: { type: String, default: '' },
})

const copied = ref(false)

async function onCopy() {
  const ok = await copyText(props.msg.content || '')
  if (ok) {
    copied.value = true
    ElMessage.success('回答已复制到剪贴板')
    setTimeout(() => (copied.value = false), 1500)
  } else {
    ElMessage.error('复制失败,请手动选择文本')
  }
}

function onExport(format) {
  exportMessage(props.msg, props.prevQuery, format)
  if (format === 'pdf') {
    ElMessage.info('已打开打印窗口,请在打印对话框中选择「另存为 PDF」')
  } else {
    ElMessage.success(`已导出 ${String(format).toUpperCase()} 文件`)
  }
}

function formatTime(s) {
  if (!s) return ''
  const d = new Date(s)
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${hh}:${mm}`
}
</script>

<style scoped>
.bubble-row {
  margin-bottom: 36px;
  animation: fade-up 0.35s ease-out both;
}

/* head */
.bubble-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.22em;
  color: var(--ash);
}
.role-tag {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--ink);
  font-weight: 600;
}
.role-dot {
  font-size: 6px;
  color: var(--vermillion);
}
.hr {
  flex: 1;
  height: 1px;
  background: var(--rule-faint);
}
.ts {
  color: var(--ash-soft);
}

/* USER */
.bubble-row.user .bubble-head {
  flex-direction: row-reverse;
}
.bubble-row.user .bubble-body {
  margin-left: 15%;
  background: var(--ink);
  color: var(--paper);
  padding: 18px 22px;
  position: relative;
}
.bubble-row.user .bubble-body::after {
  content: '';
  position: absolute;
  top: 0;
  right: -6px;
  width: 6px;
  height: 100%;
  background: var(--ink);
  clip-path: polygon(0 0, 100% 0, 0 100%);
  opacity: 0;
}
.bubble-row.user .text {
  font-family: var(--font-body);
  font-size: 15px;
  line-height: 1.75;
  white-space: pre-wrap;
  word-break: break-word;
}

/* ASSISTANT */
.bubble-row.assistant .bubble-body {
  border-left: 3px solid var(--vermillion);
  padding: 2px 0 6px 22px;
}
.bubble-row.assistant .text {
  font-family: var(--font-body);
  font-size: 16px;
  line-height: 1.9;
  color: var(--ink);
  white-space: pre-wrap;
  word-break: break-word;
}

/* 打字光标 */
.caret {
  display: inline-block;
  margin-left: 2px;
  color: var(--vermillion);
  font-weight: 700;
  animation: blink 0.9s steps(1) infinite;
  transform: translateY(-1px);
}

/* SOURCES */
.sources {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px dashed var(--rule-soft);
}
.sources-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 12px;
}
.sources-label {
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.32em;
  color: var(--ash);
}
.sources-count {
  font-family: var(--font-body);
  font-weight: 500;
  font-size: 12px;
  color: var(--vermillion);
  line-height: 1;
}

.sources-scroll {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding-bottom: 8px;
  margin: 0 -4px;
  padding-left: 4px;
  padding-right: 4px;
}
.sources-scroll::-webkit-scrollbar {
  height: 6px;
}

/* —— 操作按钮 —— */
.bubble-actions {
  display: flex;
  gap: 10px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px dashed var(--rule-faint);
}
.act-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: transparent;
  border: 1px solid var(--rule-soft);
  padding: 6px 12px;
  color: var(--ink-soft);
  font-family: var(--font-body);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.15s;
}
.act-btn:hover {
  border-color: var(--vermillion);
  color: var(--vermillion);
  background: var(--paper-tint);
}
.act-btn:active {
  transform: translateY(1px);
}
.act-ico {
  font-family: var(--font-mono);
  font-size: 13px;
  line-height: 1;
}
.act-caret {
  margin-left: 2px;
  font-size: 10px;
  opacity: 0.7;
}
</style>
