import assert from 'node:assert/strict'
import {writeFile,mkdir} from 'node:fs/promises'
import {chromium} from '../data/browser-tools/node_modules/playwright-core/index.mjs'
const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'})
const out='data/verification/ad-interaction'
await mkdir(out,{recursive:true})
try {
 const p=await browser.newPage({viewport:{width:1440,height:960}})
 p.setDefaultTimeout(45000)
 p.on('response',async r=>{if(r.url().includes('/preview/'))console.log(r.status(),r.request().postDataJSON()?.design_style,r.status()>=400 ? await r.text() : '')}); p.on('pageerror',console.log)
 const url='http://127.0.0.1:5173/#/ads'
 await p.goto(url)
 const img=p.getByAltText('当前草稿成品预览')
 await img.waitFor()
 await p.getByLabel('广告项目').selectOption('071c3fdc-97af-4103-a8ac-3bd9b3164bae')
 await p.locator('.chosen-media>div').nth(2).waitFor()
 await img.waitFor()
 async function refresh(action){
   const before=await img.getAttribute('src')
   await action()
   await p.waitForFunction(old=>{const el=document.querySelector('img.ad-proof');return el?.complete && el.naturalWidth>0 && el.src!==old},before)
 }
 const cards=p.locator('.media-choice')
 assert(await cards.count()>0)
 const options=await p.getByLabel('素材商品').locator('option').allTextContents()
 assert(!options.some(x=>/回归|验收|测试|验证/.test(x)))
 const zoom=p.locator('.zoom-media').first()
 for(const close of [()=>p.keyboard.press('Escape'),()=>p.getByLabel('关闭大图').click(),()=>p.mouse.click(4,4)]){
   await zoom.click();await p.getByRole('dialog').waitFor();await close();await p.getByRole('dialog').waitFor({state:'detached'})
 }
 const selected=p.locator('.chosen-media>div')
 await refresh(()=>selected.nth(1).dragTo(selected.first()))
 await refresh(()=>p.getByLabel('移除补充图2').click())

 const spare=p.locator('.media-choice[aria-pressed=false]:enabled').first()
 if(await spare.count())await refresh(()=>spare.click())
 await p.getByLabel('搜索素材').fill('coffee')
 assert((await cards.count())>0)
 await p.getByLabel('搜索素材').fill('')
 for(const title of ['暗场破框','冷蓝轨道','斜切构成','标准排版','按商品匹配']){
   const t=p.getByRole('button',{name:new RegExp(title)});await refresh(()=>t.click());assert.equal(await t.getAttribute('aria-pressed'),'true')
 }
 assert(!(await p.getByLabel(/巨型排版字/).isVisible()))
 await p.getByText('高级设置',{exact:true}).click()
 assert(await p.getByLabel(/巨型排版字/).isVisible())
 await p.getByText('高级设置',{exact:true}).click()
 const originalProduct=await p.getByLabel('素材商品').inputValue()
 await p.getByLabel('素材商品').selectOption(options.find(x=>x!==originalProduct))
 await p.getByRole('status').filter({hasText:'商品已切换'}).waitFor()
 assert.equal(await selected.count(),0)
 // Create a separate editable project so existing campaigns stay intact.
 const campaigns=await (await p.request.get(new URL('/api/ads',url).href)).json()
 const review=campaigns.items.find(row=>row.draft.headline==='静听日常' && row.draft.brand==='镜物 JINGWU STUDIO')
 await p.getByLabel('广告项目').selectOption(review?.id ?? '')
 await p.getByLabel('素材商品').selectOption(options.find(x=>x!==originalProduct))
 await p.getByLabel('素材商品').selectOption(originalProduct)
 await cards.first().click()
 await p.getByLabel('商品名称').fill(originalProduct)
 await p.getByLabel('品牌／发布方').fill('镜物 JINGWU STUDIO')
 await p.getByLabel(/^宣传语/).fill('静享片刻')
 await p.getByLabel(/^商品介绍/).fill('柔和色调与清晰轮廓。')
 await p.getByLabel('行动文案').fill('查看商品')
 await img.waitFor();await refresh(()=>p.locator('label').filter({hasText:/^主标题/}).locator('textarea').fill('静听晨光')); await refresh(()=>p.locator('label').filter({hasText:/^主标题/}).locator('textarea').fill('静听日常'))
 await refresh(()=>p.getByRole('button',{name:/暗场破框/}).click())
 await p.getByRole('button',{name:'保存项目'}).click()
 await p.getByText('已保存',{exact:true}).waitFor()
 const hash=await img.evaluate(async el=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await (await fetch(el.src)).arrayBuffer()))).join(','))
 await p.getByRole('button',{name:/导出 商业海报/}).click()
 const download=p.getByText('下载成品',{exact:true}).first();await download.waitFor()
 const file=await (await p.request.get(new URL(await download.getAttribute('href'),url).href)).body()
 assert.equal(Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',file))).join(','),hash)
 for(const format of ['detail','flyer','poster']) await refresh(()=>p.getByLabel('成品格式').selectOption(format))
 await p.getByText('基础视频工具',{exact:true}).click()
 await p.getByRole('button',{name:'选择视频导出'}).click()
 assert.equal(await p.getByLabel('成品格式').inputValue(),'video')
 await p.reload();await img.waitFor()
 assert.equal(await p.locator('label').filter({hasText:/^主标题/}).locator('textarea').inputValue(),'静听日常')
 await p.getByLabel('广告项目').selectOption('6a9310d9-6765-461e-be3f-181471b89012')
 await p.locator('.media-gallery').scrollIntoViewIfNeeded();await img.waitFor()
 await p.screenshot({path:out+'/materials.png'})
 await p.locator('.ad-designs').scrollIntoViewIfNeeded();await p.screenshot({path:out+'/templates.png'})
 await p.setViewportSize({width:390,height:844});assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 console.log('Interaction checks passed, exported PNG exactly matches the preview.')
} finally {await browser.close()}


