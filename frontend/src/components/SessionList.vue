<template>
  <aside class="session-panel">
    <div class="panel-head">
      <div class="head-left">
        <span class="label">会话列表</span>
        <span class="count">{{ sessions.length }}</span>
      </div>
      <button class="add-btn" @click="$emit('new')">+ 新建</button>
    </div>

    <div class="session-list">
      <div
        v-for="(s, idx) in sessions"
        :key="s.id"
        :class="['session-item', { active: s.id === current }]"
        @click="$emit('select', s.id)"
      >
        <div class="s-row">
          <span class="s-num">{{ formatNum(idx + 1) }}</span>
          <span class="s-title">{{ s.title || '未命名会话' }}</span>
        </div>
        <div class="s-meta">
          <span class="s-date">{{ formatDate(s.created_at) }}</span>
          <button class="s-del" @click.stop="$emit('delete', s.id)" title="删除">
            ×
          </button>
        </div>
      </div>

      <div v-if="!sessions.length" class="empty">
        <span class="empty-mark">∅</span>
        <span class="empty-text">还没有会话</span>
        <span class="empty-tip">点击右上「新建」开始</span>
      </div>
    </div>
  </aside>
</template>

<script setup>
defineProps({
  sessions: { type: Array, default: () => [] },
  current: { type: Number, default: null },
})
defineEmits(['select', 'new', 'delete'])

function formatNum(n) {
  return String(n).padStart(2, '0')
}
function formatDate(iso) {
  if (!iso) return '——'
  const d = new Date(iso)
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${m}.${day} ${hh}:${mm}`
}
</script>

<style scoped>
.session-panel {
  display: flex;
  flex-direction: column;
  background: var(--paper-deep);
  border-right: var(--rule-h);
  overflow: hidden;
  position: relative;
}
.session-panel::before {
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
  display: flex;
  justify-content: space-between;
  align-items: center;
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
.add-btn {
  background: var(--vermillion);
  color: var(--paper);
  border: none;
  padding: 6px 12px;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.2em;
  cursor: pointer;
  transition: background 0.15s;
}
.add-btn:hover {
  background: var(--vermillion-deep);
}

.session-list {
  position: relative;
  z-index: 1;
  flex: 1;
  overflow-y: auto;
}

.session-item {
  padding: 14px 18px;
  cursor: pointer;
  border-bottom: 1px solid var(--rule-faint);
  transition: background 0.15s;
  position: relative;
}
.session-item:hover {
  background: var(--paper-tint);
}
.session-item.active {
  background: var(--paper);
}
.session-item.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
  background: var(--vermillion);
}

.s-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 6px;
}
.s-num {
  font-family: var(--font-display);
  font-style: italic;
  font-weight: 500;
  font-size: 18px;
  color: var(--vermillion);
  flex-shrink: 0;
}
.s-title {
  font-family: var(--font-body);
  font-size: 14px;
  color: var(--ink);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}
.s-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-left: 28px;
}
.s-date {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--ash);
  letter-spacing: 0.1em;
}
.s-del {
  background: none;
  border: none;
  font-size: 16px;
  color: var(--ash-soft);
  cursor: pointer;
  padding: 0 6px;
  line-height: 1;
  transition: color 0.15s;
  opacity: 0;
}
.session-item:hover .s-del {
  opacity: 1;
}
.s-del:hover {
  color: var(--vermillion);
}

.empty {
  text-align: center;
  padding: 48px 20px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.empty-mark {
  font-family: var(--font-display);
  font-size: 56px;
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
</style>
