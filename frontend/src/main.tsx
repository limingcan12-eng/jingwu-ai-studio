import { Aperture, ArrowDown, ArrowUpRight, Layers3, ScanLine, Sparkles } from 'lucide-react'
import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { stylesInfo } from './api'
import { Brand, useResource } from './shared'
import { Studio } from './studio'
import { Tasks } from './tasks'
import { Library, Insights } from './library'
import { Ads } from './ads'
import './style.css'

const navigation = [
  ['/', '首页'], ['/studio', '生成工作台'], ['/tasks', '批量任务'],
  ['/library', '图片素材库'], ['/insights', '质量与费用'], ['/ads', '商业广告'],
] as const

const featured = [
  { key: 'travertine', name: '洞石上的香氛', category: '香氛 · 暖岩日光' },
  { key: 'botanical', name: '植物光影中的咖啡', category: '食品 · 植物光影' },
  { key: 'gallery', name: '蓝色陶瓷静物', category: '器物 · 静物展厅' },
]

function Home() {
  return <main className="home" id="main">
    <section className="hero">
      <div className="hero-copy">
        <p className="eyebrow"><span />AI 商品摄影工作室</p>
        <h1>好商品，<br />值得<span>好光线。</span></h1>
        <p className="hero-description">上传一张商品原图，在不同布景与光线中批量出片。<br className="desktop-only" />用一间本地工作室管理从生成到交付的每一张图。</p>
        <div className="hero-actions"><a className="button button-gold" href="#/studio"><Sparkles size={18} />开始创作 <ArrowUpRight size={17} /></a><a className="hero-link" href="#works">浏览样片 <ArrowDown size={14} /></a></div>
      </div>
      <figure className="hero-photo">
        <img src={stylesInfo.noir.image} alt="真实生成样片，深色石台上的香水瓶" fetchPriority="high" />
        <figcaption><span>炭黑棚拍 · 香氛</span><span>SDXL 生成样片</span></figcaption>
      </figure>
    </section>
    <div className="home-inner">
      <div className="feature-strip">
        <a href="#/studio"><Aperture /><span><strong>布景与生成</strong><small>为商品选择多种光线和风格</small></span><ArrowUpRight size={16} /></a>
        <a href="#/tasks"><Layers3 /><span><strong>批次与交付</strong><small>跟踪生成进度，管理成片</small></span><ArrowUpRight size={16} /></a>
        <a href="#/insights"><ScanLine /><span><strong>质量与费用</strong><small>查看质量、耗时和实际计费</small></span><ArrowUpRight size={16} /></a>
      </div>
      <section className="portfolio" id="works">
        <header className="section-title"><div><p className="eyebrow">SELECTED WORK</p><h2>样片陈列</h2></div><a className="text-button" href="#/library">打开我的素材库 <ArrowUpRight size={16} /></a></header>
        <div className="portfolio-grid">{featured.map(sample => <figure key={sample.key}><a href={stylesInfo[sample.key].image} target="_blank" rel="noreferrer" aria-label={`查看原尺寸样片 · ${sample.name}`}><img src={stylesInfo[sample.key].image} alt={sample.name} loading="lazy" /><div className="asset-caption"><div><strong>{sample.name}</strong><small>{sample.category}</small></div><ArrowUpRight size={17} /></div></a></figure>)}</div>
        <p className="footnote">样片来自项目的真实 ComfyUI 与 SDXL 生成测试。</p>
      </section>
    </div>
  </main>
}

function routeFromHash() {
  const hash = window.location.hash.slice(1)
  return hash === 'works' ? '/' : hash.startsWith('/') ? hash : '/'
}

function App() {
  const [route, setRoute] = useState(routeFromHash)
  const path = route.split('?')[0]
  const params = new URLSearchParams(route.split('?')[1])
  const health = useResource<{ comfyui: 'connected' | 'unavailable' }>('/api/health', 15_000)
  useEffect(() => {
    function onHash() {
      setRoute(routeFromHash())
      if (window.location.hash === '#works') {
        window.requestAnimationFrame(() => document.getElementById('works')?.scrollIntoView({ behavior: 'smooth' }))
      } else window.scrollTo(0, 0)
    }
    window.addEventListener('hashchange', onHash)
    if (window.location.hash === '#works') onHash()
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  useEffect(() => {
    document.title = `${navigation.find(([href]) => href === path)?.[1] ?? '首页'} · 镜物 JINGWU STUDIO`
  }, [path])
  return <>
    <a className="skip" href="#main" onClick={event => { event.preventDefault(); document.getElementById('main')?.scrollIntoView() }}>跳到正文</a>
    <header className="topbar"><div className="nav-shell">
      <Brand />
      <nav aria-label="主导航">{navigation.map(([href, label]) => <a key={href} href={`#${href}`} aria-current={path === href ? 'page' : undefined}>{label}</a>)}</nav>
      <a className="button button-small button-dark nav-action" href="#/studio">开始创作 <ArrowUpRight size={15} /></a>
    </div></header>
    {path === '/studio' ? <Studio /> : path === '/tasks' ? <Tasks target={params.get('batch')} /> :
      path === '/library' ? <Library /> : path === '/insights' ? <Insights /> : path === '/ads' ? <Ads asset={params.get('asset')} /> : <Home />}
    <footer className="footer"><span>镜物 <span className="footer-divider">/</span> JINGWU STUDIO</span><span className={`connection ${health.data?.comfyui === 'connected' && !health.error ? 'online' : ''}`}><i />{health.pending ? '正在连接本地引擎' : health.error ? '工作室服务离线' : health.data?.comfyui === 'connected' ? '本地生成引擎在线' : '本地生成引擎离线'}</span></footer>
  </>
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
