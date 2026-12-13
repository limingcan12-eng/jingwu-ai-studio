import assert from 'node:assert/strict'
import {mkdir, readFile} from 'node:fs/promises'
import {chromium} from '../data/browser-tools/node_modules/playwright-core/index.mjs'

const root = 'http://127.0.0.1:5173'
const campaign = JSON.parse(await readFile('data/ad-visual-review/campaigns.json','utf8')).headphones
const original = JSON.parse(await readFile('data/advertising-case/campaign.json','utf8'))
const output = `data/verification/ad-final-${Date.now()}`
await mkdir(output,{recursive:true})
const browser = await chromium.launch({executablePath:process.env.PROJECT2_EDGE ??
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless:true})

try {
  const page = await browser.newPage({viewport:{width:390,height:844},acceptDownloads:true})
  const crashes = []
  page.on('pageerror', error=>crashes.push(error.message))
  await page.route('**/api/**', async route=>{
    const request = route.request()
    if (request.method()==='POST' && /\/api\/(vision\/analyze|ads\/plan|reviews)/.test(request.url())) {
      throw new Error('A paid path was unexpectedly requested')
    }
    if (request.method()==='POST' && request.url().endsWith('/api/batches') &&
        request.postDataJSON()?.workflow==='qwen_edit') throw new Error('Cloud generation was unexpectedly requested')
    return route.continue()
  })
  await page.goto(root+'/#/studio')
  const switcher = page.getByLabel('生成模型')
  await switcher.selectOption('qwen_edit')
  await page.getByLabel('生成类型').selectOption('section')
  await page.getByText('无对应视角或结构参考时', {exact:false}).waitFor()
  assert(await page.getByRole('button',{name:'生成商品图'}).isDisabled())
  await switcher.selectOption('studio')
  console.log('Advanced generation options, inference warning, and zero-budget submit guard.')

  await page.goto(root+'/#/library')
  const evaluation = page.getByRole('region',{name:'AI 成片评价'})
  await evaluation.getByText(/剩余 0 次评价/).waitFor()
  const reviews = await (await page.request.get(root+'/api/reviews')).json()
  assert(reviews.items.some(row=>row.status==='succeeded'&&row.report))
  if (reviews.recommended) assert(reviews.items.find(row=>row.prompt_id===reviews.recommended).provenance!=='ai_inferred')
  await evaluation.getByLabel('评价筛选').selectOption('attention')
  await evaluation.locator('.inspection-row').first().waitFor()
  await evaluation.getByText('查看评分依据和建议').first().click()
  console.log('Archived reviews, scoring details, filtering, and recommendation provenance.')

  await page.goto(root+'/#/ads')
  const chooser = page.getByLabel('广告项目')
  const format = page.getByLabel('成品格式')
  await chooser.selectOption(campaign)
  const edit = page.getByLabel('行动文案')
  const save = page.getByRole('button',{name:'保存并预览'})
  const before = await edit.inputValue()
  await edit.fill('查看商品视觉作品')
  await save.click()
  await page.getByText('已保存',{exact:true}).waitFor()
  await page.reload()
  await chooser.selectOption(campaign)
  assert.equal(await edit.inputValue(),'查看商品视觉作品')
  await edit.fill(before)
  await save.click()
  await page.getByText('已保存',{exact:true}).waitFor()
  for (const [kind,width,height] of [['poster',1600,2000],['detail',1600,2550],['flyer',2480,3508]]) {
    await format.selectOption(kind)
    await page.waitForFunction(([w,h])=>{
      const img=document.querySelector('img.ad-proof')
      return img?.naturalWidth===w&&img.naturalHeight===h
    },[width,height])
  }
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await page.setViewportSize({width:1440,height:1000})
  for (const [kind,file] of [['poster','poster.png'],['detail','detail.png'],['flyer','flyer.pdf'],['video','video.mp4']]) {
    if(kind==='video') await chooser.selectOption(original.id)
    await format.selectOption(kind)
    const accepted = page.waitForResponse(response=>response.request().method()==='POST' &&
      response.url().includes('/export/'+kind))
    await page.getByRole('button',{name:/导出/}).click()
    const response = await accepted
    assert.equal(response.status(),202)
    const id = (await response.json()).id
    const active = kind==='video' ? original.id : campaign
    const download = page.locator(`a[href="/api/ads/${active}/files/${id}"]`)
    await download.waitFor({timeout:90000})
    const saved = page.waitForEvent('download')
    await download.click()
    await (await saved).saveAs(`${output}/${file}`)
  }
  const player = page.locator('video')
  await player.evaluate(async v=>{v.muted=true;await v.play()})
  await page.waitForFunction(()=>document.querySelector('video').currentTime>.5)
  assert.deepEqual(crashes, [])
  console.log('Ad edits persisted, three previews and four actual exports downloaded; base video played.')
  console.log(output)
} finally {
  await browser.close()
}
