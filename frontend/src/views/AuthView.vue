<template>
  <div class="auth-page">
    <!-- ========== 左 · 版面 ========== -->
    <aside class="auth-side">
      <div class="grain"></div>

      <div class="side-top fade-up" style="animation-delay: 0.05s">
        <span class="brand-mark">№ 001</span>
        <span class="brand-divider"></span>
        <span class="brand-label">CARD&nbsp;INDEX&nbsp;·&nbsp;EST.&nbsp;2026</span>
      </div>

      <div class="side-mid">
        <h1 class="side-title fade-up" style="animation-delay: 0.15s">
          <span class="t-italic">extract</span>
          <span class="t-cn">文&middot;档&middot;内&middot;容&middot;提&middot;取&middot;器</span>
        </h1>
        <p class="side-desc fade-up" style="animation-delay: 0.3s">
          上传你的 PDF / Word / Markdown 等文档,<br />
          通过自然语言提问,精准提取所需内容。
        </p>

        <div class="side-pillars fade-up" style="animation-delay: 0.45s">
          <div class="pillar">
            <span class="p-num">01</span>
            <span class="p-text">多格式支持<br />PDF / Word / MD</span>
          </div>
          <div class="pillar">
            <span class="p-num">02</span>
            <span class="p-text">语义检索<br />精准定位原文</span>
          </div>
          <div class="pillar">
            <span class="p-num">03</span>
            <span class="p-text">流式回答<br />来源可追溯</span>
          </div>
        </div>
      </div>

      <div class="side-bottom fade-up" style="animation-delay: 0.55s">
        <div class="meta-row">
          <span class="label">EST.</span><span>2026</span>
        </div>
        <div class="meta-row">
          <span class="label">VER.</span><span>0.1.0</span>
        </div>
        <div class="meta-row">
          <span class="label">STATUS</span>
          <span class="dot-live">● ONLINE</span>
        </div>
      </div>
    </aside>

    <!-- ========== 右 · 表单 ========== -->
    <main class="auth-main">
      <div class="form-card fade-up" style="animation-delay: 0.2s">
        <div class="tab-row">
          <button
            :class="['tab', { active: mode === 'login' }]"
            @click="mode = 'login'"
          >
            <span class="tab-cn">登 录</span>
            <span class="tab-en">/ sign in</span>
          </button>
          <button
            :class="['tab', { active: mode === 'register' }]"
            @click="mode = 'register'"
          >
            <span class="tab-cn">注 册</span>
            <span class="tab-en">/ new card</span>
          </button>
        </div>

        <div class="form-body">
          <div class="form-group">
            <label class="form-label">USERNAME</label>
            <input
              v-model="form.username"
              class="form-input"
              placeholder="enter username…"
              autocomplete="username"
              @keydown.enter="onSubmit"
            />
          </div>

          <div class="form-group">
            <label class="form-label">PASSWORD</label>
            <input
              v-model="form.password"
              type="password"
              class="form-input"
              placeholder="••••••••"
              autocomplete="current-password"
              @keydown.enter="onSubmit"
            />
          </div>

          <button class="submit-btn" :disabled="loading" @click="onSubmit">
            <span v-if="!loading">
              {{ mode === 'login' ? 'OPEN ARCHIVE →' : 'ISSUE CARD →' }}
            </span>
            <span v-else class="loading-dots">working<span>.</span><span>.</span><span>.</span></span>
          </button>

          <div class="anon-row">
            <span class="anon-rule"></span>
            <span class="anon-or">OR</span>
            <span class="anon-rule"></span>
          </div>

          <button class="anon-btn" @click="enterAsAnon">
            以匿名身份直接进入 →
          </button>
        </div>
      </div>

      <!-- 装饰: 借书卡风格的右下角戳记 -->
      <div class="card-stamp">
        <div class="stamp-row">
          <span class="label">ISSUED</span><span>{{ today }}</span>
        </div>
        <div class="stamp-row">
          <span class="label">REF.</span><span>archive.{{ refId }}</span>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { reactive, ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as authApi from '@/api/auth'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()

const mode = ref('login')
const loading = ref(false)
const form = reactive({ username: '', password: '' })

const today = new Date().toISOString().slice(0, 10).replace(/-/g, '.')
const refId = computed(() =>
  Math.random().toString(36).slice(2, 10).toUpperCase(),
)

async function onSubmit() {
  if (!form.username.trim() || !form.password) {
    ElMessage.warning('用户名和密码不能为空')
    return
  }
  loading.value = true
  try {
    const fn = mode.value === 'login' ? authApi.login : authApi.register
    const res = await fn(form.username.trim(), form.password)
    userStore.loginSuccess(res.access_token, res.username)
    ElMessage.success(mode.value === 'login' ? '欢迎回来' : '档案卡已签发')
    router.push('/')
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '操作失败,请重试')
  } finally {
    loading.value = false
  }
}

function enterAsAnon() {
  userStore.ensureIdentity()
  router.push('/')
}
</script>

<style scoped>
.auth-page {
  display: grid;
  grid-template-columns: minmax(360px, 45%) 1fr;
  min-height: 100vh;
  background: var(--paper);
}

/* ============ LEFT ============ */
.auth-side {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 56px 64px;
  background: var(--paper-deep);
  border-right: var(--rule-h);
  overflow: hidden;
}

/* 纸张纹理 + 微红光晕 */
.grain {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background-image:
    radial-gradient(
      circle at 18% 25%,
      rgba(198, 61, 23, 0.05) 0,
      transparent 45%
    ),
    radial-gradient(
      circle at 80% 90%,
      rgba(90, 107, 59, 0.04) 0,
      transparent 50%
    ),
    repeating-linear-gradient(
      0deg,
      transparent 0,
      transparent 31px,
      rgba(26, 26, 23, 0.035) 31px,
      rgba(26, 26, 23, 0.035) 32px
    );
  z-index: 0;
}

.side-top,
.side-mid,
.side-bottom {
  position: relative;
  z-index: 1;
}

.side-top {
  display: flex;
  align-items: center;
  gap: 18px;
}
.brand-mark {
  font-family: var(--font-display);
  font-style: italic;
  font-weight: 500;
  font-size: 36px;
  color: var(--vermillion);
  line-height: 1;
}
.brand-divider {
  width: 28px;
  height: 1px;
  background: var(--ink);
}
.brand-label {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.32em;
  color: var(--ash);
}

.side-mid {
  max-width: 540px;
}
.side-title {
  margin-bottom: 32px;
  line-height: 0.92;
}
.t-italic {
  display: block;
  font-family: var(--font-display);
  font-style: italic;
  font-weight: 300;
  font-size: clamp(80px, 9vw, 132px);
  font-variation-settings: 'opsz' 144, 'SOFT' 50;
  color: var(--ink);
  letter-spacing: -0.02em;
}
.t-cn {
  display: block;
  margin-top: 16px;
  font-family: var(--font-body);
  font-size: clamp(20px, 1.8vw, 26px);
  font-weight: 500;
  color: var(--ink-soft);
  letter-spacing: 0.32em;
}
.side-desc {
  font-family: var(--font-body);
  font-size: 17px;
  line-height: 1.85;
  color: var(--ink-soft);
  border-left: 3px solid var(--vermillion);
  padding-left: 18px;
  margin-bottom: 40px;
}

.side-pillars {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
  border-top: 1px solid var(--rule-soft);
  padding-top: 24px;
}
.pillar {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.p-num {
  font-family: var(--font-display);
  font-style: italic;
  font-weight: 400;
  font-size: 32px;
  color: var(--vermillion);
  line-height: 1;
}
.p-text {
  font-family: var(--font-body);
  font-size: 13px;
  line-height: 1.5;
  color: var(--ink);
}

.side-bottom {
  display: flex;
  gap: 56px;
  border-top: 1px solid var(--rule-soft);
  padding-top: 24px;
}
.meta-row {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-family: var(--font-mono);
  font-size: 13px;
}
.meta-row .label {
  font-size: 9px;
}
.dot-live {
  color: var(--moss);
  font-weight: 500;
}

/* ============ RIGHT ============ */
.auth-main {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 48px 80px;
  position: relative;
}
.form-card {
  max-width: 440px;
  width: 100%;
}

.tab-row {
  display: flex;
  gap: 36px;
  border-bottom: var(--rule-h);
  margin-bottom: 44px;
}
.tab {
  background: none;
  border: none;
  padding: 14px 0;
  cursor: pointer;
  color: var(--ash);
  position: relative;
  transition: color 0.2s;
  display: flex;
  align-items: baseline;
  gap: 6px;
}
.tab-cn {
  font-family: var(--font-body);
  font-size: 17px;
  font-weight: 500;
}
.tab-en {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.16em;
}
.tab.active {
  color: var(--ink);
}
.tab.active::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 3px;
  background: var(--vermillion);
}

.form-group {
  margin-bottom: 28px;
}
.form-label {
  display: block;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.26em;
  color: var(--ash);
  margin-bottom: 10px;
}
.form-input {
  width: 100%;
  padding: 14px 0;
  background: transparent;
  border: none;
  border-bottom: 1.5px solid var(--ink);
  font-family: var(--font-mono);
  font-size: 16px;
  color: var(--ink);
  outline: none;
  transition: border-color 0.2s;
}
.form-input::placeholder {
  color: var(--ash-soft);
  font-style: italic;
}
.form-input:focus {
  border-bottom-color: var(--vermillion);
}

.submit-btn {
  margin-top: 12px;
  width: 100%;
  padding: 18px;
  background: var(--ink);
  color: var(--paper);
  border: none;
  font-family: var(--font-mono);
  font-size: 13px;
  letter-spacing: 0.26em;
  cursor: pointer;
  transition: background 0.2s, transform 0.1s;
}
.submit-btn:hover:not(:disabled) {
  background: var(--vermillion);
}
.submit-btn:active:not(:disabled) {
  transform: translateY(1px);
}
.submit-btn:disabled {
  opacity: 0.5;
  cursor: wait;
}

.loading-dots span {
  animation: blink 1s steps(1) infinite;
}
.loading-dots span:nth-child(2) {
  animation-delay: 0.2s;
}
.loading-dots span:nth-child(3) {
  animation-delay: 0.4s;
}

.anon-row {
  margin: 28px 0 14px;
  display: flex;
  align-items: center;
  gap: 10px;
}
.anon-rule {
  flex: 1;
  height: 1px;
  background: var(--rule-soft);
}
.anon-or {
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.32em;
  color: var(--ash);
}

.anon-btn {
  width: 100%;
  padding: 14px;
  background: transparent;
  border: 1px solid var(--ink);
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: 0.16em;
  cursor: pointer;
  transition: all 0.2s;
}
.anon-btn:hover {
  background: var(--ink);
  color: var(--paper);
}

.card-stamp {
  position: absolute;
  bottom: 40px;
  right: 80px;
  display: flex;
  gap: 32px;
  border: 1px dashed var(--rule-soft);
  padding: 12px 18px;
  transform: rotate(-2deg);
  opacity: 0.85;
}
.stamp-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-family: var(--font-mono);
  font-size: 11px;
}
.stamp-row .label {
  font-size: 9px;
}

@media (max-width: 960px) {
  .auth-page {
    grid-template-columns: 1fr;
  }
  .auth-side {
    padding: 36px 28px;
    border-right: none;
    border-bottom: var(--rule-h);
  }
  .auth-main {
    padding: 40px 28px;
  }
  .card-stamp {
    right: 28px;
    bottom: 20px;
  }
  .side-pillars {
    display: none;
  }
}
</style>
