import { ScanLine } from 'lucide-react'
import { Notice } from './shared'

export type VisionStatus = { configured: boolean; provider: string | null; model: string | null; requires_paid_consent: boolean }
export type Brief = {
  product: string; category: string; positive_prompt: string; negative_prompt: string;
  evidence: { appearance: string; colors: string[]; materials: string[]; details: string[]; uncertainties: string[] };
  shot: { angle: string; background: string; lighting: string; composition: string; props: string; detail_shot: string };
}
export type VisionResult = { provider: string; model: string; brief: Brief }

const shotFields = {
  angle: '拍摄角度', background: '背景', lighting: '灯光',
  composition: '构图', props: '道具', detail_shot: '材质特写',
} as const

export function VisionPanel({ status, result, pending, error, file, analyze, apply }: {
  status?: VisionStatus; result: VisionResult | null; pending: boolean; error?: string;
  file: boolean; analyze: () => void; apply: (brief: Brief) => void
}) {
  const brief = result?.brief
  return <div className="form-section">
    <h2><ScanLine size={19} />AI 商品分析与拍摄方案</h2>
    <p className="footnote">{status?.requires_paid_consent
      ? '点击后将发送所选原图给 DashScope，可能产生费用。'
      : status?.configured ? '选择原图后自动分析，可把方案应用到生成参数。'
        : '视觉模型暂未启用，可以手动填写生成参数。'}</p>
    {status?.configured && <button className="button button-outline button-small" type="button" disabled={!file || pending} onClick={analyze}>
      {pending ? '正在分析图片…' : status.requires_paid_consent ? '确认本次云端分析' : brief ? '重新分析' : '分析商品'}
    </button>}
    <Notice text={error} />
    {brief && <details className="advanced" open>
      <summary>{brief.product} · {brief.category}</summary>
      <p className="footnote">{brief.evidence.appearance}</p>
      <p className="footnote">颜色：{brief.evidence.colors.join('、') || '待确认'}　材质：{brief.evidence.materials.join('、') || '待确认'}</p>
      {!!brief.evidence.details.length && <p className="footnote">可见细节：{brief.evidence.details.join('；')}</p>}
      {!!brief.evidence.uncertainties.length && <p className="footnote">待确认：{brief.evidence.uncertainties.join('；')}</p>}
      {Object.entries(shotFields).map(([key, label]) => <p key={key} className="footnote"><b>{label}</b>　{brief.shot[key as keyof Brief['shot']]}</p>)}
      <label>方案正向提示词<textarea rows={2} readOnly value={brief.positive_prompt} /></label>
      <label>方案负向提示词<textarea rows={2} readOnly value={brief.negative_prompt} /></label>
      <button className="button button-gold button-small" type="button" onClick={() => apply(brief)}>应用到生成参数</button>
    </details>}
  </div>
}
