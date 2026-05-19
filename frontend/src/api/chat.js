import client, { streamHeaders } from './client'

export const listSessions = () =>
  client.get('/chat/sessions').then((r) => r.data)

export const createSession = (title) =>
  client.post('/chat/sessions', { title }).then((r) => r.data)

export const listMessages = (sid) =>
  client.get(`/chat/sessions/${sid}/messages`).then((r) => r.data)

export const deleteSession = (sid) =>
  client.delete(`/chat/sessions/${sid}`).then((r) => r.data)

/**
 * SSE 流式问答 —— 用 fetch + ReadableStream 解析后端 event-stream
 * @param {object} body  { query, session_id, mode }
 * @param {object} cb    { onMeta, onContent, onSources, onError, onDone }
 * @returns {Promise<{abort: Function}>}
 */
export async function chatStream(body, cb = {}) {
  const ctrl = new AbortController()

  ;(async () => {
    let res
    try {
      res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: streamHeaders(),
        body: JSON.stringify(body),
        signal: ctrl.signal,
      })
    } catch (e) {
      cb.onError?.(e)
      cb.onDone?.()
      return
    }

    if (!res.ok || !res.body) {
      cb.onError?.(new Error(`HTTP ${res.status}`))
      cb.onDone?.()
      return
    }

    const reader = res.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''

    try {
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        let idx
        while ((idx = buffer.indexOf('\n\n')) !== -1) {
          const raw = buffer.slice(0, idx)
          buffer = buffer.slice(idx + 2)
          if (raw.trim()) parseEvent(raw, cb)
        }
      }
    } catch (e) {
      if (e.name !== 'AbortError') cb.onError?.(e)
    } finally {
      cb.onDone?.()
    }
  })()

  return { abort: () => ctrl.abort() }
}

function parseEvent(raw, cb) {
  let event = 'message'
  let data = ''
  for (const line of raw.split('\n')) {
    if (line.startsWith('event: ')) event = line.slice(7).trim()
    else if (line.startsWith('data: ')) data += line.slice(6)
  }

  if (data === '[DONE]') return

  try {
    const payload = JSON.parse(data)
    switch (event) {
      case 'meta':
        cb.onMeta?.(payload)
        break
      case 'sources':
        cb.onSources?.(payload.sources || [])
        break
      case 'error':
        cb.onError?.(new Error(payload.error || 'unknown error'))
        break
      default:
        if (typeof payload.content === 'string') {
          cb.onContent?.(payload.content)
        }
    }
  } catch {
    /* 忽略非 JSON 行 */
  }
}
