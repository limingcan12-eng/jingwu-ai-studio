import { AlertCircle, Aperture, ArrowUpRight, Images, LoaderCircle } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { read, statusText, stylesInfo, type Quality, type Status } from './api'

export function useResource<T>(path: string | null, interval = 0) {
  const [entry, setEntry] = useState<{ path: string; value?: T; error?: string }>()
  const [revision, setRevision] = useState(0)
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    let timer: number | undefined
    async function load() {
      try {
        const value = await read<T>(path!, controller.signal)
        if (!controller.signal.aborted) setEntry({ path: path!, value })
      } catch (error) {
        if (!controller.signal.aborted) setEntry(previous => ({
          path: path!, value: previous?.path === path ? previous?.value : undefined, error: message(error),
        }))
      }
      if (interval && !controller.signal.aborted) timer = window.setTimeout(load, interval)
    }
    void load()
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [path, interval, revision])
  const current = path && entry?.path === path ? entry : undefined
  return { data: current?.value, error: current?.error, pending: !!path && !current, refresh: () => setRevision(n => n + 1) }
}

export const message = (error: unknown) => error instanceof Error ? error.message : '操作未完成，请重试。'
export const styleName = (id: string) => stylesInfo[id]?.name ?? id
export const seconds = (value: number | null | undefined) => value == null ? '—' : `${value.toFixed(1)} 秒`
export const dateText = (value: number) => new Date(value * 1000).toLocaleString('zh-CN', { hour12: false })

export function Brand() {
  return <a className="brand" href="#/"><span className="brand-mark"><Aperture size={23} strokeWidth={1.65} /></span><span><b>镜物</b><small>JINGWU STUDIO</small></span></a>
}

export function PageTitle({ name, description, action }: { name: string; description: string; action?: ReactNode }) {
  return <header className="page-title"><div><h1>{name}</h1><p>{description}</p></div>{action}</header>
}

export function Notice({ text, retry }: { text?: string | null; retry?: () => void }) {
  return text ? <div className="notice" role="alert"><AlertCircle size={17} /><span>{text}</span>{retry && <button type="button" className="text-button" onClick={retry}>重新加载</button>}</div> : null
}

export function Loading() {
  return <div className="empty" role="status"><LoaderCircle className="spin" size={24} />正在加载</div>
}

export function Empty({ title, description, link }: { title: string; description?: string; link?: boolean }) {
  return <div className="empty"><Images size={28} strokeWidth={1.25} /><strong>{title}</strong>{description && <p>{description}</p>}{link && <a className="text-button" href="#/studio">进入生成工作台 <ArrowUpRight size={14} /></a>}</div>
}

export function StatusMark({ status }: { status: Status }) {
  return <span className={`status status-${status}`}><i />{statusText[status]}</span>
}

const hintNames: Record<string, string> = {
  'PNG is incomplete or has an invalid end marker.': 'PNG 文件不完整，或结束标记有误。',
  'PNG decoding or integrity verification failed.': 'PNG 解码或完整性验证失败。',
  'Archived image is missing or cannot be read.': '归档图片已丢失或无法读取。',
  'Short side is below 768 px.': '图片短边低于 768 像素。',
  'Review fine product details and edges at full size. Low texture can reduce this score.': '建议放大检查商品边缘与细节。低纹理画面也可能得到较低分数。',
}

export function QualityDetails({ quality }: { quality: Quality }) {
  return <div className="quality-detail">
    <div><span>完整性</span><b>{quality.integrity === 'passed' ? '通过' : '异常'}</b></div>
    <div><span>分辨率</span><b>{quality.width && quality.height ? `${quality.width} × ${quality.height}` : '—'}{quality.resolution === 'low_resolution' ? ' · 偏低' : ''}</b></div>
    <div><span>清晰度</span><b>{quality.sharpness === 'passed' ? '通过' : quality.sharpness === 'review' ? '待复核' : '—'}{quality.sharpness_score != null ? ` · ${quality.sharpness_score}` : ''}</b></div>
    {quality.hints.length > 0 && <ul className="quality-hints">{quality.hints.map(hint => <li key={hint}>{hintNames[hint] ?? hint}</li>)}</ul>}
  </div>
}
