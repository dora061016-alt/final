import Image from 'next/image'
import { useEffect, useState } from 'react'

type Photo = { id: string; name: string; file: Blob }
type Journal = { placeId: number; note: string; photos: Photo[] }
const storeName = 'journals'
const maxPhotos = 8
const maxBytes = 10 * 1024 * 1024
const imageTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'image/heic', 'image/heif', 'image/avif']
const control = 'inline-flex min-h-11 items-center justify-center rounded-xl px-3 text-sm font-bold disabled:cursor-not-allowed disabled:bg-app-line disabled:text-app-muted'

// Only this browser can access these blobs. No API request is made.
function journalTransaction(placeId: number, change?: (current: Journal) => Journal) {
  return new Promise<Journal>((resolve, reject) => {
    const open = indexedDB.open('travel-place-journal', 1)
    open.onupgradeneeded = () => open.result.createObjectStore(storeName, { keyPath: 'placeId' })
    open.onerror = () => reject(open.error)
    open.onsuccess = () => {
      const db = open.result
      db.onversionchange = () => db.close()
      const tx = db.transaction(storeName, change ? 'readwrite' : 'readonly')
      const store = tx.objectStore(storeName)
      const read = store.get(placeId)
      let result: Journal
      let failure: unknown
      read.onsuccess = () => {
        const current = (read.result as Journal | undefined) ?? { placeId, note: '', photos: [] }
        try {
          result = change ? change(current) : current
          if (change) store.put(result)
        } catch (error) {
          failure = error
          tx.abort()
        }
      }
      tx.oncomplete = () => { db.close(); resolve(result) }
      tx.onabort = () => { db.close(); reject(failure ?? tx.error) }
    }
  })
}

function savedImageCanLoad(file: File) {
  return new Promise<void>((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const image = new window.Image()
    image.onload = () => { URL.revokeObjectURL(url); resolve() }
    image.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error(`無法開啟「${file.name}」，請試試 JPG 或 PNG。`))
    }
    image.src = url
  })
}

function JournalPhoto({ photo, index }: { photo: Photo; index: number }) {
  const [url, setUrl] = useState('')
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const preview = URL.createObjectURL(photo.file)
    setUrl(preview)
    return () => URL.revokeObjectURL(preview)
  }, [photo.file])
  return <div className="relative grid aspect-square place-items-center overflow-hidden rounded-xl bg-app-tint">
    {url && !failed ? <Image fill unoptimized sizes="140px" src={url} alt={`旅遊照片 ${index + 1}：${photo.name}`} className="object-cover" onError={() => setFailed(true)} />
      : <span className="p-2 text-center text-sm text-app-muted">{failed ? '無法顯示照片' : photo.name}</span>}
  </div>
}

export default function PlaceJournal({ placeId, placeName }: { placeId: number; placeName: string }) {
  const [journal, setJournal] = useState<Journal>()
  const [note, setNote] = useState('')
  const [pending, setPending] = useState(false)
  const [confirmPhoto, setConfirmPhoto] = useState<string>()
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [loadAttempt, setLoadAttempt] = useState(0)

  useEffect(() => {
    let active = true
    journalTransaction(placeId).then(entry => {
      if (!active) return
      setJournal(entry)
      setNote(entry.note)
    }).catch(() => {
      if (active) setError('無法讀取本機紀錄，請檢查瀏覽器的網站儲存設定後重試。')
    })
    return () => { active = false }
  }, [placeId, loadAttempt])

  async function save(change: () => Promise<Journal>, success: string) {
    setPending(true)
    setMessage('')
    setError('')
    try {
      setJournal(await change())
      setMessage(success)
    } catch (cause) {
      setError(cause instanceof DOMException
        ? '無法儲存變更。請檢查瀏覽器的儲存權限或可用空間後重試。'
        : cause instanceof Error ? cause.message : '無法儲存變更，請再試一次。')
    } finally {
      setPending(false)
    }
  }

  async function addPhotos(files: File[]) {
    if (!files.length || !journal) return
    await save(async () => {
      for (const file of files) {
        if (!imageTypes.includes(file.type)) throw new Error('請選擇支援的圖片格式，例如 JPG、PNG 或 WebP。')
        if (!file.size || file.size > maxBytes) throw new Error('每張照片必須小於或等於 10 MB。')
        await savedImageCanLoad(file)
      }
      const photos = files.map(file => ({ id: crypto.randomUUID(), name: file.name, file }))
      return journalTransaction(placeId, current => {
        if (current.photos.length + photos.length > maxPhotos) throw new Error(`每個景點最多可加入 ${maxPhotos} 張照片。`)
        return { ...current, photos: [...current.photos, ...photos] }
      })
    }, `已儲存 ${files.length} 張照片。`)
  }

  const photos = journal?.photos ?? []
  return <section aria-labelledby="journal-heading" className="min-w-0 space-y-4 rounded-app-card border border-app-line bg-app-surface p-4 shadow-app-card">
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="journal-heading" tabIndex={-1} className="font-display text-xl font-extrabold">我的旅遊紀錄</h2>
        <span className="rounded-full bg-app-tint px-2.5 py-1 text-xs font-bold text-app-action-dark">僅此瀏覽器</span>
      </div>
      <p className="mt-1 text-sm leading-relaxed text-app-muted">筆記與照片依景點儲存在此瀏覽器，不會上傳或跨裝置同步。清除網站資料後將無法取回。</p>
    </div>
    <form className="space-y-2" onSubmit={event => {
      event.preventDefault()
      if (!journal || pending || note === journal.note) return
      void save(() => journalTransaction(placeId, current => ({ ...current, note })), '筆記已儲存。')
    }}>
      <label htmlFor="place-note" className="text-sm font-bold">個人筆記</label>
      <textarea id="place-note" aria-label={`${placeName}的個人筆記`} value={note} maxLength={1500} rows={4} disabled={!journal || pending}
        onChange={event => { setNote(event.target.value); setMessage('') }} placeholder="記下想再訪的理由、推薦的餐點，或這趟旅程的小事。"
        className="block min-h-24 w-full resize-y rounded-xl border border-app-line bg-app-canvas px-3 py-2.5 text-sm placeholder:text-app-muted" />
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-sm text-app-muted">{note.length}／1500{journal && note !== journal.note ? ' · 尚未儲存' : ''}</span>
        <button type="submit" disabled={!journal || pending || note === journal.note} className={`${control} bg-app-action text-white hover:bg-app-action-hover`}>儲存筆記</button>
      </div>
    </form>
    <div className="space-y-2 border-t border-app-line pt-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-bold">我的照片 <span className="ml-1 text-app-muted">{photos.length}／{maxPhotos}</span></h3>
        <label className={`${control} relative focus-within:outline-2 focus-within:outline-offset-2 ${!journal || pending || photos.length >= maxPhotos ? 'bg-app-line text-app-muted' : 'cursor-pointer bg-app-tint text-app-action-dark'}`}>
          加入照片
          <input type="file" className="sr-only" aria-label="加入照片" accept={imageTypes.join(',')} multiple disabled={!journal || pending || photos.length >= maxPhotos}
            onChange={event => { const files = Array.from(event.currentTarget.files ?? []); event.currentTarget.value = ''; void addPhotos(files) }} />
        </label>
      </div>
      <p className="text-sm text-app-muted">可一次選多張，每張最多 10 MB。</p>
      {journal && !photos.length && <p className="rounded-xl bg-app-canvas p-3 text-sm text-app-muted">這個景點還沒有照片。</p>}
      {photos.length > 0 && <ul className="grid grid-cols-2 gap-2">
        {photos.map((photo, index) => <li key={photo.id} className="min-w-0 rounded-xl border border-app-line p-1">
          <JournalPhoto photo={photo} index={index} />
          {confirmPhoto === photo.id
            ? <div className="flex flex-wrap justify-center">
                <button type="button" autoFocus className={control} onClick={() => setConfirmPhoto(undefined)}>取消</button>
                <button type="button" className={`${control} text-app-action-dark`} disabled={pending} aria-label={`確認移除照片 ${index + 1}`} onClick={async () => {
                  await save(() => journalTransaction(placeId, current => ({ ...current, photos: current.photos.filter(item => item.id !== photo.id) })), '已移除照片。')
                  setConfirmPhoto(undefined)
                  document.getElementById('journal-heading')?.focus()
                }}>確認移除</button>
              </div>
            : <button type="button" className={`${control} w-full text-app-action-dark hover:bg-app-tint`} disabled={pending} aria-label={`移除照片 ${index + 1}`} onClick={() => setConfirmPhoto(photo.id)}>移除</button>}
        </li>)}
      </ul>}
    </div>
    <p role="status" className="text-sm font-bold text-app-action-dark">{pending ? '正在儲存…' : message}</p>
    {error && <p role="alert" className="rounded-lg bg-app-tint p-2 text-sm text-app-ink">{error}</p>}
    {!journal && error && <button type="button" className={`${control} bg-app-tint text-app-action-dark`} onClick={() => { setError(''); setLoadAttempt(attempt => attempt + 1) }}>重試讀取</button>}
  </section>
}
