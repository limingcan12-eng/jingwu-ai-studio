import { ImagePlus } from 'lucide-react'

export const shotLabels = {
  hero: '商业摄影大片', front: '正面', side: '侧面', rear: '背面',
  three_quarter: '45 度', top: '俯视', detail: '材质细节特写', section: '横切面／剖面', usage: '使用场景',
} as const
export type Shot = keyof typeof shotLabels
export type View = '' | Exclude<Shot, 'hero' | 'usage'>
export type ExtraReference = { file: File; view: View }
export type EditStatus = { enabled: boolean; model: string; remaining: number; price_per_image_cny: string }

const viewOptions = Object.entries(shotLabels).filter(([id]) => id !== 'hero' && id !== 'usage')

export function provenanceLabel(value?: string | null) {
  if (value === 'ai_inferred') return 'AI 推测图 · 未经实物核验'
  if (value === 'reference_guided') return '参考图驱动 · 待核对'
  if (value === 'ai_scene') return 'AI 场景创作'
  return ''
}

export function recommendedShots(category: string): Shot[] {
  if (/耳机|头戴|headphones?|earbuds?|音频/i.test(category)) return ['three_quarter', 'side', 'usage', 'detail']
  if (/苹果|水果|生鲜|果品|fruit|apple|citrus/i.test(category)) return ['section', 'detail', 'hero', 'top']
  return ['hero', 'three_quarter', 'detail']
}

export function AdvancedOptions({ shot, setShot, view, setView, refs, setRefs, category }: {
  shot: Shot; setShot: (shot: Shot) => void; view: View; setView: (view: View) => void;
  refs: ExtraReference[]; setRefs: (refs: ExtraReference[]) => void; category: string
}) {
  return <>
    <label>生成类型<select value={shot} onChange={event => setShot(event.target.value as Shot)}>
      {Object.entries(shotLabels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
    </select></label>
    <p className="footnote">按商品推荐 {recommendedShots(category).map(id =>
      <button type="button" className="text-button" key={id} onClick={() => setShot(id)}>{shotLabels[id]}　</button>)}</p>
    <label>原图实际视角<select value={view} onChange={event => setView(event.target.value as View)}>
      <option value="">未标记</option>
      {viewOptions.map(([id, label]) => <option key={id} value={id}>{label}</option>)}
    </select></label>
    <label><ImagePlus size={15} /> 补充参考图 <small>最多 3 张</small>
      <input type="file" multiple accept=".jpg,.jpeg,.png,.webp,image/png,image/jpeg,image/webp"
        onChange={event => {
          setRefs([...refs, ...Array.from(event.currentTarget.files ?? []).map(file => ({ file, view: '' as View }))].slice(0, 3))
          event.currentTarget.value = ''
        }} />
    </label>
    {refs.map((ref, index) => <div className="two-fields" key={`${ref.file.name}-${ref.file.lastModified}-${index}`}>
      <label>{ref.file.name}<select aria-label={`参考图 ${index + 1} 实际视角`} value={ref.view}
        onChange={event => setRefs(refs.map((item, slot) => slot === index ? { ...item, view: event.target.value as View } : item))}>
        <option value="">未标记</option>
        {viewOptions.map(([id, label]) => <option key={id} value={id}>{label}</option>)}
      </select></label>
      <button className="text-button" type="button" onClick={() => setRefs(refs.filter((_, slot) => slot !== index))}>移除</button>
    </div>)}
    {shot !== 'hero' && shot !== 'usage' && <p className="footnote">{[view, ...refs.map(ref => ref.view)].includes(shot)
      ? '已提供对应视角参考。成片仍须核对实际商品。'
      : '无对应视角或结构参考时，成片和下载图会标记为 AI 推测图。'}</p>}
  </>
}
