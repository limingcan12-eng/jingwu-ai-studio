export type Status = 'queued' | 'submitting' | 'submitted' | 'running' | 'succeeded' | 'failed' | 'uncertain'
export type Style = { id: string; prompt: string }
export type Quality = {
  integrity: string; width: number | null; height: number | null; resolution: string | null;
  sharpness: string | null; sharpness_score: number | null; hints: string[]
}
export type Attempt = {
  prompt_id: string; number: number; status: Status; error: string | null;
  generation_seconds: number | null
}
export type BatchItem = {
  id: string; prompt_id: string; status: Status; style: string; seed: number; attempt: number;
  image_url?: string; error: string | null; generation_seconds: number | null; queue_seconds: number | null
}
export type Batch = {
  id: string; product: string; category: string | null; created: number; items: BatchItem[];
  counts: Partial<Record<Status, number>>; settled: number; total: number; percent: number; done: boolean
  workflow?: string; shot?: string; provenance?: string; reference_count?: number
}
export type Asset = {
  image_id: string; batch_id: string; item_id: string; product: string; category: string | null;
  style: string; status: Status; seed: number; finished: number | null; enqueued: number;
  generation_seconds: number | null; queue_seconds: number | null; failure_reason: string | null;
  preview_url?: string; download_url?: string; quality_url?: string; quality?: Quality
  shot?: string | null; provenance?: string | null
}
export type Category = { category: string | null; batches: number; images: number }
export type Page<T> = { items: T[]; total: number }
export type Statistics = {
  total: number; counts: Partial<Record<Status, number>>; success_rate: number | null;
  generation_seconds: number | null; average_generation_seconds: number | null; queue_seconds: number | null;
  billing: {
    providers: { provider: string; mode: string; attempts: number; unpriced_attempts: number; api_cost_status: string }[];
    confirmed_totals_by_currency: Record<string, string>
  }
}

export const statusText: Record<Status, string> = {
  queued: '等待排队', submitting: '正在提交', submitted: '已进入队列',
  running: '正在生成', succeeded: '已完成', failed: '生成失败', uncertain: '等待核对',
}

export const stylesInfo: Record<string, { name: string; note: string; image: string }> = {
  travertine: { name: '暖岩日光', note: '暖调洞石 · 侧窗柔光', image: '/samples/travertine.png' },
  noir: { name: '炭黑棚拍', note: '深色布景 · 窄幅轮廓光', image: '/samples/noir.png' },
  botanical: { name: '植物光影', note: '灰绿底色 · 自然叶影', image: '/samples/botanical.png' },
  gallery: { name: '静物展厅', note: '暖白空间 · 漫射自然光', image: '/samples/gallery.png' },
}

const apiMessages: Record<string, string> = {
  'Only confirmed failures can be retried.': '仅可重试确认失败的任务。',
  'Upload not found.': '找不到上传的原图，请重新选择。',
  'Batch not found.': '找不到该批次。',
  'Image not found.': '找不到这张成片。',
  'Source image not found.': '原图文件已不可用。',
  'Selected images exceed the 256 MiB archive limit.': '所选图片超过 256 MiB，请减少选择。',
}

async function request(path: string, init?: RequestInit) {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch (error) {
    if (init?.signal?.aborted) throw error
    throw new Error('暂时无法连接工作室服务，请稍后重试。')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail: unknown = body?.detail
    if (typeof detail === 'string') throw new Error(apiMessages[detail] ?? detail)
    if (response.status === 409) throw new Error('所选任务或图片当前不可用，请刷新后重试。')
    if (response.status === 422) throw new Error('请检查填写内容和图片格式。')
    throw new Error(`请求未完成（${response.status}），请稍后重试。`)
  }
  return response
}

export async function read<T>(path: string, signal?: AbortSignal): Promise<T> {
  return (await request(path, { signal })).json()
}

export async function post<T>(path: string, body?: unknown): Promise<T> {
  return (await request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })).json()
}

export async function upload(file: File): Promise<{ id: string }> {
  return (await request('/api/uploads', {
    method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: file,
  })).json()
}

export async function downloadZip(ids: string[]) {
  const response = await request('/api/images/zip', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ image_ids: ids }),
  })
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = '镜物-商品图.zip'
  anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 30_000)
}
