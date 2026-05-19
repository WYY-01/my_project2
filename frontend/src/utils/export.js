/**
 * 导出 / 复制工具
 * 支持三种格式: Markdown (.md) / 纯文本 (.txt) / 网页 (.html)
 * 仅依赖浏览器原生 API,无第三方包
 */

// =============================================================================
// 内部工具
// =============================================================================

function pad2(n) {
  return String(n).padStart(2, '0')
}

function formatNow() {
  const d = new Date()
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ${pad2(d.getHours())}:${pad2(d.getMinutes())}`
}

function safeFilename(s) {
  return (s || '导出').replace(/[\\/:*?"<>|\r\n]+/g, '_').slice(0, 60)
}

function escHtml(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

/**
 * 触发浏览器下载一段文本
 */
export function downloadText(content, filename, mime = 'text/plain;charset=utf-8') {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

/**
 * 复制纯文本到剪贴板
 */
export async function copyText(text) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(text)
      return true
    }
    const ta = document.createElement('textarea')
    ta.value = text
    ta.style.position = 'fixed'
    ta.style.left = '-9999px'
    document.body.appendChild(ta)
    ta.select()
    const ok = document.execCommand('copy')
    document.body.removeChild(ta)
    return ok
  } catch {
    return false
  }
}

// =============================================================================
// 单条助手回复 — 三种格式
// =============================================================================

function messageToMarkdown(msg, question = '') {
  const lines = []
  lines.push('# 文档内容提取 · 单次回答')
  lines.push('')
  lines.push(`> 导出时间: ${formatNow()}`)
  lines.push('')
  if (question) {
    lines.push('## 提问')
    lines.push('')
    lines.push(question)
    lines.push('')
  }
  lines.push('## 回答')
  lines.push('')
  lines.push(msg.content || '')
  lines.push('')
  if (msg.sources?.length) {
    lines.push('## 参考来源')
    lines.push('')
    msg.sources.forEach((s, i) => {
      lines.push(`**[${i + 1}] ${s.source}**`)
      lines.push('')
      lines.push(`> ${(s.snippet || '').replace(/\n+/g, ' ')}`)
      lines.push('')
    })
  }
  return lines.join('\n')
}

function messageToText(msg, question = '') {
  const lines = []
  lines.push('=========================================')
  lines.push('  文档内容提取 · 单次回答')
  lines.push('=========================================')
  lines.push(`导出时间: ${formatNow()}`)
  lines.push('')
  if (question) {
    lines.push('【提问】')
    lines.push(question)
    lines.push('')
  }
  lines.push('【回答】')
  lines.push(msg.content || '')
  lines.push('')
  if (msg.sources?.length) {
    lines.push('【参考来源】')
    msg.sources.forEach((s, i) => {
      lines.push(`  [${i + 1}] ${s.source}`)
      lines.push(`      ${(s.snippet || '').replace(/\n+/g, ' ')}`)
    })
  }
  return lines.join('\n')
}

function messageToHtml(msg, question = '') {
  const sourcesHtml = (msg.sources || [])
    .map(
      (s, i) =>
        `<li><strong>[${i + 1}] ${escHtml(s.source)}</strong>` +
        `<blockquote>${escHtml(s.snippet || '')}</blockquote></li>`,
    )
    .join('\n')

  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>文档内容提取 · 单次回答</title>
<style>
  body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif;
         max-width: 760px; margin: 40px auto; padding: 0 24px;
         line-height: 1.85; color: #1a1a17; background: #f5f1e8; }
  h1 { font-size: 26px; border-bottom: 2px solid #c63d17; padding-bottom: 10px; }
  h2 { color: #c63d17; margin-top: 32px; font-size: 18px; letter-spacing: 0.08em; }
  .meta { color: #888; font-size: 13px; margin-bottom: 24px; font-family: ui-monospace, monospace; }
  .q { background: #1a1a17; color: #f5f1e8; padding: 14px 18px; }
  .answer { white-space: pre-wrap; }
  ul { padding-left: 0; list-style: none; }
  ul li { margin-bottom: 16px; padding-left: 14px; border-left: 3px solid #c89b3c; }
  blockquote { color: #6b6457; font-size: 14px; margin: 6px 0 0; padding: 0;
               font-family: ui-monospace, monospace; }
</style>
</head>
<body>
<h1>文档内容提取 · 单次回答</h1>
<div class="meta">导出时间: ${formatNow()}</div>
${question ? `<h2>提问</h2><div class="q">${escHtml(question)}</div>` : ''}
<h2>回答</h2>
<div class="answer">${escHtml(msg.content)}</div>
${msg.sources?.length ? `<h2>参考来源</h2><ul>${sourcesHtml}</ul>` : ''}
</body>
</html>`
}

// =============================================================================
// 整个会话 — 三种格式
// =============================================================================

function sessionToMarkdown(messages, title = '会话记录') {
  const lines = [`# ${title}`, '']
  lines.push(`> 导出时间: ${formatNow()}  ·  共 ${messages.length} 条消息`)
  lines.push('')
  lines.push('---')
  lines.push('')

  for (const m of messages) {
    if (m.role === 'user') {
      lines.push('### 🧑 我')
      lines.push('')
      lines.push(m.content || '')
    } else if (m.role === 'assistant') {
      lines.push('### 🤖 助手')
      lines.push('')
      lines.push(m.content || '')
      if (m.sources?.length) {
        lines.push('')
        lines.push('**参考来源:**')
        lines.push('')
        m.sources.forEach((s, i) => {
          const snippet = (s.snippet || '').replace(/\n+/g, ' ')
          lines.push(`- **[${i + 1}] ${s.source}** — ${snippet}`)
        })
      }
    }
    lines.push('')
    lines.push('---')
    lines.push('')
  }
  return lines.join('\n')
}

function sessionToText(messages, title = '会话记录') {
  const lines = []
  lines.push('=========================================')
  lines.push(`  ${title}`)
  lines.push('=========================================')
  lines.push(`导出时间: ${formatNow()}    共 ${messages.length} 条消息`)
  lines.push('')

  for (const m of messages) {
    if (m.role === 'user') {
      lines.push('--- [我] ---')
      lines.push(m.content || '')
    } else if (m.role === 'assistant') {
      lines.push('--- [助手] ---')
      lines.push(m.content || '')
      if (m.sources?.length) {
        lines.push('')
        lines.push('  参考来源:')
        m.sources.forEach((s, i) => {
          lines.push(`    [${i + 1}] ${s.source}`)
          lines.push(`        ${(s.snippet || '').replace(/\n+/g, ' ')}`)
        })
      }
    }
    lines.push('')
  }
  return lines.join('\n')
}

function sessionToHtml(messages, title = '会话记录') {
  const items = messages
    .map((m) => {
      if (m.role === 'user') {
        return `<div class="msg user"><div class="role">🧑 我</div><div class="body">${escHtml(m.content)}</div></div>`
      }
      const sources = m.sources?.length
        ? `<details class="srcs"><summary>参考来源 · 共 ${m.sources.length} 段</summary><ul>` +
          m.sources
            .map(
              (s, i) =>
                `<li><strong>[${i + 1}] ${escHtml(s.source)}</strong>` +
                `<blockquote>${escHtml(s.snippet || '')}</blockquote></li>`,
            )
            .join('') +
          '</ul></details>'
        : ''
      return `<div class="msg asst"><div class="role">🤖 助手</div><div class="body">${escHtml(m.content)}</div>${sources}</div>`
    })
    .join('\n')

  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>${escHtml(title)}</title>
<style>
  body { font-family: -apple-system, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif;
         max-width: 820px; margin: 40px auto; padding: 0 24px;
         line-height: 1.85; color: #1a1a17; background: #f5f1e8; }
  h1 { font-size: 28px; border-bottom: 2px solid #c63d17; padding-bottom: 10px; }
  .meta { color: #888; font-size: 13px; margin-bottom: 32px; font-family: ui-monospace, monospace; }
  .msg { margin-bottom: 28px; }
  .msg .role { font-size: 12px; letter-spacing: 0.18em; color: #6b6457; margin-bottom: 8px; }
  .msg.user .body { background: #1a1a17; color: #f5f1e8; padding: 14px 18px; }
  .msg.asst .body { border-left: 3px solid #c63d17; padding: 4px 0 4px 18px; white-space: pre-wrap; }
  details.srcs { margin: 12px 0 0 21px; }
  details.srcs summary { cursor: pointer; color: #c63d17; font-size: 13px; }
  details.srcs ul { padding-left: 0; list-style: none; margin-top: 10px; }
  details.srcs li { margin-bottom: 12px; padding-left: 12px; border-left: 3px solid #c89b3c; }
  blockquote { color: #6b6457; font-size: 13px; margin: 4px 0 0; padding: 0;
               font-family: ui-monospace, monospace; }
</style>
</head>
<body>
<h1>${escHtml(title)}</h1>
<div class="meta">导出时间: ${formatNow()}  ·  共 ${messages.length} 条消息</div>
${items}
</body>
</html>`
}

// =============================================================================
// Word —— 把样式化 HTML 包装成 .doc (application/msword)
// Word 能识别带 Office namespace 的 HTML,中文显示完美,无需任何库
// =============================================================================

function wrapAsWord(innerHtml, title) {
  return `<html xmlns:o='urn:schemas-microsoft-com:office:office'
      xmlns:w='urn:schemas-microsoft-com:office:word'
      xmlns='http://www.w3.org/TR/REC-html40'>
<head>
<meta charset="utf-8">
<title>${escHtml(title)}</title>
<!--[if gte mso 9]><xml>
<w:WordDocument>
  <w:View>Print</w:View>
  <w:Zoom>100</w:Zoom>
  <w:DoNotOptimizeForBrowser/>
</w:WordDocument></xml><![endif]-->
<style>
  body { font-family: "Microsoft YaHei", "SimSun", sans-serif; line-height: 1.8; color: #1a1a17; }
  h1 { font-size: 22pt; border-bottom: 2px solid #c63d17; padding-bottom: 6pt; }
  h2 { color: #c63d17; font-size: 14pt; margin-top: 18pt; }
  .meta { color: #888; font-size: 10pt; margin-bottom: 16pt; }
  .q { background: #1a1a17; color: #f5f1e8; padding: 10pt 14pt; }
  ul { padding-left: 0; list-style: none; }
  ul li { margin-bottom: 10pt; padding-left: 10pt; border-left: 3px solid #c89b3c; }
  blockquote { color: #555; font-size: 10pt; margin: 4pt 0 0; padding: 0; }
  .msg { margin-bottom: 16pt; }
  .msg .role { font-size: 9pt; letter-spacing: 0.18em; color: #6b6457; margin-bottom: 6pt; }
  .msg.user .body { background: #1a1a17; color: #f5f1e8; padding: 10pt 14pt; }
  .msg.asst .body { border-left: 3px solid #c63d17; padding: 0 0 0 14pt; }
</style>
</head>
<body>${innerHtml}</body>
</html>`
}

function messageToWord(msg, question = '') {
  const sourcesHtml = (msg.sources || [])
    .map(
      (s, i) =>
        `<li><strong>[${i + 1}] ${escHtml(s.source)}</strong>` +
        `<blockquote>${escHtml(s.snippet || '')}</blockquote></li>`,
    )
    .join('')
  const body =
    `<h1>文档内容提取 · 单次回答</h1>` +
    `<div class="meta">导出时间: ${formatNow()}</div>` +
    (question ? `<h2>提问</h2><div class="q">${escHtml(question)}</div>` : '') +
    `<h2>回答</h2><div>${escHtml(msg.content || '').replace(/\n/g, '<br>')}</div>` +
    (msg.sources?.length ? `<h2>参考来源</h2><ul>${sourcesHtml}</ul>` : '')
  return wrapAsWord(body, '文档内容提取 · 单次回答')
}

function sessionToWord(messages, title = '会话记录') {
  const items = messages
    .map((m) => {
      if (m.role === 'user') {
        return `<div class="msg user"><div class="role">我</div><div class="body">${escHtml(m.content).replace(/\n/g, '<br>')}</div></div>`
      }
      const sources = m.sources?.length
        ? `<div style="margin: 6pt 0 0 18pt;"><strong style="color:#c63d17;">参考来源 (共 ${m.sources.length} 段):</strong><ul>` +
          m.sources
            .map(
              (s, i) =>
                `<li><strong>[${i + 1}] ${escHtml(s.source)}</strong>` +
                `<blockquote>${escHtml(s.snippet || '')}</blockquote></li>`,
            )
            .join('') +
          '</ul></div>'
        : ''
      return `<div class="msg asst"><div class="role">助手</div><div class="body">${escHtml(m.content).replace(/\n/g, '<br>')}</div>${sources}</div>`
    })
    .join('')
  const body =
    `<h1>${escHtml(title)}</h1>` +
    `<div class="meta">导出时间: ${formatNow()}  ·  共 ${messages.length} 条消息</div>` +
    items
  return wrapAsWord(body, title)
}

// =============================================================================
// PDF —— 打开新窗口渲染 HTML + 自动唤起浏览器打印 (用户选「另存为 PDF」)
// 中文渲染完全交给浏览器,无需嵌入字体
// =============================================================================

function printHtmlAsPdf(html, suggestedName) {
  const win = window.open('', '_blank', 'width=900,height=700')
  if (!win) {
    alert('浏览器拦截了弹窗,请允许弹窗后重试导出 PDF')
    return false
  }
  win.document.open()
  win.document.write(html)
  win.document.close()

  const triggerPrint = () => {
    try {
      win.document.title = suggestedName  // 影响打印对话框默认文件名
      win.focus()
      win.print()
    } catch {
      /* 用户可能已关掉新窗口 */
    }
  }

  // 等待资源加载完成再打印,确保字体/样式齐全
  if (win.document.readyState === 'complete') {
    setTimeout(triggerPrint, 200)
  } else {
    win.onload = () => setTimeout(triggerPrint, 200)
  }
  return true
}

// =============================================================================
// 对外统一接口
// =============================================================================

/** 支持的格式: 'md' | 'txt' | 'html' | 'doc' | 'pdf' */
const FORMAT_META = {
  md:   { ext: 'md',   mime: 'text/markdown;charset=utf-8' },
  txt:  { ext: 'txt',  mime: 'text/plain;charset=utf-8' },
  html: { ext: 'html', mime: 'text/html;charset=utf-8' },
  doc:  { ext: 'doc',  mime: 'application/msword;charset=utf-8' },
  pdf:  { ext: 'pdf',  mime: '' },   // 走 window.print
}

export function exportMessage(msg, question = '', format = 'md') {
  const baseName = `回答-${safeFilename(question.slice(0, 20) || '未命名')}-${Date.now()}`

  if (format === 'pdf') {
    // PDF 走打印另存
    const html = messageToHtml(msg, question)
    printHtmlAsPdf(html, baseName)
    return
  }

  const meta = FORMAT_META[format] || FORMAT_META.md
  let content
  if (format === 'txt')       content = messageToText(msg, question)
  else if (format === 'html') content = messageToHtml(msg, question)
  else if (format === 'doc')  content = messageToWord(msg, question)
  else                        content = messageToMarkdown(msg, question)

  downloadText(content, `${baseName}.${meta.ext}`, meta.mime)
}

export function exportSession(messages, title = '会话记录', format = 'md') {
  const baseName = `${safeFilename(title)}-${Date.now()}`

  if (format === 'pdf') {
    const html = sessionToHtml(messages, title)
    printHtmlAsPdf(html, baseName)
    return
  }

  const meta = FORMAT_META[format] || FORMAT_META.md
  let content
  if (format === 'txt')       content = sessionToText(messages, title)
  else if (format === 'html') content = sessionToHtml(messages, title)
  else if (format === 'doc')  content = sessionToWord(messages, title)
  else                        content = sessionToMarkdown(messages, title)

  downloadText(content, `${baseName}.${meta.ext}`, meta.mime)
}
