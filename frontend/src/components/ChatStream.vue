<template>
  <main class="chat-stream">
    <div class="msg-area" ref="scrollEl">
      <!-- 空状态: 大气的 hero -->
      <div v-if="!messages.length" class="hero">
        <h2 class="hero-title">提取内容</h2>
        <div class="hero-line"></div>
        <p class="hero-tip">
          上传文档后,在下方输入问题。<br />
          系统会基于你的文档做语义检索,流式回答并标注引用来源。
        </p>

        <div class="hero-suggestions">
          <div
            v-for="(q, i) in suggestions"
            :key="i"
            class="suggestion"
            @click="$emit('send', q)"
          >
            <span class="sg-arrow">→</span>{{ q }}
          </div>
        </div>
      </div>

      <!-- 消息流 -->
      <MessageBubble
        v-for="(m, i) in messages"
        :key="m.id"
        :msg="m"
        :prev-query="m.role === 'assistant' ? findPrevUserContent(i) : ''"
      />
    </div>

    <!-- ============ COMPOSER ============ -->
    <div class="composer">
      <div class="composer-inner">
        <textarea
          v-model="input"
          class="input-area"
          placeholder="输入你的问题,按 Enter 发送(Shift+Enter 换行)…"
          rows="2"
          @keydown="onKeyDown"
          :disabled="streaming"
        />
        <button
          class="send-btn"
          :disabled="streaming || !input.trim()"
          @click="send"
          :title="streaming ? '正在生成…' : '发送 (Enter)'"
        >
          <span v-if="streaming" class="send-loading">···</span>
          <span v-else>↵</span>
        </button>
      </div>

      <div class="composer-foot">
        <div class="foot-item">
          <span class="label">模型</span>
          <span class="tag">Qwen3.6-Flash</span>
        </div>
        <span class="sep">·</span>
        <div class="foot-item">
          <span class="label">会话</span>
          <span class="tag">{{ sessionLabel }}</span>
        </div>
        <div class="foot-item hint-key">
          <kbd>↵</kbd> 发送 <span class="sep">·</span> <kbd>⇧↵</kbd> 换行
        </div>
      </div>
    </div>
  </main>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import MessageBubble from './MessageBubble.vue'

const props = defineProps({
  messages: { type: Array, default: () => [] },
  streaming: Boolean,
  currentSessionId: { type: Number, default: null },
})
const emit = defineEmits(['send'])

const input = ref('')
const scrollEl = ref(null)

const suggestions = [
  '总结一下我上传的所有文档',
  '帮我找出关于 X 的关键论述',
  '列出文档中提到的所有人物',
]

const sessionLabel = computed(() => {
  if (!props.currentSessionId) return '新会话'
  return `第 ${props.currentSessionId} 号`
})

function findPrevUserContent(idx) {
  for (let i = idx - 1; i >= 0; i--) {
    if (props.messages[i]?.role === 'user') {
      return props.messages[i].content || ''
    }
  }
  return ''
}

function send() {
  const q = input.value.trim()
  if (!q || props.streaming) return
  emit('send', q)
  input.value = ''
}

function onKeyDown(e) {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    send()
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (scrollEl.value) {
      scrollEl.value.scrollTop = scrollEl.value.scrollHeight
    }
  })
}

watch(() => props.messages.length, scrollToBottom)
watch(
  () => props.messages.map((m) => m.content).join(''),
  scrollToBottom,
)
</script>

<style scoped>
.chat-stream {
  display: flex;
  flex-direction: column;
  background: var(--paper);
  overflow: hidden;
  min-width: 0;
  position: relative;
}

.msg-area {
  flex: 1;
  overflow-y: auto;
  padding: 36px 44px 24px;
}

/* ============ HERO (empty state) ============ */
.hero {
  max-width: 580px;
  margin: 60px auto;
  animation: fade-up 0.6s ease-out both;
}
.hero-top {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 24px;
}
.hero-num {
  font-family: var(--font-display);
  font-style: italic;
  font-weight: 500;
  font-size: 64px;
  color: var(--vermillion);
  line-height: 1;
}
.hero-label {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.32em;
  color: var(--ash);
  padding-left: 16px;
  border-left: 1px solid var(--rule);
}
.hero-title {
  font-family: var(--font-display);
  font-weight: 400;
  font-size: 72px;
  color: var(--ink);
  letter-spacing: -0.01em;
  line-height: 1;
  margin-bottom: 8px;
}
.hero-sub {
  font-family: var(--font-mono);
  font-weight: 400;
  letter-spacing: 0.36em;
  color: var(--ash);
  font-size: 13px;
}
.hero-line {
  height: 2px;
  background: var(--ink);
  margin: 28px 0 22px;
}
.hero-tip {
  font-family: var(--font-body);
  font-size: 16px;
  line-height: 1.85;
  color: var(--ink-soft);
}

.hero-suggestions {
  margin-top: 32px;
  display: flex;
  flex-direction: column;
  gap: 1px;
  background: var(--rule-faint);
  border: 1px solid var(--rule-soft);
}
.suggestion {
  background: var(--paper-tint);
  padding: 14px 18px;
  font-family: var(--font-body);
  font-size: 14px;
  color: var(--ink);
  cursor: pointer;
  transition: all 0.15s;
  display: flex;
  align-items: center;
  gap: 12px;
}
.suggestion:hover {
  background: var(--paper-deep);
  color: var(--vermillion);
}
.sg-arrow {
  font-family: var(--font-mono);
  color: var(--ash-soft);
  transition: color 0.15s, transform 0.15s;
}
.suggestion:hover .sg-arrow {
  color: var(--vermillion);
  transform: translateX(2px);
}

/* ============ COMPOSER ============ */
.composer {
  border-top: var(--rule-h);
  background: var(--paper-tint);
  padding: 16px 44px 12px;
  flex-shrink: 0;
}
.composer-inner {
  display: flex;
  align-items: stretch;
  border: 1.5px solid var(--ink);
  background: var(--paper);
  transition: border-color 0.15s;
}
.composer-inner:focus-within {
  border-color: var(--vermillion);
}
.input-area {
  flex: 1;
  background: transparent;
  border: none;
  resize: none;
  outline: none;
  padding: 12px 14px;
  font-family: var(--font-body);
  font-size: 15px;
  color: var(--ink);
  line-height: 1.7;
  max-height: 200px;
}
.input-area::placeholder {
  color: var(--ash-soft);
  font-style: italic;
}
.input-area:disabled {
  background: transparent;
  color: var(--ash);
}
.send-btn {
  width: 52px;
  background: var(--ink);
  color: var(--paper);
  border: none;
  cursor: pointer;
  font-size: 20px;
  font-family: var(--font-mono);
  transition: background 0.2s;
  flex-shrink: 0;
}
.send-btn:hover:not(:disabled) {
  background: var(--vermillion);
}
.send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
.send-loading {
  animation: blink 1s steps(1) infinite;
  font-size: 18px;
}

.composer-foot {
  display: flex;
  gap: 14px;
  align-items: center;
  margin-top: 10px;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.16em;
  color: var(--ash);
}
.foot-item {
  display: flex;
  align-items: center;
  gap: 6px;
}
.tag {
  color: var(--ink);
  background: var(--paper-deep);
  padding: 2px 8px;
  border: 1px solid var(--rule-soft);
}
.sep {
  opacity: 0.4;
}
.hint-key {
  margin-left: auto;
}
.hint-key kbd {
  font-family: var(--font-mono);
  background: var(--paper-deep);
  border: 1px solid var(--rule-soft);
  border-bottom-width: 2px;
  padding: 1px 5px;
  font-size: 10px;
  margin: 0 2px;
  color: var(--ink);
}
</style>
