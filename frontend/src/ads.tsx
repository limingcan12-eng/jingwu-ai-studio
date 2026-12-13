import { Check, ZoomIn, X, Download, ImagePlus, LayoutTemplate, Save, Sparkles } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { post, type Asset, type Page } from './api'
import { message, Notice, PageTitle, styleName, useResource } from './shared'

type Draft = {
  product: string; brand: string; facts: string[]; confirmed: boolean; audience: string; scene: string;
  direction: string; headline: string; tagline: string; description: string; cta: string;
  captions: string[]; images: string[]; duration: number; music: boolean
  design_style?: Design; art_word?: string
}
type Campaign = { id: string; draft: Draft }
type Kind = 'poster' | 'detail' | 'flyer' | 'video'
type Export = { id: string; kind: Kind; status: string; error?: string }
type Design = 'auto' | 'portal' | 'orbit' | 'diagonal' | 'standard'
const labels: Record<Kind, string> = {poster:'商业海报 PNG',detail:'商品详情图 PNG',flyer:'A4 宣传单 PDF',video:'基础视频 MP4'}
const designs: {id: Design; title: string; description: string}[] = [
  {id:'auto',title:'按商品匹配',description:'根据主视觉分类和商品名称推荐'},
  {id:'portal',title:'暗场破框',description:'暖光透视框 · 数码与器物'},
  {id:'orbit',title:'冷蓝轨道',description:'环形轨迹 · 香氛和玻璃'},
  {id:'diagonal',title:'斜切构成',description:'综合色面 · 食品、包装与生活方式'},
  {id:'standard',title:'标准排版',description:'经典留白和完整照片'},
]
const fresh: Draft = {
  product:'', brand:'', facts:[], confirmed:false, audience:'', scene:'', direction:'',
  headline:'', tagline:'', description:'', cta:'', captions:['','',''], images:[], duration:20, music:true, design_style:'auto',
}

async function saveCampaign(id: string | null, draft: Draft): Promise<Campaign> {
  if (!id) return post('/api/ads', draft)
  const response = await fetch(`/api/ads/${id}`, {method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(draft)})
  if (!response.ok) {
    const detail = (await response.json()).detail
    throw new Error(typeof detail === 'string' ? detail : '请检查必填项目、文案字数以及商品事实。')
  }
  return response.json()
}

export function Ads({ asset }: { asset: string | null }) {
  const projects = useResource<{ items: Campaign[]; ai_remaining: number }>('/api/ads')
  const assets = useResource<Page<Asset>>('/api/images?limit=100')
  const [id,setId] = useState<string|null>(null)
  const [draft,setDraft] = useState<Draft>(() => ({ ...fresh, images: asset ? [asset] : [] }))
  const [mode,setMode] = useState<Kind>('poster')
  const [voice,setVoice] = useState<File|null>(null)
  const [productFilter,setProductFilter] = useState('')
  const [switched,setSwitched] = useState(false)
  const [zoom,setZoom] = useState<Asset|null>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(()=>{ if (zoom) dialog.current?.showModal() },[zoom])
  const [busy,setBusy] = useState(false)
  const [issue,setIssue] = useState('')
  const [proof,setProof] = useState('')
  const [proofIssue,setProofIssue] = useState('')
  const [proofLoading,setProofLoading] = useState(false)
  const [dirty,setDirty] = useState(true)
  const [started,setStarted] = useState(!!asset)
  const reports = useResource<Export[]>(id ? `/api/ads/${id}/exports` : null, 2500)
  const available = (assets.data?.items ?? []).filter(item => item.preview_url && item.provenance !== 'ai_inferred')
  const catalog = available.filter(row=>!/验收|回归|验证|测试|compatibility test/i.test(row.product))
  const products = Array.from(new Set(catalog.map(row=>row.product)))
  const chosen = draft.images.map(key=>available.find(row=>row.image_id===key))
  const currentProduct = productFilter || (products.includes(draft.product) ? draft.product : chosen.find(row=>row && products.includes(row.product))?.product) || products[0] || ''
  const roles = ['主视觉图','补充图1','补充图2']
  const designLabel = (chosen[0]?.category ?? '') + draft.product
  const matched = /耳机|数码|电子|headphone|camera|digital/i.test(designLabel) ? 'portal' : /香水|护肤|玻璃|化妆|perfume|fragrance|skincare|glass/i.test(designLabel) ? 'orbit' : 'diagonal'
  function reorder(from: number, to: number) {
    if (from<0 || to<0 || from===to) return
    const next = [...draft.images]
    next.splice(to,0,...next.splice(from,1))
    change('images',next)
  }
  const [mediaSearch,setMediaSearch] = useState('')

  useEffect(() => {
    setProof(''); setProofIssue(''); setProofLoading(false)
    if (!draft.images.length || mode === 'video') return
    const controller = new AbortController()
    let url = ''
    setProofLoading(true)
    async function preview() {
      try {
        const result = await fetch(`/api/ads/preview/${mode}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(draft),signal:controller.signal})
        if (!result.ok) {
          const detail = (await result.json().catch(()=>null))?.detail
          throw new Error(typeof detail === 'string' ? detail : '预览生成失败')
        }
        const image = await result.blob()
        if (!controller.signal.aborted) { url=URL.createObjectURL(image); setProof(url) }
      } catch (error) {
        if (!controller.signal.aborted) setProofIssue(message(error))
      } finally {
        if (!controller.signal.aborted) setProofLoading(false)
      }
    }
    const timer = window.setTimeout(preview,350)
    return () => { clearTimeout(timer); controller.abort(); if (url) URL.revokeObjectURL(url) }
  }, [draft, mode])

  useEffect(() => {
    const first = projects.data?.items[0]
    if (!started && first) {
      setStarted(true); setId(first.id); setDraft(first.draft); setDirty(false)
    }
  }, [projects.data, started])

  useEffect(() => {
    if (!asset) return
    setStarted(true); setId(null); setDraft({...fresh,images:[asset]}); setDirty(true)
  }, [asset])

  function change<K extends keyof Draft>(key: K, value: Draft[K]) {
    setStarted(true)
    setDraft(old => ({...old,[key]:value})); setDirty(true)
  }
  function load(key: string) {
    const project = projects.data?.items.find(item => item.id === key)
    setStarted(true); setId(project?.id ?? null); setDraft(project?.draft ?? fresh); setVoice(null)
    setIssue(''); setDirty(!project); setProductFilter(''); setSwitched(false)
  }
  async function operation(action: 'save' | 'plan' | 'export') {
    if (busy) return
    setIssue(''); setBusy(true)
    try {
      if (action === 'plan') {
        if (!window.confirm('将把商品和已确认事实文字发给千问，本次可能计费。继续策划？')) return
        const seed = {...draft, headline:draft.headline || '待策划', tagline:draft.tagline || '待策划',
          description:draft.description || '待策划', cta:draft.cta || '待策划', facts:draft.facts.map(x=>x.trim()).filter(Boolean)}
        const result = await post<{draft:Draft}>('/api/ads/plan',{draft:seed,allow_paid:true})
        setDraft(result.draft); setDirty(true); projects.refresh()
        return
      }
      const project = await saveCampaign(id,{...draft,facts:draft.facts.map(x=>x.trim()).filter(Boolean)})
      setId(project.id); setDirty(false); projects.refresh()
      if (action === 'export') {
        if (mode === 'video' && voice) {
          const response = await fetch(`/api/ads/${project.id}/narration`, {method:'PUT',body:voice})
          if (!response.ok) throw new Error('旁白上传失败，请检查文件大小。')
        }
        await post(`/api/ads/${project.id}/export/${mode}?include_narration=${mode === 'video' && !!voice}`)
        reports.refresh()
      }
    } catch (error) { setIssue(message(error)) } finally { setBusy(false) }
  }

  return <main className="inner-page" id="main">
    <PageTitle name="广告制作工作台" description="用同一份商品策划制作分层商业海报、详情图和印刷宣传单。" action={<a className="button button-outline" href="#/library">打开素材库</a>} />
    <div className="workspace ad-workspace">
      <div className="workspace-form">
        <fieldset disabled={busy}>
          <label>广告项目<select value={id ?? ''} onChange={e=>load(e.target.value)}><option value="">新建项目</option>
            {projects.data?.items.map(row=><option value={row.id} key={row.id}>{row.draft.product} · {row.draft.brand}</option>)}</select></label>
          <div className="form-section"><h2><ImagePlus size={18}/> 广告素材</h2>
            <div className="two-fields"><label>素材商品<select value={currentProduct} onChange={e=>{
              setProductFilter(e.target.value); setMediaSearch(''); setSwitched(true)
              setDraft({...draft,images:[],confirmed:false}); setStarted(true); setDirty(true)
            }}>{products.map(name=><option key={name}>{name}</option>)}</select></label>
            <label>搜索素材<input placeholder="商品名称或风格" value={mediaSearch} onChange={e=>setMediaSearch(e.target.value)}/></label></div>
            {switched && <p role="status" className="product-reminder">商品已切换，请更新商品信息、核实卖点并检查广告文案。</p>}
            <div className="media-gallery">{catalog.filter(row=>mediaSearch.trim()
              ? (row.product+styleName(row.style)).toLowerCase().includes(mediaSearch.trim().toLowerCase()) : row.product===currentProduct).map(row=>{
              const slot = draft.images.indexOf(row.image_id)
              return <article key={row.image_id}><button className="media-choice" aria-pressed={slot>=0}
                disabled={slot<0 && draft.images.length>=3 && row.product===currentProduct} onClick={()=>{
                  if(row.product!==currentProduct){setProductFilter(row.product); setMediaSearch(''); setSwitched(true); setStarted(true); setDirty(true); setDraft({...draft,images:[row.image_id],confirmed:false})}
                  else change('images',slot>=0 ? draft.images.filter(key=>key!==row.image_id) : [...draft.images,row.image_id])
                }}><img loading="lazy" src={row.preview_url} alt={row.product}/><span>{styleName(row.style)}</span>{slot>=0 && <b>✓ {roles[slot]}</b>}</button>
                <button className="zoom-media" aria-label={'放大 '+row.product} onClick={()=>setZoom(row)}><ZoomIn size={17}/></button></article>
            })}</div>
            <p className="footnote">已选 {draft.images.length}/3 · 拖动已选图片调整顺序</p>
            <div className="chosen-media">{chosen.map((row,i)=><div key={draft.images[i]} draggable
              onDragStart={e=>e.dataTransfer.setData('text/plain',draft.images[i])} onDragOver={e=>e.preventDefault()}
              onDrop={e=>{e.preventDefault();reorder(draft.images.indexOf(e.dataTransfer.getData('text/plain')),i)}}>
              {row && <img draggable={false} src={row.preview_url} alt=""/>}<strong>{roles[i]}</strong>
              {i>0 && <button onClick={()=>reorder(i,i-1)}>前移</button>}<button aria-label={'移除'+roles[i]} onClick={()=>change('images',draft.images.filter((_,n)=>n!==i))}>移除</button>
            </div>)}</div>
          </div>
          <div className="form-section"><h2><LayoutTemplate size={18}/> 视觉设计</h2>
            <div className="ad-designs" role="group" aria-label="视觉风格">{designs.map(item=>
              <button type="button" key={item.id} className={`style-option ${(draft.design_style ?? 'standard')===item.id?'selected':''}`}
                aria-pressed={(draft.design_style ?? 'standard')===item.id} onClick={()=>change('design_style',item.id)}>
                <img src={`/ad-templates/${item.id==='auto'?matched:item.id}.jpg`} alt="海报排版样张"/>{(draft.design_style ?? 'standard')===item.id && <b><Check size={13}/> 已选</b>}
                <span>{item.title}<small>{item.description}</small></span>
              </button>)}</div>
            <details><summary>高级设置</summary>
            {(draft.design_style ?? 'standard')!=='standard' && <label>巨型排版字 <small>可留空使用风格默认字</small>
              <input maxLength={18} value={draft.art_word ?? ''} onChange={e=>change('art_word',e.target.value)}/></label>}
            {draft.captions.map((caption,index)=><label key={index}>{['主视觉','补充图一','补充图二'][index]}画面说明
              <input maxLength={48} value={caption} onChange={e=>change('captions',draft.captions.map((text,slot)=>slot===index?e.target.value:text))}/></label>)}
          </details></div>
          <div className="form-section"><h2>商品与发布方</h2>
            <div className="two-fields"><label>商品名称<input value={draft.product} maxLength={60} onChange={e=>change('product',e.target.value)} /></label>
            <label>品牌／发布方<input value={draft.brand} maxLength={40} onChange={e=>change('brand',e.target.value)} /></label></div>
            <label>已核实功能、规格和卖点 <small>一行一条</small><textarea value={draft.facts.join('\n')} rows={3}
              onChange={e=>setDraft({...draft,facts:e.target.value.split('\n').slice(0,5),confirmed:false})} onBlur={()=>setDirty(true)} /></label>
            <label><input type="checkbox" className="ad-check" checked={draft.confirmed} onChange={e=>change('confirmed',e.target.checked)} /> 我已核实以上商品事实</label>
          </div>
          <div className="form-section"><h2><Sparkles size={18}/> 策划与文案</h2>
            <button className="button button-outline button-small" onClick={()=>void operation('plan')} disabled={!projects.data?.ai_remaining}>千问策划 · 剩余 {projects.data?.ai_remaining ?? 0} 次</button>
            {(['audience','scene','direction','headline','tagline','description','cta'] as const).map((key,index)=><label key={key}>
              {['目标人群','消费场景','营销方向','主标题','宣传语','商品介绍','行动文案'][index]}
              <textarea rows={key==='description' ? 3 : 1} value={draft[key]} onChange={e=>change(key,e.target.value)} />
            </label>)}
          </div>
          <details className="form-section"><summary>基础视频工具</summary><button className="button button-outline" onClick={()=>setMode('video')}>选择视频导出</button>
            <div className="two-fields"><label>视频时长<select value={draft.duration} onChange={e=>change('duration',Number(e.target.value))}>{[15,20,25,30].map(n=><option key={n} value={n}>{n} 秒</option>)}</select></label>
              <label><input className="ad-check" type="checkbox" checked={draft.music} onChange={e=>change('music',e.target.checked)}/> 原创氛围配乐</label></div>
            <label>旁白音轨 <small>可选，文件不超过 16 MiB</small><input type="file" accept="audio/*,.mp3,.wav,.m4a" onChange={e=>setVoice(e.target.files?.[0]??null)}/></label>
          </details>
        </fieldset>
        <Notice text={issue || projects.error || assets.error} />
        <button className="button button-dark" disabled={busy} onClick={()=>void operation('save')}><Save size={16}/> 保存项目</button>
      </div>
      <section className="result-panel ad-preview">
        <header><div><LayoutTemplate size={18}/><h2>成品预览</h2></div><span>{dirty?'有未保存修改':'已保存'}</span></header>
        <label>成品格式<select disabled={busy} value={mode} onChange={e=>setMode(e.target.value as Kind)}>
          <optgroup label="平面广告">{(['poster','detail','flyer'] as const).map(key=><option value={key} key={key}>{labels[key]}</option>)}</optgroup>
          {mode==='video' && <option value="video">{labels.video}</option>}</select></label>
        {!draft.images.length && <p className="footnote">选择主视觉图以查看成品预览。</p>}
        {mode!=='video' && proof && <a href={proof} target="_blank" rel="noreferrer"><img className="ad-proof" src={proof} alt="当前草稿成品预览" /></a>}
        {mode!=='video' && proofLoading && <p className="footnote" role="status">正在排版。新素材首次分离主体可能需要一些时间。</p>}
        {mode!=='video' && <Notice text={proofIssue} />}
        {mode==='video' && reports.data?.find(row=>row.kind==='video'&&row.status==='succeeded') && <video className="ad-proof" controls playsInline src={`/api/ads/${id}/files/${reports.data.find(row=>row.kind==='video'&&row.status==='succeeded')?.id}?inline=true`}/>}
        {(mode==='video' && !reports.data?.some(row=>row.kind==='video'&&row.status==='succeeded')) && <p className="footnote">视频导出完成后可在线播放。</p>}
        <button className="button button-gold" disabled={busy || (mode!=='video' && (!proof || proofLoading))} onClick={()=>void operation('export')}><Download size={16}/> 导出 {labels[mode]}</button>
        <div className="ad-exports">{reports.data?.map(row=><p key={row.id} className="footnote">{labels[row.kind]} · {row.status==='succeeded'
          ? <a className="text-button" href={`/api/ads/${id}/files/${row.id}`}>下载成品</a> : row.error ?? '正在导出'}</p>)}</div>
      </section>
    </div>
    {zoom && <dialog ref={dialog} aria-label="素材大图" className="media-dialog" onClose={()=>setZoom(null)} onClick={e=>{if(e.target===e.currentTarget) dialog.current?.close()}}>
      <section><button aria-label="关闭大图" onClick={()=>dialog.current?.close()}><X/></button><img src={zoom.preview_url} alt={zoom.product}/></section></dialog>}
  </main>
}
