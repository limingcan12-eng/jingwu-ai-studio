import assert from 'node:assert/strict'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { join } from 'node:path'
import { chromium } from '../data/browser-tools/node_modules/playwright-core/index.mjs'

const root = fileURLToPath(new URL('../', import.meta.url))
const base = 'http://127.0.0.1:5173/'
const review = join(root, 'data', 'verification', `browser-${Date.now()}`)
const layoutOnly = process.argv[2] === '--layout'
const source = process.argv[2] ?? join(root, 'data', 'verification', 'library-v4e5sxog', 'mug-source.png')
const edge = process.env.PROJECT2_EDGE ?? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
const run = Date.now().toString(36).slice(-5)
const name = `蓝色陶瓷杯 · 网页验收 ${run}`
const brokenName = `陶瓷杯 · 重试验收 ${run}`

await mkdir(review, { recursive: true })
const browser = await chromium.launch({ executablePath: edge, headless: true })
try {
  const context = await browser.newContext({ baseURL: base, viewport: { width: 1440, height: 950 }, acceptDownloads: true })
  const page = await context.newPage()
  const errors = []
  page.on('pageerror', error => errors.push(error.message))
  await page.goto(base)
  await page.getByRole('heading', { name: /值得好光线/ }).waitFor()
  await page.locator('.hero-photo img').evaluate(img => img.decode())
  await page.screenshot({ path: join(review, 'home.png'), fullPage: true })

  if (layoutOnly) {
    await checkLayouts(page)
    assert.deepEqual(errors, [])
    console.log('Final desktop and mobile layouts verified.')
    await browser.close()
    process.exit(0)
  }

  await page.getByRole('link', { name: '生成工作台', exact: true }).click()
  await page.getByRole('button', { name: /暖岩日光/ }).click()
  await page.getByRole('button', { name: /植物光影/ }).click()
  await page.getByRole('button', { name: /静物展厅/ }).click()
  await page.locator('#product-file').setInputFiles(source)
  await page.getByRole('textbox', { name: '商品名称' }).fill(name)
  await page.locator('input[name=category]').fill('家居器物')
  await page.locator('textarea[name=prompt]').fill('soft studio lighting, commercial ceramic mug photography')
  await page.screenshot({ path: join(review, 'studio.png'), fullPage: true })

  const batchResponse = page.waitForResponse(response => response.url().endsWith('/api/batches') && response.request().method() === 'POST')
  await page.getByRole('button', { name: '生成商品图' }).click()
  const created = await batchResponse
  assert.equal(created.status(), 202)
  const batch = await created.json()
  assert.equal(batch.total, 2)
  await page.getByText('已处理 2 / 2 张', { exact: true }).waitFor({ timeout: 300_000 })
  assert.equal(await page.locator('.output-meta .status-succeeded').count(), 2)
  await page.getByRole('link', { name: '查看任务详情' }).click()
  await page.getByRole('heading', { name: '批量任务' }).waitFor()
  await page.getByRole('button', { name: '尝试记录' }).first().click()
  await page.locator('.attempt-list .status-succeeded').first().waitFor()

  await page.getByRole('link', { name: '图片素材库' }).click()
  await page.getByRole('searchbox', { name: '搜索商品名称' }).fill(name)
  await page.getByRole('button', { name: '搜索' }).click()
  await page.getByRole('combobox', { name: '按分类筛选' }).selectOption('家居器物')
  await page.getByRole('combobox', { name: '按风格筛选' }).selectOption('botanical')
  const compare = page.getByRole('button', { name: `对比 ${name}` })
  await compare.waitFor()
  assert.equal(await page.locator('.asset-card').count(), 1)
  await compare.click()
  const modal = page.getByRole('dialog')
  await modal.getByRole('img', { name: '商品原图' }).evaluate(img => img.decode())
  await modal.getByRole('img', { name: 'AI 生成成片' }).evaluate(img => img.decode())
  const sourceReply = await page.request.get(`/api/batches/${batch.id}/source`)
  assert.deepEqual(await sourceReply.body(), await readFile(source))
  const [single] = await Promise.all([page.waitForEvent('download'), modal.getByRole('link', { name: '下载 PNG' }).click()])
  await single.saveAs(join(review, 'single.png'))
  await modal.getByRole('button', { name: '关闭对比' }).click()
  await page.getByRole('combobox', { name: '按风格筛选' }).selectOption('')
  const selection = page.getByRole('button', { name: `选择 ${name}` })
  await selection.nth(1).waitFor()
  await selection.nth(0).click()
  await selection.nth(1).click()
  const [zip] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: '批量下载（2）' }).click()])
  await zip.saveAs(join(review, 'batch.zip'))
  await page.getByRole('button', { name: '生成历史' }).click()
  await page.getByRole('combobox', { name: '按状态筛选' }).selectOption('succeeded')
  await page.locator('.history-list .status-succeeded').first().waitFor()

  await page.getByRole('link', { name: '质量与费用' }).click()
  await page.getByRole('heading', { name: '质量与费用' }).waitFor()
  await page.getByText('无 API 调用费', { exact: true }).waitFor()
  await page.locator('.inspection-row .quality-detail').first().waitFor()
  await page.getByRole('link', { name: '商业广告' }).click()
  await page.getByRole('heading', { name: '广告制作工作台' }).waitFor()

  const sourceBytes = await readFile(source)
  await page.goto(base + '#/studio')
  await page.locator('#product-file').setInputFiles({ name: 'damaged-fixture.png', mimeType: 'image/png', buffer: sourceBytes })
  await page.getByRole('textbox', { name: '商品名称' }).fill(brokenName)
  const uploadResponse = page.waitForResponse(response => response.url().endsWith('/api/uploads') && response.request().method() === 'POST')
  await page.route('**/api/batches', async route => {
    try {
      const { upload_id } = route.request().postDataJSON()
      await writeFile(join(root, 'data', 'studio', 'uploads', `${upload_id}.png`), sourceBytes.subarray(0, 33))
      await route.continue()
    } catch (error) {
      await route.abort()
      throw error
    }
  }, { times: 1 })
  await page.getByRole('button', { name: '生成商品图' }).click()
  const stored = await (await uploadResponse).json()
  await page.locator('.output-meta .status-failed').waitFor({ timeout: 120_000 })
  await page.getByRole('link', { name: '查看任务详情' }).click()
  await page.getByText(/失败原因/).waitFor()
  await writeFile(join(root, 'data', 'studio', 'uploads', `${stored.id}.png`), sourceBytes)
  await page.getByRole('button', { name: '重试', exact: true }).click()
  await page.locator('.task-row .status-succeeded').waitFor({ timeout: 180_000 })
  await page.getByRole('button', { name: '尝试记录' }).click()
  await page.locator('.attempt-list .status-failed').waitFor()
  await page.locator('.attempt-list .status-succeeded').waitFor()

  await checkLayouts(page)
  assert.deepEqual(errors, [])
  console.log('Browser verification passed. Batch:', batch.id)
} finally {
  await browser.close()
}

async function checkLayouts(page) {
  const routes = [
    ['', /值得好光线/], ['studio', '生成工作台'], ['tasks', '批量任务'],
    ['library', '图片素材库'], ['insights', '质量与费用'], ['ads', '广告制作工作台'],
  ]
  await page.setViewportSize({ width: 390, height: 844 })
  for (const [path, title] of routes) {
    await page.goto(base + '#/' + path)
    await page.getByRole('heading', { level: 1, name: title }).waitFor()
    if (path === 'library') await page.locator('.asset-card').first().waitFor()
    const fits = await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)
    assert.ok(fits, `Horizontal overflow on ${path || 'home'}`)
    if (!path || path === 'library') await page.screenshot({ path: join(review, `${path || 'home'}-mobile.png`), fullPage: true })
  }
}
