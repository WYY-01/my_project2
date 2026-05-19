<template>
  <aside class="doc-panel">
    <div class="panel-head">
      <div class="head-left">
        <span class="label">文档列表</span>
        <span class="count">{{ documents.length }}</span>
      </div>
    </div>

    <!-- 上传区 -->
    <div
      :class="['upload-zone', { dragging, uploading }]"
      @dragover.prevent="dragging = true"
      @dragleave.prevent="dragging = false"
      @drop.prevent="onDrop"
      @click="onClick"
    >
      <input
        ref="fileInput"
        type="file"
        hidden
        accept=".pdf,.docx,.doc,.md,.markdown,.txt,.log"
        @change="onPick"
      />

      <template v-if="uploading">
        <div class="up-icon spinning">◐</div>
        <div class="up-text">正在入库…</div>
        <div class="up-fmt">向量化中</div>
      </template>
      <template v-else>
        <div class="up-icon">+</div>
        <div class="up-text">{{ dragging ? '松开以上传' : '点击或拖入文档' }}</div>
        <div class="up-fmt">支持 PDF / DOCX / MD / TXT(≤20MB)</div>
      </template>
    </div>

    <!-- 文档列表 -->
    <div class="doc-list">
      <div
        v-for="(name, idx) in documents"
        :key="name"
        class="doc-item"
      >
        <span class="d-num">{{ String(idx + 1).padStart(3, '0') }}</span>
        <span class="d-name" :title="name">{{ name }}</span>
        <button class="d-del" @click="$emit('delete', name)" title="移除">
          ×
        </button>
      </div>

      <div v-if="!documents.length" class="empty">
        <div class="empty-mark">∅</div>
        <div class="empty-text">暂无文档</div>
        <div class="empty-tip">上传后即可提问</div>
      </div>
    </div>

  </aside>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  documents: { type: Array, default: () => [] },
  uploading: Boolean,
})
const emit = defineEmits(['upload', 'delete'])

const dragging = ref(false)
const fileInput = ref(null)

function onClick() {
  fileInput.value?.click()
}

function onPick(e) {
  const f = e.target.files?.[0]
  if (f) emit('upload', f)
  if (e.target) e.target.value = ''
}

function onDrop(e) {
  dragging.value = false
  const f = e.dataTransfer.files?.[0]
  if (f) emit('upload', f)
}
</script>

<style scoped>
.doc-panel {
  display: flex;
  flex-direction: column;
  background: var(--paper-deep);
  border-left: var(--rule-h);
  overflow: hidden;
  position: relative;
}
.doc-panel::before {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image: repeating-linear-gradient(
    0deg,
    transparent 0,
    transparent 31px,
    rgba(26, 26, 23, 0.025) 31px,
    rgba(26, 26, 23, 0.025) 32px
  );
}

.panel-head {
  position: relative;
  z-index: 1;
  padding: 16px 18px;
  border-bottom: var(--rule-h);
  background: var(--paper-deep);
}
.head-left {
  display: flex;
  align-items: baseline;
  gap: 10px;
}
.count {
  font-family: var(--font-display);
  font-style: italic;
  font-weight: 500;
  font-size: 22px;
  color: var(--vermillion);
  line-height: 1;
}

/* 上传区 */
.upload-zone {
  position: relative;
  z-index: 1;
  margin: 16px;
  padding: 24px 16px;
  border: 1.5px dashed var(--rule);
  background: var(--paper-tint);
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}
.upload-zone:hover,
.upload-zone.dragging {
  border-color: var(--vermillion);
  border-style: solid;
  background: var(--paper);
}
.upload-zone.uploading {
  border-color: var(--vermillion);
  cursor: wait;
}
.up-icon {
  font-family: var(--font-display);
  font-size: 40px;
  font-weight: 300;
  color: var(--vermillion);
  line-height: 1;
  margin-bottom: 2px;
}
.up-icon.spinning {
  animation: spin 1.5s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
.up-text {
  font-family: var(--font-body);
  font-size: 13px;
  color: var(--ink);
}
.up-fmt {
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.22em;
  color: var(--ash);
}

.list-head {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 18px 10px;
}
.list-head .hr {
  flex: 1;
  height: 1px;
  background: var(--rule-soft);
}

.doc-list {
  position: relative;
  z-index: 1;
  flex: 1;
  overflow-y: auto;
  padding: 0 18px;
}

.doc-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 0;
  border-bottom: 1px solid var(--rule-faint);
  transition: background 0.15s;
}
.doc-item:hover {
  background: var(--paper-tint);
  margin: 0 -18px;
  padding-left: 18px;
  padding-right: 18px;
}
.d-num {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--ash-soft);
  letter-spacing: 0.08em;
  flex-shrink: 0;
}
.d-name {
  flex: 1;
  font-family: var(--font-body);
  font-size: 13px;
  color: var(--ink);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.d-del {
  background: none;
  border: none;
  font-size: 16px;
  color: var(--ash-soft);
  cursor: pointer;
  padding: 0 4px;
  line-height: 1;
  transition: color 0.15s;
  opacity: 0;
}
.doc-item:hover .d-del {
  opacity: 1;
}
.d-del:hover {
  color: var(--vermillion);
}

.empty {
  text-align: center;
  padding: 36px 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.empty-mark {
  font-family: var(--font-display);
  font-size: 48px;
  color: var(--rule-soft);
  font-weight: 300;
  line-height: 1;
}
.empty-text {
  font-family: var(--font-body);
  font-size: 13px;
  color: var(--ash);
}
.empty-tip {
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.16em;
  color: var(--ash-soft);
}

.panel-foot {
  position: relative;
  z-index: 1;
  border-top: var(--rule-h);
  padding: 12px 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  background: var(--paper-deep);
}
.foot-row {
  display: flex;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.06em;
}
.foot-row .value {
  color: var(--ink);
  font-weight: 500;
}
</style>
