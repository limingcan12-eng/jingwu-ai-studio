import { ArrowDownToLine, ArrowLeft, ArrowRight, ArrowUpRight, Check, Clock3, Download, ImageOff, Layers3, Search, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { downloadZip, statusText, type Asset, type Category, type Page, type Quality, type Statistics, type Style } from './api'
import { dateText, Empty, Loading, message, Notice, PageTitle, QualityDetails, seconds, StatusMark, styleName, useResource } from './shared'
import { provenanceLabel, shotLabels, type Shot } from './advanced'
import { ReviewPanel } from './reviews'

const PAGE_SIZE = 12
const allCategories = '*'

function queryFor(product: string, category: string, style: string) {
  const query = new URLSearchParams()
  if (product.trim()) query.set('product', product.trim())
  if (category !== allCategories) query.set('category', category)
  if (style) query.set('style', style)
  return query
}

function Selects({ category, style, setCategory, setStyle }: {
  category: string; style: string; setCategory: (value: string) => void; setStyle: (value: string) => void
}) {
  const categories = useResource<Category[]>('/api/categories')
  const styles = useResource<Style[]>('/api/styles')
  return <>
    <select aria-label="按分类筛选" value={category} onChange={event => setCategory(event.target.value)}><option value={allCategories}>全部分类</option>{categories.data?.map(row => <option value={row.category ?? ''} key={row.category ?? ''}>{row.category ?? '未分类'}</option>)}</select>
    <select aria-label="按风格筛选" value={style} onChange={event => setStyle(event.target.value)}><option value="">全部风格</option>{styles.data?.map(({ id }) => <option key={id} value={id}>{styleName(id)}</option>)}</select>
    <Notice text={categories.error || styles.error} retry={() => { categories.refresh(); styles.refresh() }} />
  </>
}

function CompareDialog({ asset, close }: { asset: Asset; close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [missing, setMissing] = useState(false)
  const report = useResource<Quality>(asset.quality_url ?? null)
  useEffect(() => {
    dialog.current?.showModal()
  }, [])
  return <dialog className="compare-dialog" ref={dialog} onClose={close} onClick={event => { if (event.target === event.currentTarget) close() }}>
    <section aria-label="成片和原图对比"><header><div><h2>{asset.product}</h2><p>{asset.category ?? '未分类'} · {styleName(asset.style)} {asset.shot && `· ${shotLabels[asset.shot as Shot]} · ${provenanceLabel(asset.provenance)}`}</p></div><button className="icon-button" aria-label="关闭对比" onClick={close}><X size={21} /></button></header>
      <div className="compare-grid">
        <figure>{missing ? <div className="image-missing"><ImageOff size={25} />未找到原图</div> : <img src={`/api/batches/${asset.batch_id}/source`} alt="商品原图" onError={() => setMissing(true)} />}<figcaption>原始商品图</figcaption></figure>
        <figure>{asset.preview_url ? <img src={asset.preview_url} alt="AI 生成成片" /> : <div className="image-missing"><ImageOff size={25} />成片不可预览</div>}<figcaption>生成结果</figcaption></figure>
      </div>
      <footer><div><Notice text={report.error} retry={report.refresh} />{report.data && <QualityDetails quality={report.data} />}<p className="footnote">种子 {asset.seed} · 生成耗时 {seconds(asset.generation_seconds)}</p></div><div className="archive-actions">{asset.preview_url && asset.provenance !== 'ai_inferred' && <a className="button button-outline" href={`#/ads?asset=${asset.image_id}`}>用于制作广告</a>}{asset.download_url && <a className="button button-dark" href={asset.download_url}><Download size={16} />下载 PNG</a>}</div></footer>
    </section>
  </dialog>
}

export function Library() {
  const [mode, setMode] = useState<'images' | 'history'>('images')
  const [draft, setDraft] = useState('')
  const [product, setProduct] = useState('')
  const [category, setCategory] = useState(allCategories)
  const [style, setStyle] = useState('')
  const [status, setStatus] = useState('')
  const [offset, setOffset] = useState(0)
  const [choices, setChoices] = useState<string[]>([])
  const [active, setActive] = useState<Asset>()
  const [busy, setBusy] = useState(false)
  const [issue, setIssue] = useState('')
  const filters = queryFor(product, category, style)
  filters.set('limit', String(PAGE_SIZE)); filters.set('offset', String(offset))
  if (mode === 'history' && status) filters.set('status', status)
  const collection = useResource<Page<Asset>>(`/api/${mode}?${filters}`)

  function select(id: string) {
    if (choices.length >= 50 && !choices.includes(id)) {
      setIssue('每个 ZIP 最多可选 50 张图片。')
      return
    }
    setIssue('')
    setChoices(current => current.includes(id) ? current.filter(choice => choice !== id) : [...current, id])
  }

  async function archive() {
    if (!choices.length || busy) return
    setBusy(true); setIssue('')
    try { await downloadZip(choices) } catch (error) { setIssue(message(error)) } finally { setBusy(false) }
  }

  return <main id="main" className="inner-page">
    <PageTitle name="图片素材库" description="查看生成历史，对比原图和成片，选择图片下载。" action={<a className="button button-dark" href="#/studio">生成新图 <ArrowUpRight size={16} /></a>} />
    <div className="toolbar"><div className="tabs">
      <button type="button" aria-pressed={mode === 'images'} onClick={() => { setOffset(0); setMode('images') }}>全部成片</button>
      <button type="button" aria-pressed={mode === 'history'} onClick={() => { setOffset(0); setMode('history') }}>生成历史</button>
    </div><div className="archive-actions">{choices.length > 0 && <button className="text-button" onClick={() => setChoices([])}>清空选择</button>}<button className="button button-outline" disabled={!choices.length || busy} onClick={() => void archive()}><ArrowDownToLine size={16} />{busy ? '正在打包…' : `批量下载${choices.length ? `（${choices.length}）` : ''}`}</button></div></div>
    <form className="filter-bar" onSubmit={event => { event.preventDefault(); setOffset(0); setProduct(draft) }}>
      <div className="search-input"><Search size={17} /><input type="search" aria-label="搜索商品名称" placeholder="搜索商品名称" value={draft} onChange={event => { setDraft(event.target.value); if (!event.target.value) { setProduct(''); setOffset(0) } }} /><button className="text-button" type="submit">搜索</button></div>
      <Selects category={category} style={style} setCategory={value => { setCategory(value); setOffset(0) }} setStyle={value => { setStyle(value); setOffset(0) }} />
      {mode === 'history' && <select aria-label="按状态筛选" value={status} onChange={event => { setOffset(0); setStatus(event.target.value) }}><option value="">全部状态</option>{Object.entries(statusText).map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select>}
    </form>
    <Notice text={issue || collection.error} retry={issue ? undefined : collection.refresh} />
    {collection.pending && <Loading />}
    {collection.data?.total === 0 && <Empty title={mode === 'images' ? '没有符合条件的成片' : '没有符合条件的生成记录'} description="调整筛选条件，或去工作台生成新一批商品图。" link />}
    {mode === 'images' ? <div className="asset-grid">{collection.data?.items.map(asset => <article className="asset-card" key={asset.image_id}>
      <div className="asset-visual">
        <button type="button" onClick={() => setActive(asset)} aria-label={`对比 ${asset.product}`}>
          {asset.preview_url ? <img src={asset.preview_url} alt={asset.product} loading="lazy" /> : <span className="image-missing"><ImageOff />成片不可预览</span>}
          <span className="compare-label"><Layers3 size={14} />对比原图</span>
        </button>
        {asset.download_url && <button type="button" className="asset-select" aria-pressed={choices.includes(asset.image_id)} aria-label={`选择 ${asset.product}`} onClick={() => select(asset.image_id)}>{choices.includes(asset.image_id) && <Check size={15} />}</button>}
      </div>
      <div className="asset-caption"><div><strong>{asset.product}</strong><small>{asset.category ?? '未分类'} · {styleName(asset.style)}</small>{asset.provenance && <small>{provenanceLabel(asset.provenance)}</small>}</div>{asset.download_url && <a className="icon-button" aria-label={`下载 ${asset.product}`} href={asset.download_url}><Download size={17} /></a>}</div>
    </article>)}</div> : <div className="history-list">{collection.data?.items.map(asset => <article key={asset.image_id}>
      <div><strong>{asset.product}</strong><small>{asset.category ?? '未分类'} · {styleName(asset.style)} · {dateText(asset.enqueued)}</small></div>
      <StatusMark status={asset.status} /><span>{seconds(asset.generation_seconds)}</span>
      {asset.preview_url ? <button className="text-button" onClick={() => setActive(asset)}>对比原图 <ArrowUpRight size={14} /></button> : <a className="text-button" href={`#/tasks?batch=${asset.batch_id}`}>查看任务 <ArrowUpRight size={14} /></a>}
      {asset.failure_reason && <p className="task-error">{asset.failure_reason}</p>}
    </article>)}</div>}
    {!!collection.data?.total && <nav className="pagination" aria-label="素材分页"><span>共 {collection.data.total} 项</span><button className="icon-button" disabled={offset === 0} aria-label="上一页" onClick={() => setOffset(offset - PAGE_SIZE)}><ArrowLeft size={18} /></button><strong>{offset / PAGE_SIZE + 1}</strong><button className="icon-button" disabled={offset + PAGE_SIZE >= collection.data.total} aria-label="下一页" onClick={() => setOffset(offset + PAGE_SIZE)}><ArrowRight size={18} /></button></nav>}
    {active && <CompareDialog key={active.image_id} asset={active} close={() => setActive(undefined)} />}
    <ReviewPanel ids={choices} />
  </main>
}

export function Insights() {
  const [category, setCategory] = useState(allCategories)
  const [style, setStyle] = useState('')
  const [offset, setOffset] = useState(0)
  const filters = queryFor('', category, style)
  const stats = useResource<Statistics>(`/api/statistics?${filters}`)
  filters.set('limit', '8'); filters.set('offset', String(offset))
  const sample = useResource<Page<Asset>>(`/api/images?${filters}`)
  const data = stats.data
  return <main id="main" className="inner-page">
    <PageTitle name="质量与费用" description="按商品分类和布景查看成功率、耗时、清晰度与已确认的 API 费用。" />
    <div className="filter-bar"><Selects category={category} style={style} setCategory={value => { setCategory(value); setOffset(0) }} setStyle={value => { setStyle(value); setOffset(0) }} /><button className="button button-outline" type="button" onClick={() => { stats.refresh(); sample.refresh() }}>更新统计</button></div>
    <Notice text={stats.error} retry={stats.refresh} />
    {stats.pending && <Loading />}
    {data && <><div className="metrics">
      <article><span>生成成功率</span><strong>{data.success_rate == null ? '—' : `${(data.success_rate * 100).toFixed(1)}%`}</strong><small>成功 {data.counts.succeeded ?? 0} · 失败 {data.counts.failed ?? 0}</small></article>
      <article><span>平均生成耗时</span><strong>{seconds(data.average_generation_seconds)}</strong><small>累计生成 {seconds(data.generation_seconds)}</small></article>
      <article><span>当前子任务</span><strong>{data.total}</strong><small>累计排队 {seconds(data.queue_seconds)}</small></article>
    </div>
    <section className="cost-panel"><h2>实际 API 费用</h2><p>{Object.keys(data.billing.confirmed_totals_by_currency).length ? Object.entries(data.billing.confirmed_totals_by_currency).map(([currency, total]) => `${currency} ${total}`).join(' · ') : '暂无已确认的付费 API 金额'}</p>
      {data.billing.providers.map(provider => <div className="billing-row" key={provider.provider}><b>{provider.mode === 'local' ? '本地 ComfyUI' : provider.provider}</b><span>{provider.attempts} 次尝试</span><span>{provider.mode === 'local' ? '无 API 调用费' : provider.unpriced_attempts ? `${provider.unpriced_attempts} 次待确认` : '金额已确认'}</span></div>)}
    </section></>}
    <section className="inspection"><h2>成片质量记录</h2><Notice text={sample.error} retry={sample.refresh} />{sample.pending && <Loading />}
      {sample.data?.total === 0 && <Empty title="暂无质量记录" description="成功归档的成片会在这里显示质量检测结果。" />}
      {sample.data?.items.map(asset => <article className="inspection-row" key={asset.image_id}>
        {asset.preview_url ? <img src={asset.preview_url} alt="" loading="lazy" /> : <span className="inspection-placeholder"><ImageOff size={19} /></span>}
        <div><strong>{asset.product}</strong><small>{styleName(asset.style)} · 种子 {asset.seed}</small><small><Clock3 size={13} />{seconds(asset.generation_seconds)}</small></div>
        {asset.quality && <QualityDetails quality={asset.quality} />}
      </article>)}
      {!!sample.data?.total && <nav className="pagination" aria-label="质量分页"><span>共 {sample.data.total} 项</span><button className="icon-button" disabled={offset === 0} aria-label="上一页" onClick={() => setOffset(offset - 8)}><ArrowLeft size={18} /></button><strong>{offset / 8 + 1}</strong><button className="icon-button" disabled={offset + 8 >= sample.data.total} aria-label="下一页" onClick={() => setOffset(offset + 8)}><ArrowRight size={18} /></button></nav>}
    </section>
  </main>
}
