<template>
  <div class="source-card">
    <div class="card-head">
      <span class="src-num">来源 {{ index }}</span>
    </div>
    <div class="card-body">
      <p class="snippet">{{ source.snippet }}</p>
    </div>
    <div class="card-foot">
      <span class="foot-arrow">↳</span>
      <span class="src-name" :title="source.source">{{ source.source }}</span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  index: { type: Number, required: true },
  source: { type: Object, required: true },
})
</script>

<style scoped>
.source-card {
  flex: 0 0 248px;
  background: var(--paper-deep);
  border: 1px solid var(--ink);
  display: flex;
  flex-direction: column;
  position: relative;
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}
.source-card::before {
  content: '';
  position: absolute;
  top: 4px;
  left: 4px;
  right: -4px;
  bottom: -4px;
  background: transparent;
  border: 1px solid var(--rule-soft);
  z-index: -1;
  transition: transform 0.18s ease;
}
.source-card:hover {
  transform: translate(-2px, -2px);
}
.source-card:hover::before {
  transform: translate(4px, 4px);
}

.card-head {
  background: var(--ochre);
  padding: 6px 12px;
  border-bottom: 1px solid var(--ink);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.src-num {
  font-family: var(--font-body);
  font-size: 12px;
  letter-spacing: 0.08em;
  color: var(--ink);
  font-weight: 600;
}
.src-dot {
  font-size: 8px;
  color: var(--ink);
  opacity: 0.6;
}

.card-body {
  flex: 1;
  padding: 12px 12px;
  min-height: 92px;
  background:
    linear-gradient(var(--paper-deep), var(--paper-deep)),
    repeating-linear-gradient(
      0deg,
      transparent 0,
      transparent 17px,
      rgba(26, 26, 23, 0.06) 17px,
      rgba(26, 26, 23, 0.06) 18px
    );
  background-blend-mode: multiply;
}
.snippet {
  font-family: var(--font-mono);
  font-size: 11px;
  line-height: 1.55;
  color: var(--ink-soft);
  display: -webkit-box;
  -webkit-line-clamp: 4;
  line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-foot {
  padding: 8px 12px;
  border-top: 1px dashed var(--rule-soft);
  background: var(--paper-tint);
  display: flex;
  align-items: center;
  gap: 6px;
}
.foot-arrow {
  font-family: var(--font-mono);
  color: var(--ash-soft);
  font-size: 11px;
}
.src-name {
  font-family: var(--font-body);
  font-size: 11px;
  color: var(--vermillion);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
