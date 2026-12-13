import { ArrowRight, ArrowUpRight, Check, ChevronDown, Download, ImagePlus, Images, ScanLine, Sparkles, UploadCloud } from 'lucide-react'
import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { post, stylesInfo, upload, type Batch, type Style } from './api'
import { Empty, Loading, Notice, PageTitle, StatusMark, message, seconds, styleName, useResource } from './shared'
import { VisionPanel, type Brief, type VisionResult, type VisionStatus } from './vision'
import { AdvancedOptions, provenanceLabel, type EditStatus, type ExtraReference, type Shot, type View } from './advanced'

export function Studio() {
  const catalog = useResource<Style[]>('/api/styles')
  const vision = useResource<VisionStatus>('/api/vision/status')
  const edit = useResource<EditStatus>('/api/image-edit/status', 10_000)
  const [file, setFile] = useState<File | null>(null)
  const [uploadId, setUploadId] = useState<string | null>(null)
  const [preview, setPreview] = useState('')
  const [product, setProduct] = useState('')
  const [category, setCategory] = useState('')
  const [prompt, setPrompt] = useState('')
  const [negative, setNegative] = useState('')
  const [seed, setSeed] = useState('')
  const [workflow, setWorkflow] = useState('studio')
  const [shot, setShot] = useState<Shot>('hero')
  const [view, setView] = useState<View>('')
  const [references, setReferences] = useState<ExtraReference[]>([])
  const [allowPaid, setAllowPaid] = useState(false)
  const [floor, setFloor] = useState('')
  const [count, setCount] = useState(1)
  const [styles, setStyles] = useState(['travertine'])
  const [busy, setBusy] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [issue, setIssue] = useState('')
  const [analysis, setAnalysis] = useState<VisionResult | null>(null)
  const [analysisIssue, setAnalysisIssue] = useState('')
  const [analyzing, setAnalyzing] = useState(false)
  const selected = useRef<File | null>(null)
  const uploadInFlight = useRef<{ file: File; request: Promise<{ id: string }> } | null>(null)
  const automatic = useRef<File | null>(null)
  const lastBrief = useRef<Brief | null>(null)
  const [batchId, setBatchId] = useState(() => sessionStorage.getItem('jingwu-current-batch'))
  const chooser = useRef<HTMLInputElement>(null)
  const job = useResource<Batch>(batchId ? `/api/batches/${batchId}` : null, 2500)
  const supported = styles.filter(id => catalog.data?.some(style => style.id === id))
  const total = supported.length * count
  const cloud = workflow === 'qwen_edit'
  useEffect(() => {
    if (!file) { setPreview(''); return }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  function selectFile(next?: File) {
    if (!next) return
    if (!next.size || next.size > 12 * 1024 * 1024) {
      setIssue(!next.size ? '图片文件为空，请重新选择图片。' : '图片超过 12 MiB，请压缩后再试。')
      return
    }
    selected.current = next
    setFile(next)
    setView('')
    setReferences([])
    setAllowPaid(false)
    setUploadId(null)
    setIssue('')
    setAnalysis(null)
    setAnalysisIssue('')
    setAnalyzing(false)
  }

  const ensureUpload = useCallback(async (image: File) => {
    if (uploadInFlight.current?.file !== image) uploadInFlight.current = { file: image, request: upload(image) }
    const current = uploadInFlight.current
    try {
      return (await current.request).id
    } catch (error) {
      if (uploadInFlight.current === current) uploadInFlight.current = null
      throw error
    }
  }, [])

  const analyze = useCallback(async (image: File, paid: boolean, productHint: string, style?: string) => {
    setAnalyzing(true)
    setAnalysisIssue('')
    try {
      const id = await ensureUpload(image)
      if (selected.current !== image) return
      setUploadId(id)
      const result = await post<VisionResult>('/api/vision/analyze', {
        upload_id: id, allow_paid: paid, product_hint: productHint, style: style ?? null,
      })
      if (selected.current === image) {
        const previous = lastBrief.current
        lastBrief.current = result.brief
        setAnalysis(result)
        setProduct(value => !value || value === previous?.product ? result.brief.product : value)
        setCategory(value => !value || value === previous?.category ? result.brief.category : value)
        setPrompt(value => !value || value === previous?.positive_prompt ? result.brief.positive_prompt : value)
        setNegative(value => !value || value === previous?.negative_prompt ? result.brief.negative_prompt : value)
      }
    } catch (error) {
      if (selected.current === image) setAnalysisIssue(message(error))
    } finally {
      if (selected.current === image) setAnalyzing(false)
    }
  }, [ensureUpload])

  useEffect(() => {
    if (!file || !vision.data?.configured || vision.data.requires_paid_consent || automatic.current === file) return
    automatic.current = file
    void analyze(file, false, product, styles[0])
  }, [file, vision.data, analyze, product, styles])

  function applyBrief(brief: Brief) {
    lastBrief.current = brief
    setProduct(brief.product)
    setCategory(brief.category)
    setPrompt(brief.positive_prompt)
    setNegative(brief.negative_prompt)
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy) return
    if (!file || !product.trim() || total < 1 || total > 12 || !Number.isInteger(count)) {
      setIssue('请添加原图，填写商品名称，并将生成总数设为 1 至 12 张。')
      return
    }
    setIssue('')
    setBusy(true)
    try {
      const id = uploadId ?? await ensureUpload(file)
      setUploadId(id)
      const extras = cloud ? await Promise.all(references.map(async reference => ({
        upload_id: (await upload(reference.file)).id, view: reference.view || null,
      }))) : []
      const batch = await post<Batch>('/api/batches', {
        upload_id: id, product: product.trim(), category: category.trim() || null,
        styles: supported, count_per_style: count, prompt, negative_prompt: negative,
        seed: seed === '' ? null : Number(seed), workflow,
        source_floor: workflow === 'studio' && floor ? Number(floor) : null,
        shot: cloud ? shot : 'hero', reference_view: cloud ? view || null : null,
        additional_references: extras, allow_paid: cloud && allowPaid,
      })
      sessionStorage.setItem('jingwu-current-batch', batch.id)
      setBatchId(batch.id)
      if (cloud) { setAllowPaid(false); edit.refresh() }
    } catch (error) { setIssue(message(error)) } finally { setBusy(false) }
  }

  return <main id="main" className="inner-page">
    <PageTitle name="生成工作台" description="为同一件商品尝试不同布景，批量生成商业摄影图。" action={<a className="button button-outline" href="#/tasks">批量任务 <ArrowUpRight size={16} /></a>} />
    <div className="workspace">
      <form className="workspace-form" onSubmit={submit}>
        <fieldset disabled={busy}>
          <div className="form-section">
            <h2><ImagePlus size={19} />商品原图</h2>
            <input className="file-input" id="product-file" ref={chooser} type="file" tabIndex={-1} accept=".jpg,.jpeg,.png,.webp,image/png,image/jpeg,image/webp" onChange={event => selectFile(event.currentTarget.files?.[0])} aria-label="上传商品原图" />
            <button type="button" className={`upload-area ${dragging ? 'dragging' : ''} ${preview ? 'has-preview' : ''}`} onClick={() => chooser.current?.click()} onDragOver={event => { event.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={event => { event.preventDefault(); setDragging(false); selectFile(event.dataTransfer.files[0]) }}>
              {preview ? <><img src={preview} alt="已选择的商品原图" /><span>{file?.name}<small>点击更换原图</small></span></> : <><UploadCloud size={24} strokeWidth={1.5} /><span>点击选择或拖入商品原图<small>PNG / JPG / JPEG / WebP，最大 12 MiB</small></span></>}
            </button>
            <div className="two-fields"><label>商品名称<input name="product" required maxLength={120} value={product} onChange={event => setProduct(event.target.value)} placeholder="如：蓝色陶瓷杯" /></label><label>分类 <small>可选</small><input name="category" maxLength={80} value={category} onChange={event => setCategory(event.target.value)} placeholder="如：家居器物" /></label></div>
            <label>场景提示词 <small>可选</small><textarea name="prompt" maxLength={2000} rows={3} value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="描述背景、光线、材质或希望保留的商品细节" /></label>
          </div>
          <VisionPanel status={vision.data} file={!!file} result={analysis} pending={analyzing}
            error={analysisIssue || vision.error} apply={applyBrief}
            analyze={() => { if (file) void analyze(file, !!vision.data?.requires_paid_consent, product, styles[0]) }} />
          <div className="form-section">
            <h2><Sparkles size={18} />布景风格 <small>可多选</small></h2>
            <label>生成模型<select value={workflow} onChange={event => { setWorkflow(event.target.value); setAllowPaid(false) }}><option value="studio">SDXL · 保真棚拍</option><option value="legacy">SDXL · 原版背景重绘</option><option value="qwen_edit" disabled={!edit.data?.enabled}>千问图像编辑 · Qwen-Image-2.1-Pro</option></select></label>
            {cloud && <AdvancedOptions shot={shot} setShot={setShot} view={view} setView={setView} refs={references} setRefs={setReferences} category={[analysis?.brief.category, category, product].filter(Boolean).join(' ')} />}
            {catalog.pending && <Loading />}
            <Notice text={catalog.error} retry={catalog.refresh} />
            <div className="style-picker">{catalog.data?.map(({ id, prompt: description }) => {
              const visual = stylesInfo[id]
              const active = styles.includes(id)
              return <button key={id} type="button" className={`style-option ${active ? 'selected' : ''}`} aria-pressed={active} onClick={() => setStyles(current => active ? current.filter(value => value !== id) : [...current, id])}>
                {visual?.image && <img src={visual.image} alt="" />}<span><strong>{styleName(id)}</strong><small>{visual?.note ?? description}</small></span>{active && <Check size={15} className="selection-check" />}
              </button>
            })}</div>
            <div className="quantity"><label>每种风格张数<input aria-label="每种风格张数" type="number" min="1" max={Math.max(1, Math.floor(12 / (supported.length || 1)))} step="1" required value={count} onChange={event => setCount(event.currentTarget.valueAsNumber || 0)} /></label><span>预计 <strong>{total}</strong> 张 <small>每批最多 12 张</small></span></div>
            {cloud && <label><input type="checkbox" style={{ display: 'inline', width: 'auto', minHeight: 0 }} checked={allowPaid}
              onChange={event => setAllowPaid(event.target.checked)} /> 同意将参考图发送至 DashScope，本批预计上限 ¥{(total * Number(edit.data?.price_per_image_cny ?? 0)).toFixed(2)}
              <small> · 本轮还可生成 {edit.data?.remaining ?? 0} 张</small></label>}
            <details className="advanced"><summary>高级设置 <ChevronDown size={16} /></summary><label>负面提示词<textarea maxLength={2000} rows={2} value={negative} onChange={event => setNegative(event.target.value)} placeholder="希望避免出现的元素" /></label><label>固定种子<input type="number" min="0" max="4294967295" step="1" value={seed} onChange={event => setSeed(event.target.value)} placeholder="留空时自动生成" /></label>{workflow === 'studio' && <label>主体底边 <small>距原图顶部的百分比，用于去除原图倒影或阴影</small><input type="number" min="10" max="100" step="1" value={floor} onChange={event => setFloor(event.target.value)} placeholder="留空时使用自动抠图" /></label>}</details>
          </div>
        </fieldset>
        <Notice text={issue} />
        <button className="button button-gold submit-studio" type="submit" disabled={busy || !catalog.data?.length || (cloud && (!allowPaid || total > (edit.data?.remaining ?? 0)))}><Sparkles size={18} />{busy ? '正在提交批次…' : '生成商品图'}<ArrowRight size={18} /></button>
      </form>
      <section className="result-panel" aria-label="成片预览">
        <header><div><Images size={19} /><h2>成片预览</h2></div><span>{job.data?.workflow === 'qwen_edit' || (!job.data && cloud) ? '千问图像编辑' : '本地 SDXL'}</span></header>
        <Notice text={job.error} retry={job.refresh} />
        {job.pending && <Loading />}
        {!batchId && <Empty title="成片将在这里呈现" description="添加原图并选定布景，提交后可查看真实生成进度和结果。" />}
        {job.data && <>
          {job.data.provenance && <p className="footnote">{provenanceLabel(job.data.provenance)} · {job.data.reference_count} 张参考</p>}
          <div className="result-status"><div><strong>{job.data.product}</strong><small aria-live="polite">已处理 {job.data.settled} / {job.data.total} 张</small></div><b>{job.data.percent}%</b></div>
          <progress aria-label="生成进度" value={job.data.percent} max={100} />
          <div className="output-grid">{job.data.items.map(item => <article key={item.id}>
            {item.image_url ? <a href={item.image_url} target="_blank" rel="noreferrer"><img src={item.image_url} alt={`${styleName(item.style)}生成结果`} /></a> : <div className="output-placeholder"><ScanLine size={27} strokeWidth={1.2} /></div>}
            <div className="output-meta"><strong>{styleName(item.style)}</strong><StatusMark status={item.status} />{item.generation_seconds != null && <small>{seconds(item.generation_seconds)}</small>}{item.image_url && <a className="icon-button" aria-label="下载成片" href={`${item.image_url}/download`}><Download size={16} /></a>}</div>
          </article>)}</div>
          <a className="text-button panel-link" href={`#/tasks?batch=${job.data.id}`}>查看任务详情 <ArrowUpRight size={16} /></a>
        </>}
      </section>
    </div>
  </main>
}
