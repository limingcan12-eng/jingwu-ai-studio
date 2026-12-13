import { ArrowUpRight, ChevronDown, Clock3, RefreshCw, RotateCcw } from 'lucide-react'
import { useState } from 'react'
import { post, read, type Attempt, type Batch, type BatchItem } from './api'
import { dateText, Empty, Loading, message, Notice, PageTitle, seconds, StatusMark, styleName, useResource } from './shared'

export function Tasks({ target }: { target: string | null }) {
  const list = useResource<Batch[]>('/api/batches?limit=100', 3000)
  const targetBatch = useResource<Batch>(target ? `/api/batches/${target}` : null, 3000)
  const [expanded, setExpanded] = useState<string | null>()
  const [view, setView] = useState('all')
  const [busy, setBusy] = useState('')
  const [issue, setIssue] = useState('')
  const [attempts, setAttempts] = useState<Record<string, Attempt[]>>({})
  const batches = list.data ?? []
  const combined = targetBatch.data && !batches.some(batch => batch.id === targetBatch.data?.id) ? [targetBatch.data, ...batches] : batches
  const activeId = expanded === undefined ? target ?? combined[0]?.id : expanded
  const filtered = combined.filter(batch => view === 'all' || (view === 'active'
    ? !batch.done || !!batch.counts.uncertain : !!batch.counts.failed))
  const refresh = () => { list.refresh(); targetBatch.refresh() }

  async function retry(batch: Batch, item: BatchItem) {
    if (busy) return
    setBusy(item.id); setIssue('')
    try {
      await post(`/api/batches/${batch.id}/items/${item.id}/retry`)
      setAttempts(current => { const next = { ...current }; delete next[item.id]; return next })
      refresh()
    } catch (error) { setIssue(message(error)) } finally { setBusy('') }
  }

  async function showAttempts(batch: Batch, item: BatchItem) {
    setIssue('')
    try {
      const data = await read<Attempt[]>(`/api/batches/${batch.id}/items/${item.id}/attempts`)
      setAttempts(current => ({ ...current, [item.id]: data }))
    } catch (error) { setIssue(message(error)) }
  }

  return <main id="main" className="inner-page">
    <PageTitle name="批量任务" description="查看每一批生成进度、失败原因与重试记录。" action={<a className="button button-dark" href="#/studio">新建生成 <ArrowUpRight size={16} /></a>} />
    <div className="toolbar"><div className="tabs">{[['all', '全部任务'], ['active', '进行中'], ['failed', '有失败项']].map(([id, name]) => <button type="button" key={id} aria-pressed={view === id} onClick={() => setView(id)}>{name}</button>)}</div><button className="button button-outline button-small" onClick={refresh}><RefreshCw size={15} />刷新</button></div>
    <Notice text={issue || list.error || targetBatch.error} retry={issue ? undefined : refresh} />
    {list.pending && <Loading />}
    {list.data && filtered.length === 0 && <Empty title={view === 'all' ? '暂无生成批次' : '这个状态下暂无任务'} link={view === 'all'} />}
    <div className="batch-list">{filtered.map(batch => <article className="batch-card" key={batch.id}>
      <button type="button" className="batch-toggle" aria-expanded={batch.id === activeId} onClick={() => setExpanded(batch.id === activeId ? null : batch.id)}>
        <span className="batch-identity"><strong>{batch.product}</strong><small>{batch.category ?? '未分类'} · {dateText(batch.created)}</small></span>
        <span className="batch-progress"><progress value={batch.percent} max={100} aria-label={`${batch.product}进度`} /><small>{batch.settled} / {batch.total} 张 · {batch.percent}%</small></span>
        <StatusMark status={batch.counts.uncertain ? 'uncertain' : !batch.done ? 'running' : batch.counts.failed ? 'failed' : 'succeeded'} />
        <ChevronDown className="batch-chevron" size={17} />
      </button>
      {batch.id === activeId && <div className="batch-detail">{batch.items.map(item => <div key={item.id} className="task-item">
        <div className="task-row">
          {item.image_url && <img src={item.image_url} loading="lazy" alt={`${styleName(item.style)}成片`} />}
          <div className="task-label"><strong>{styleName(item.style)}</strong><small>种子 {item.seed} · 第 {item.attempt} 次</small></div>
          <StatusMark status={item.status} /><span className="task-time"><Clock3 size={14} />{seconds(item.generation_seconds)}</span>
          <button type="button" className="text-button" onClick={() => void showAttempts(batch, item)}>尝试记录</button>
          {item.status === 'failed' && (batch.workflow === 'qwen_edit'
            ? <a className="text-button" href="#/studio">新建并确认费用</a>
            : <button className="button button-outline button-small" disabled={!!busy} onClick={() => void retry(batch, item)}><RotateCcw size={14} />{busy === item.id ? '正在重试' : '重试'}</button>)}
        </div>
        {item.error && <p className="task-error">{item.status === 'uncertain' ? batch.workflow === 'qwen_edit' ? '云端结果待核对' : '任务等待与 ComfyUI 核对' : '失败原因'} · {item.error}</p>}
        {attempts[item.id] && <ul className="attempt-list">{attempts[item.id].map(attempt => <li key={attempt.prompt_id}><span>第 {attempt.number} 次</span><StatusMark status={attempt.status} /><span>{seconds(attempt.generation_seconds)}{attempt.error ? ` · ${attempt.error}` : ''}</span></li>)}</ul>}
      </div>)}</div>}
    </article>)}</div>
  </main>
}
