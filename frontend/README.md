# 镜物 JINGWU STUDIO

React、TypeScript 和 Vite 实现的中文商品摄影工作室。工作台、任务、素材库、质量与费用及平面广告工作台读取本地 FastAPI。

启动步骤见 [本地运行说明](../docs/local-run.md)。`src/api.ts` 定义接口及返回类型，`src/studio.tsx` 负责上传与成片预览，`src/tasks.tsx` 提供批量任务，`src/library.tsx` 提供素材、原图对比与统计，`src/style.css` 实现响应式布局。

## 首页样片

样片 PNG 来自已验收的本地 ComfyUI 与 SDXL 运行，首页和风格选择器使用这些展示素材。用户素材库由本地数据库提供。

| 文件 | ComfyUI 生成任务号 |
| --- | --- |
| `public/samples/noir.png` | `c7ab98db-6208-4d92-aef9-454ce7458ece` |
| `public/samples/travertine.png` | `8c218c77-7719-40d3-8798-3ac75893b467` |
| `public/samples/botanical.png` | `d83d257b-59d0-48f3-8f33-2c6d8d896dbb` |
| `public/samples/gallery.png` | `c4a48529-3c17-4ca4-9c60-ff35868580d0` |

## 浏览器验收

已有 Edge 时，可使用独立的 Playwright Core 验收环境，无需下载浏览器。启动网页后，给脚本传入一张 1024 × 1024 的 PNG 商品图。验收会创建明确命名的真实任务，截图和下载文件放入 `data/verification/browser-*/`。

```powershell
$env:npm_config_cache = Join-Path (Get-Location).Path 'data/npm-cache'
npm.cmd --prefix data/browser-tools install playwright-core --no-audit --no-fund
node.exe .code/verify_browser.mjs 'D:\path\to\product.png'
```
