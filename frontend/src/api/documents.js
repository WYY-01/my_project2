import client from './client'

export const listDocuments = () =>
  client.get('/documents').then((r) => r.data.documents)

export const uploadDocument = (file) => {
  const fd = new FormData()
  fd.append('file', file)
  return client
    .post('/documents/upload', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
    .then((r) => r.data)
}

export const deleteDocument = (filename) =>
  client
    .delete(`/documents/${encodeURIComponent(filename)}`)
    .then((r) => r.data)
