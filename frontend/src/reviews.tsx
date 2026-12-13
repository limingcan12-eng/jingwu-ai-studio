import { ScanLine } from 'lucide-react'
import { useState } from 'react'
import { post } from './api'
import { provenanceLabel } from './advanced'
import { Loading, Notice, message, seconds, useResource } from './shared'

const labels: Record<string, string> = {
  consistency: '商品一致性', completeness: '主体完整性', sharpness: '清晰度', composition: '构图',
  lighting: '光影', integration: '背景融合', commercial: '商业摄影质感',
}

type Review = {
  prompt_id: string; root_id: string; product: string; depth: number; status: string;
  score: number | null; passed: boolean | null; provenance: string | null; error: string | null;
  elapsed: number | null; generation_seconds: number | null; estimated_micros: number | null;
  image_url: string | null; report: { scores: Record<string, number>; reasons: string[]; suggestions: string[] } | null
  can_regenerate: boolean
  manual_review: boolean
}

type Reviews = { items: Review[]; recommended: string | null; remaining: number; estimated_micros: number }
const cost = (value: number | null) => value == null ? '待确认' : `约 ¥${(value / 1_000_000).toFixed(4)}`

export function ReviewPanel({ ids }: { ids: string[] }) {
  const reviews = useResource<Reviews>('/api/reviews', 3000)
  const [paid, setPaid] = useState(false)
  const [auto, setAuto] = useState(false)
  const [busy, setBusy] = useState(false)
  const [issue, setIssue] = useState('')
  const [filter, setFilter] = useState('all')
  const all = reviews.data?.items ?? []
  const added = ids.filter(id => !all.some(row => row.prompt_id === id)).length
  const eligible = all.filter(row => filter === 'all' || (filter === 'passed' && row.passed && !row.manual_review) ||
    (filter === 'attention' && (row.passed === false || row.manual_review || row.status === 'failed')) ||
    (filter === 'recommended' && row.prompt_id === reviews.data?.recommended))

  async function submit(imageId?: string) {
    setBusy(true)
    setIssue('')
    try {
      if (imageId) await post(`/api/reviews/${imageId}/regenerate`, { allow_paid: paid })
      else await post('/api/reviews', { image_ids: ids, allow_paid: paid, auto_regenerate: auto })
      setPaid(false)
      reviews.refresh()
    } catch (error) { setIssue(message(error)) } finally { setBusy(false) }
  }

  return <section className="inspection" aria-label="AI 成片评价">
    <h2><ScanLine size={20} /> AI 成片评价</h2>
    <p className="footnote">在「全部成片」勾选图片后可批量评价。结果按评分降序排列，AI 推测图不参与真实商品成片推荐。</p>
    {reviews.pending && <Loading />}
    <Notice text={issue || reviews.error} retry={issue ? undefined : reviews.refresh} />
    {reviews.data && <>
      <p className="footnote">剩余 {reviews.data.remaining} 次评价 · 按用量估算 {cost(reviews.data.estimated_micros)}，以百炼账单为准</p>
      {(added > 0 || all.some(row => row.can_regenerate)) && reviews.data.remaining > 0 && <>
        <label><input type="checkbox" style={{display:'inline',width:'auto',minHeight:0}} checked={paid} onChange={e => setPaid(e.target.checked)} /> 同意将所选成片与原图发送至 DashScope，可能计费</label>
      </>}
      {added > 0 && reviews.data.remaining > 0 && <>
        <label><input type="checkbox" style={{display:'inline',width:'auto',minHeight:0}} checked={auto} onChange={e => setAuto(e.target.checked)} /> 不合格的本地 SDXL 成片自动优化提示词并重生成，最多两次，复评占用本轮额度</label>
        <button className="button button-outline button-small" type="button" disabled={!paid || busy || added > reviews.data.remaining}
          onClick={() => void submit()}>评价所选 {added} 张</button>
      </>}
      <div className="filter-bar"><label>评价筛选<select value={filter} onChange={e => setFilter(e.target.value)}>
        <option value="all">全部评分</option><option value="passed">合格</option><option value="attention">需改进或失败</option><option value="recommended">推荐成片</option>
      </select></label></div>
      {eligible.map(row => <article className="inspection-row" key={row.prompt_id}>
        {row.image_url ? <a href={row.image_url} target="_blank" rel="noreferrer"><img src={row.image_url} alt={row.product} loading="lazy" /></a> : <span />}
        <div><b>{row.product}</b><small>{row.score == null ? ({ queued:'待评价', waiting:'等待重生成', running:'正在评价', failed:'未确认结果' }[row.status] ?? row.status) : `${row.score} 分 · ${row.manual_review ? '待人工复核' : row.passed ? '合格' : '需改进'}`}</small>
          {reviews.data?.recommended === row.prompt_id && <small>推荐成片</small>}
          <small>{provenanceLabel(row.provenance)}{row.depth > 0 ? ` · 第 ${row.depth} 次重生成` : ''}</small>
          <small>生成 {seconds(row.generation_seconds)} · 评价 {seconds(row.elapsed)} · 评价费用 {cost(row.estimated_micros)}</small></div>
        {row.report ? <details className="advanced"><summary>查看评分依据和建议</summary>
          <p className="footnote">{Object.entries(row.report.scores).map(([key, value]) => `${labels[key]} ${value}`).join(' · ')}</p>
          <p className="footnote">失败原因：{row.report.reasons.join('；') || '未记录明显缺陷'}</p>
          <p className="footnote">优化建议：{row.report.suggestions.join('；') || '暂无'}</p>
          {row.can_regenerate && <button type="button" className="button button-outline button-small"
            disabled={busy || !paid || !reviews.data?.remaining} onClick={() => void submit(row.prompt_id)}>优化提示词并重生成</button>}
        </details> : row.error && <p className="task-error">{row.error}</p>}
      </article>)}
    </>}
  </section>
}
