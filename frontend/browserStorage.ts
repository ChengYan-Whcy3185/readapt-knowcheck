export const cloud = import.meta.env.MODE === 'vercel'
export const pdfLimit = cloud ? 4_000_000 : 10_000_000

let database: Promise<IDBDatabase> | undefined

function openDatabase() {
  if (!database) {
    database = new Promise<IDBDatabase>((resolve, reject) => {
      const request = indexedDB.open('readapt-cloud', 1)
      request.onupgradeneeded = () => {
        request.result.createObjectStore('archives')
        request.result.createObjectStore('originals')
      }
      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }
  return database
}

async function access<T>(
  storeName: 'archives' | 'originals',
  mode: IDBTransactionMode,
  operation: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const db = await openDatabase()
  return new Promise<T>((resolve, reject) => {
    const transaction = db.transaction(storeName, mode)
    const request = operation(transaction.objectStore(storeName))
    transaction.oncomplete = () => resolve(request.result)
    transaction.onabort = () => reject(transaction.error ?? request.error)
  })
}

export function saveArchive(uid: string, json: string) {
  return access('archives', 'readwrite', store => store.put(json, uid))
}

export async function readArchive(uid: string) {
  const json: string | undefined = await access('archives', 'readonly', store => store.get(uid))
  return json ? JSON.parse(json) : null
}

export async function saveOriginal(uid: string, file: File) {
  const id = crypto.randomUUID()
  await access('originals', 'readwrite', store => store.put(file, [uid, id]))
  return id
}

export async function renderOriginal(uid: string, id: string, page: number, signal: AbortSignal) {
  const file: File | undefined = await access('originals', 'readonly', store => store.get([uid, id]))
  if (!file) throw Error('本浏览器找不到 PDF 原件。')
  const response = await fetch('/api/pdf/page/' + page, {method: 'POST', body: file, signal})
  if (!response.ok) throw Error('原页加载失败。')
  return response.blob()
}

export async function clearArchive(uid: string) {
  const db = await openDatabase()
  await new Promise<void>((resolve, reject) => {
    const transaction = db.transaction(['archives', 'originals'], 'readwrite')
    transaction.oncomplete = () => resolve()
    transaction.onabort = () => reject(transaction.error)
    transaction.objectStore('archives').delete(uid)
    // Array keys beginning with uid are bounded by the next nested-array key.
    transaction.objectStore('originals').delete(IDBKeyRange.bound([uid], [uid, []]))
  })
}
