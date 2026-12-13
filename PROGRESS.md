# 项目进度

## 2026-12-13 · 用户最终验收通过，项目结项

本次工作限于文档、作品整理和本地打包。最终功能版本沿用上一条广告工作台交互记录。已整理 [项目与简历介绍](docs/portfolio/README.md)、[重新启动步骤](docs/local-run.md)、[公开候选范围](docs/release.md)。本机关联的截图、商品对照与广告成品见 [本地作品索引](data/portfolio-local.md)。本地归档位于 `data/final-handoff/`，含私有项目快照和独立的 GitHub 候选包。历史条目中的待验收事项已随本次用户验收关闭。

## 2026-12-13 · 广告工作台交互优化

广告素材与模板选择区已前移。支持商品筛选、搜索、三张图的角色标记、拖动或按钮排序、移除及大图查看。模板缩略图来自本地实际海报样张。高级排版与基础视频工具默认折叠。

新增本地草稿预览接口，复用导出渲染器。编辑会自动更新预览，保存仍执行原有商品事实校验。生产构建通过。Edge 实际操作覆盖素材选择与排序、三种关闭方式、五种模板、文案更新、三种平面预览、保存刷新、海报导出与移动宽度检查。下载海报与预览 PNG 的 SHA-256 一致。验收产生了两个名为「静听日常」的本地草稿案例。截图位于 `data/verification/ad-interaction/`，复验脚本为 `.code/verify_ad_interaction.mjs`。待用户体验验收。

## 2026-12-13 · 开发接续记录

**项目**为镜物 JINGWU STUDIO（项目 2），正式开发目录为 `D:\codex\项目2 图片与广告平台`。第六阶段平面设计已通过用户视觉验收，最终本地测试与收尾已完成，当前等待用户最终验收。源代码、工作流、文档、素材和测试记录均保存在项目目录内。项目根目录尚未初始化 Git，当前没有正式提交、推送或发布。

### 已完成功能与技术方案

- **商品图生成**使用 React、TypeScript、Vite 和 FastAPI。上传 JPG、JPEG、PNG、WebP 时按文件内容识别。ComfyUI 复用 SDXL 和 BiRefNet。保真棚拍先生成空布景，再合成源图主体、留白与接触阴影。原版背景重绘继续可选。
- **批量与归档**使用 SQLite 持久化批次、状态、进度、种子、耗时、失败原因和尝试记录。素材库支持分类、搜索、筛选、历史、原图对比、质量提示、单张 PNG 和批量 ZIP 下载。
- **可选云端**包括千问商品视觉分析和可编辑拍摄方案、图像编辑与多参考镜头、七维成片评价与候选推荐，以及文字广告策划。未验证视角和结构标记为「AI 推测图」。本地重生成链路最多两次，复评占用评价额度。已授权试验上限为图像编辑 6 张、评价 4 次、广告策划 1 次；追加云端测试需另获授权。
- **平面广告**用 Pillow 和本地透明主体实现暗场破框、冷蓝轨道、斜切构成及标准排版。支持商品推荐、可编辑巨型字体、分层遮挡、海报 PNG、详情图 PNG 和 A4 300 DPI PDF。前端保留标准旧项目的原有预览，广告文案只使用已核实商品事实。
- **基础视频**保留本地 FFmpeg 导出。电影级视频、视频生成 API、视频模型下载和 ¥9 试镜均已取消。早期 20 秒预演仅作历史样片。

### 主要文件与运行入口

| 用途 | 位置 |
| --- | --- |
| 需求、架构、启动 | [PROJECT_PLAN.md](PROJECT_PLAN.md)、[README.md](README.md)、[本地运行说明](docs/local-run.md) |
| 后端与数据库 | `backend/main.py`、`backend/store.py`、`backend/worker.py`；运行数据库为 `data/studio/jobs.sqlite3` |
| 图像工作流 | `workflows/product-background.sdxl.api.json`、`workflows/product-studio.api.json` |
| 云端与质量 | `backend/vision.py`、`backend/image_edit.py`、`backend/review.py`、`backend/library.py` |
| 平面广告 | `backend/ads.py`、`backend/ad_art.py`、`backend/ad_visual.py`、`frontend/src/ads.tsx`；三类商品验收成品在 `data/ad-visual-review/` |
| 交付素材与发布 | [精选作品集](docs/portfolio/README.md)、[本地作品索引](data/portfolio-local.md)、[发布前检查](docs/release.md)、[上次 Git 候选审计](data/verification/release-audit-s5xqtogf/git-candidates.json) |
| 最终测试入口 | `.code/verify_real.py`、`.code/verify_uploads.py`、`.code/verify_browser.mjs`、`.code/verify_cloud_offline.py`、`.code/verify_release_browser.mjs` |

从项目根目录运行 `npm.cmd --prefix frontend run build`，再运行 `pwsh.exe -NoProfile -ExecutionPolicy Bypass -File .code/start-studio.ps1`。沿用现有 Python 3.12 和 ComfyUI Portable。网页为 [5173](http://127.0.0.1:5173/)，项目 API 为 [8001](http://127.0.0.1:8001/docs)，ComfyUI 使用 8188，原 8000 独立保留。任务数据、原图、缓存和成品主要位于 D 盘的 `data/`，勿清空 SQLite 或覆盖已验收成品。

### 尚未解决的问题与下一步

1. **先等待最终验收。** 上一轮真实生成 10 张本地成片，完成批次恢复、下载和广告导出回归。本次仅保存接续记录，未重跑测试。收到验收反馈后，只处理确认的缺陷，做对应范围的回归。
2. **保留已知边界。** 最终测试未重新跑付费视觉、图像编辑或评价。当前账户权限、模型可用性与实际扣费以供应商为准。应用面向本机单用户，尚无公网鉴权。自动清晰度与 AI 评分需人工复核。
3. **最终验收后再处理发布。** 先确认仓库目标、可见性和许可证，再重新运行 `.code/audit_public.py`。上次检查通过的 71 个公开候选文件仅是当时的审计快照。运行数据、密钥、个人素材和大型模型留在本地。收到发布授权前保持当前本地交付状态。

## 2026-12-12 · 项目最终测试与收尾

完成本地最终验收测试，待用户确认交付。只修复缺陷并完善文档，保留现有页面设计和前六阶段已验收能力。未调用付费 API、下载模型或安装依赖。

| 测试范围 | 结果 |
| --- | --- |
| 本地 SDXL 和批量 | 共 10 张真实成片，涵盖保真棚拍、原版重绘、批量风格、JPEG 尾随数据和 WebP 误标。批次观测到 0%、50%、100%，API 中途重启后恢复原任务编号。损坏原图触发失败，修复后用原种子重试成功。 |
| 上传、素材和费用 | 验证实际格式、空文件、截断和格式伪装。原图对比、分类与筛选、质量提示、PNG 与 ZIP 实际下载均通过。ZIP 内容与接口图逐字节一致。独立统计用例为成功 2、失败 1，本地无 API 费。 |
| 云端功能与额度 | 使用已有真实千问图像编辑及评分记录验证展示，禁止联网的合约测试验证图片理解、授权门槛、多参考、推测来源、图像编辑 6 张、评价 4 次、广告策划 1 次和最多两次重生成。测试未新增评分或其他付费请求。 |
| 广告和页面交互 | Edge 在桌面和移动尺寸测试工作台、批量、素材库、评价筛选和广告。广告编辑刷新后仍保存，海报、详情、A4 PDF 和基础视频均实际导出、下载。视频为 20 秒 H.264/AAC。 |
| 发布准备 | 根 README、依赖清单、作品集与发布检查已补全。四张内置样片移除了工作流元数据，像素一致。Git 候选检查过滤密钥、环境文件、私有素材、数据库、依赖、模型与日志。 |

修复四类问题：无效额度配置按零处理并统一显示与接口限制；损坏成片在发送 AI 评价前被拦截；缺失的广告文件返回中文 404；损坏原图失败提示使用中文且不显示本机路径。最后一项以隔离的真实 ComfyUI 错误复验。旧错误记录仍留在非公开的 SQLite 中。

证据位于 `data/verification/` 的 `batch-ubigty3j`、`library-stelsrc_`、`uploads-2toxejcz`、`browser-1797089485931`、`cloud-offline-5uotobj6`、`ad-final-1797089985728`、`failure-message-b7o_x7c7`。可公开的[精选作品](docs/portfolio/README.md)独立归档。耳机与香水验收案例在[本地作品索引](data/portfolio-local.md)。已清理 44.41 MiB 可重建的旧分镜构建缓存，复核历史海报和视频哈希一致。保留现有原图、成片、数据库、部署缓存与测试证据。

已知局限见 [README](README.md) 和 [项目计划](PROJECT_PLAN.md)。电影级视频及相关模型和 API 已取消，原基础视频保留。当前目录未建立正式 Git 仓库，未提交、推送或发布。

## 2026-12-12 · 第六阶段，平面广告设计升级

开发范围收敛为商业海报、商品详情图和 A4 宣传单。电影级视频开发、视频模型下载、视频 API 和 ¥9 试镜已取消。原 FFmpeg 视频保留在广告工作台的基础工具中，第五阶段案例和历史导出可继续打开。

- [广告制作工作台](http://127.0.0.1:5173/#/ads) 增加按商品匹配、暗场破框、冷蓝轨道、斜切构成与标准排版，并支持自定义巨型字体文案。主视觉分离主体后重组前后景，详情图和宣传单分别安排商品说明、已确认卖点与补充成片。
- `backend/ad_art.py` 为分层构图，`backend/ad_visual.py` 为本地前景准备和印刷版式，`backend/ads.py` 共用预览、导出和素材来源校验，`frontend/src/ads.tsx` 接入工作台。优先复用已有透明图，必要时通过原 ComfyUI 节点提取主体并在项目 D 盘缓存。
- 用耳机、香水和咖啡包装各导出海报、详情图和 A4 宣传单，共九份成品，位于 `data/ad-visual-review/`。核对海报 1600 × 2000、详情图 1600 × 2550、A4 排版 2480 × 3508 及 PDF 页尺寸。PNG 预览与导出逐字节一致。验证脚本为 `.code/verify_ad_visual.py`。
- Vite 生产构建通过。Edge 验证 390 和 1440 像素视口、三种成品预览、风格选择及旧视频载入。旧耳机项目仍默认为标准排版，海报预览与第五阶段 PNG 逐字节一致。
- 沿用项目原服务和 [本地启动方式](docs/local-run.md)。本轮无付费调用，也无依赖安装或模型下载。等待平面设计验收，再进行项目最终测试和收尾。

## 2026-12-12 · 第六阶段，分层海报与本地分镜预演

- [耳机视觉验收页](data/cinema-review/review.html)并排展示三套海报，支持打开原图和按镜头跳转播放。[暗场破框](data/cinema-review/portal.png)、[冷蓝轨道](data/cinema-review/orbit.png)和[斜切构成](data/cinema-review/diagonal.png)均为 1440 × 1800 PNG，复用现有 ComfyUI 透明前景。
- [20 秒预演](data/cinema-review/animatic-20s.mp4)按「轮廓、细节、穿越、光场、回响」五段编排，含分层透视、前景轨迹、动态扫光、粒子及本地合成配乐。目标为本地 2.5D 分镜验收，导出为 936 × 1170、24 fps、H.264/AAC。
- `.code/cinema_art.py` 接收透明商品图、商品名、标题和字体主视觉词，同一套海报脚本已用现有蓝色陶瓷杯透明图实测导出三张。Remotion 构图与镜头时长使用 `.code/cinema_sequence.tsx` 和 [分镜数据](data/cinema-review/storyboard.json)，配乐由 `.code/cinema_sound.py` 按镜头时长生成。
- 本机 Edge 由 Remotion Renderer 直接启动时退出。实际交付采用已有 Remotion Player 逐帧定位、已有 Edge 捕获帧、FFmpeg 编码的本地替代链路，由 `.code/cinema_render.mjs` 调度。预演通过 FFprobe 检查及 FFmpeg 全片解码。渲染缓存置于 `data/cinema-review/temp/`。
- 此处记录范围调整前的本地设计验证。独立验收页及 20 秒预演保留作历史样片。电影级模式和首轮试镜后来取消，当前开发范围以上一节为准。

## 2026-12-12 · 智能商品视觉升级，第 5 阶段

「镜物 JINGWU STUDIO」[广告制作工作台](http://127.0.0.1:5173/#/ads)已上线，等待耳机案例验收。工作台可从素材库成片启动，支持保存多个项目、编辑用户核实的商品事实、AI 策划、广告文案与三镜字幕，并预览及导出商业海报、详情图、高清宣传单和视频。

- `backend/ads.py` 提供已确认事实校验、文字策划、项目编辑、旁白上传、异步导出和下载接口。新增 SQLite 表保存广告项目、导出状态及策划调用用量。推测角度和结构成片在前后端均被排除。用「续航 60 小时」实测未确认性能文案的 HTTP 422 拦截。
- `backend/ad_render.py` 复用 Pillow、系统中文字体和 FFmpeg，完成独立海报、详情图、A4 版式及本地视频剪辑。视频支持 15、20、25 和 30 秒，使用成片运镜、淡入淡出、字幕及原创合成配乐，可混入用户音轨。
- `frontend/src/ads.tsx` 新增广告工作台，`frontend/src/library.tsx` 新增素材库直达入口。TypeScript 与 Vite 生产构建通过。Edge 在 390 与 1440 像素视口核对了布局和预览，真实完成编辑保存、加载 20 秒视频、下载 MP4 和带入指定素材。
- `.code/verify_ads.py` 通过真实本地接口调用一次已获批的北京 `qwen3-vl-plus`。请求仅提交商品名称、发布方和已确认的「米白色外观」「头戴式造型」文字。用量为输入 202、输出 231 Token，未抵扣公开价估算 **¥0.002512**，实际扣费以百炼账单为准。当前策划次数已用完。海报、详情图、宣传单和视频全部本地导出，未安装新依赖或下载模型。 [百炼官方定价](https://help.aliyun.com/zh/model-studio/model-pricing)

| 交付与验证 | 结果 |
| --- | --- |
| [海报 PNG](data/advertising-case/poster.png) | 1600 × 2000。接口预览和下载文件逐字节一致。 |
| [详情图 PNG](data/advertising-case/product-detail.png) | 1600 × 2550。佩戴画面标明「AI 广告演绎」。 |
| [宣传单 PDF](data/advertising-case/flyer-a4.pdf) | A4，2480 × 3508 排版像素，300 DPI。 |
| [广告视频 MP4](data/advertising-case/commercial-20s.mp4) | 20 秒，1080 × 1920，H.264 与 AAC，含三镜、字幕、转场和配乐。15 秒旁白混音另用本地音轨验证通过。 |
| [策划原稿](data/advertising-case/plan.json)及[最终文案与分镜](data/advertising-case/campaign.json) | 保留模型返回和编辑结果。成品文案已按实际镜头复核，删除了画面未发生的动作描写。 |

日常运行沿用前端 5173、API 8001 和 ComfyUI 8188。用 `pwsh.exe -NoProfile -ExecutionPolicy Bypass -File .code/start-studio.ps1` 启动。复验步骤见 [本地运行说明](docs/local-run.md)。本阶段视频基于已有 AI 成片进行镜头编排，生成式视频模型的动态画面保留为需授权扩展。暂停后续工作，等待案例验收。

## 2026-12-12 · 智能商品视觉升级，第 4 阶段

七维 AI 评价、批量排序筛选和本地重生成已部署在 [图片素材库](http://127.0.0.1:5173/#/library)，进入用户验收。

- `backend/review.py` 对照原图、补充参考与归档成片，保存商品一致性、主体完整性、清晰度、构图、光影、背景融合及商业质感七项评分、缺陷、建议和费用用量。图片有推测来源或高分与严重缺陷文字冲突时，不进入推荐。
- `frontend/src/reviews.tsx` 提供批量评价、报告展开、合格筛选、人工复核、最佳推荐、生成及评价耗时和费用。批量选择也继续支持原下载操作。
- 使用四次已获批的北京千问调用，三次返回可用评分，一次返回格式未通过校验。三笔可取得用量的请求按公开价合计 **¥0.020995**，第四笔用量待确认，实际扣费由百炼账单为准。本轮额度已用满，后续请求受门槛限制。
- 真正提交了一次本地重生成：陶瓷杯原图评分 **53.5**，报告指出重复杯体和杯柄变形。应用提示词后用本地 SDXL 出图，复评 **86.0**。新样片轮廓改善，仍有插画材质与摄影器材入镜，归入人工复核。苹果推测横切面 **67.0**，保留原来源标签。
- 隔离数据库验证两次重生成上限：在剩余预算仍可用的情况下，同源任务到第二次后不会创建第三次。Edge 390 像素宽度通过评分排序、筛选、推测标识、人工复核及第五次请求拦截检查。生产构建与启动方式见 [本地运行说明](docs/local-run.md)。

等待用户验收后进入第五阶段商业广告制作。

## 2026-12-12 · 智能商品视觉升级，第 3 阶段

「千问图像编辑」已部署到 [生成工作台](http://127.0.0.1:5173/#/studio)。现有 SDXL 保真棚拍和原版背景重绘继续可选。首轮测试复用了北京 DashScope 工作空间中的 `qwen-image-2.1-pro`。模型查询未列出旧版 `qwen-image-edit-plus`。

- `backend/image_edit.py` 负责模型调用、镜头约束、下载、归档前的推测标识。`backend/main.py`、`backend/worker.py` 和 SQLite 接入原任务队列、素材库及费用记录。
- `frontend/src/advanced.tsx` 和 `frontend/src/studio.tsx` 提供模型、九种镜头、商品分类推荐、一张原图及最多三张补充参考、实际视角和费用确认。预览、下载与素材库复用原接口。
- 真实样片在 `data/advanced-review/`。已核对 [耳机 45 度](data/advanced-review/headphones-45.png)、[推测背面](data/advanced-review/headphones-rear.png)、[佩戴场景](data/advanced-review/headphones-worn-final.png) 和 [推测苹果横切面](data/advanced-review/apple-section.png)。佩戴场景从浏览器真实提交并下载。首个可取回的佩戴候选返回静物照，调整互相冲突的场景与棚拍措辞后，最终样片显示实际佩戴。背面样片仍偏斜，不能作为真正背视图使用。苹果原图来自 Amada44 的 [公共领域照片](https://commons.wikimedia.org/wiki/File:Apple-001.jpg)。
- 六次获批请求中五次取得成片，一次响应中断而待核对，未自动重发。四张成片入选上方样片。5 张确认出图按 ¥0.25/张估算 ¥1.25；若待核对的一张也计费，本轮公开单价上限 ¥1.50，实际扣费与免费额度以百炼账单为准。应用按提交尝试扣减试用预算，当前剩余 0。 [官方定价](https://help.aliyun.com/zh/model-studio/qwen-image-2-1-pro)
- 前端生产构建通过，Edge 390 像素宽度验证九种镜头、推荐、推测标识、费用确认门槛和 SDXL 切换。第七次云端提交被额度门槛拦截，已有 SDXL 保真棚拍用苹果完成真实回归。未新增模型、依赖或浏览器。启动方法见 [本地运行说明](docs/local-run.md)。

第三阶段完成后暂停，等待验收，再进入 AI 成片评估。

## 2026-12-12 · 智能商品视觉升级，第 2 阶段

多模态分析和拍摄方案已部署在 [生成工作台](http://127.0.0.1:5173/#/studio)，通过两次真实千问视觉请求及本地成片验收。按约定停在第二阶段，等待体验。

- `backend/vision.py` 提供 `GET /api/vision/status` 和 `POST /api/vision/analyze`，通过兼容接口提交图片，校验版本化商品识别、可见细节、待确认项、拍摄角度、背景、灯光、构图、道具、材质特写和正负提示词。
- `frontend/src/vision.tsx` 和 `frontend/src/studio.tsx` 接入方案展示和参数回填。用户可修改后提交，也可沿用手动输入。配置本地视觉时选择文件触发分析；云端分析必须由用户明确触发并确认。
- 复用北京 DashScope 工作空间及其已有密钥。通过只读模型限额查询确认 `qwen3-vl-plus` 可用，并将原生 `/api/v1` 基地址转换为兼容接口地址。密钥通过环境变量读取。
- TypeScript 和 Vite 生产构建通过。Edge 验证工作台显示云端确认按钮，选择原图本身不会请求云端。未确认的分析请求实测返回 HTTP 403。
- `.code/verify_vision.py` 用香水和带字咖啡包装完成两次联调，均从真实识别结果生成方案和提示词，再提交 SDXL 保真棚拍并取回 PNG。第二次测试核对了中文拍摄方案、尤加利绿布景和真实可见的 `ROASTED COFFEE` 标签。验收 JSON 位于 [香水记录](data/vision-verification.json) 和 [包装记录](data/vision-verification-packaging.json)。
- 两次真实请求共输入 2,720 Token，输出 927 Token，按北京 32K 以内公开单价估算未抵扣金额为 **¥0.01199**。符合条件的北京账号公开免费额度为 100 万 Token、90 天有效，账号余额及实际扣费以 [百炼控制台用量](https://help.aliyun.com/zh/model-studio/model-usage-statistics) 为准。价格依据见 [官方定价](https://help.aliyun.com/zh/model-studio/model-pricing)。
- 继续使用前端 5173、项目 API 8001 和原 ComfyUI 8188。本轮未安装依赖或下载模型。

## 2026-12-12 · 智能商品视觉升级，第 1 阶段

新增独立的「保真棚拍」模式。使用已有 SDXL 生成空场景，BiRefNet 提取商品前景，后端按商品轮廓排版并合成接触阴影。优先使用源图像素保留商品轮廓、标识和材质细节，横图、竖图和方图分别使用适合的画布。商品源图带有旧倒影或阴影时，可在高级设置指定主体底边。

- 新工作流为 `workflows/product-studio.api.json`，合成逻辑在 `backend/studio.py`，队列适配在 `backend/comfy.py` 和 `backend/worker.py`。
- `frontend/src/studio.tsx` 的「生成方式」默认保真棚拍，可以切回原版背景重绘。原有模板哈希一致，API 未指定工作流时仍走旧版，已提交包装图完成兼容性回归。
- 耳机、香水、带字咖啡包装已通过本机真实生成和下载，旧照与新照各用同一原图和种子。耳机为 1152 × 768，两张方图为 1024 × 1024。香水及包装使用了手动主体底边，分别为 88% 和 75%。
- [三组对照](data/studio-quality-review/comparison.jpg)为原图、原版、保真棚拍三列。单张成片和任务号在 `data/studio-quality-review/`。图像质量仍需要验收者判断，保真模式沿用可见商品纹理和高光，玻璃反射与复杂台面的位置仍可能需要调校。
- 服务保持在 [生成工作台](http://127.0.0.1:5173/#/studio)，复现说明见 [本地运行](docs/local-run.md)。本阶段未新增模型或依赖，未调用付费 API。

[正式计划](PROJECT_PLAN.md)已纳入多模态分析、智能拍摄策划、多角度、材质特写、食品横切面和商品剖面、使用场景、AI 质量筛选与重生成，以及商业广告交付。第一阶段交付后暂停，等待生成质量确认。

## 2026-12-12 · 第四阶段上传修复

旧上传接口按浏览器 MIME 选择校验方式。JPEG 分支要求结束标记恰好位于文件末尾，导致带尾随数据但可解码的 JPEG，以及误标为 JPEG 的 WebP，都返回 `Invalid JPEG markers`。两种情况均在旧接口上复现。原报错的耳机文件未保存在服务端，无法断定它属于哪种情况。

- `backend/uploads.py` 和 `backend/main.py` 改为根据实际内容识别 JPG、JPEG、PNG 和 WebP，并验证文件结构及像素解码。WebP、需要方向校正等兼容性转换统一输出为 PNG，损坏或截断文件会返回明确中文提示。
- `frontend/src/studio.tsx` 与 `frontend/src/api.ts` 开放四种文件扩展名，取消 MIME 格式预判，交由后端识别。样式文件和 ComfyUI 工作流保持原样。
- 已复验普通 JPEG、带尾随数据的 JPG、PNG、WebP 和 MIME 误标。截断的 JPEG、PNG、WebP 均被拒绝。带尾随数据的 JPEG 和误标 WebP 均经真实 ComfyUI 出图，返回 1024 × 1024 PNG。浏览器也选取了实际为 WebP 的 `actual-webp.jpg`，成功提交并显示成片。
- 前端已重新构建，8001 API 已重启。刷新 [生成工作台](http://127.0.0.1:5173/#/studio) 后重新选择原图即可复验。完整回归命令见 [本地运行说明](docs/local-run.md)，本轮未新增依赖。

## 2026-12-12 · 第四阶段

第四阶段交付「镜物 JINGWU STUDIO」中文前端。体验地址为 [本机网页](http://127.0.0.1:5173/)。网页使用暖白、炭黑及低饱和金色，并以真实 SDXL 样片展示商品摄影效果。

- `frontend/src/main.tsx` 实现首页、品牌导航和商业广告入口。`frontend/src/style.css` 实现桌面与移动端布局。`frontend/public/samples/` 中的四张真实成片可按 [样片来源](frontend/README.md) 核对。
- `frontend/src/studio.tsx` 实现原图上传、商品名、分类、提示词、多风格、张数、种子和进度预览。`frontend/src/tasks.tsx` 展示真实批次状态、进度、失败信息与重试尝试记录。
- `frontend/src/library.tsx` 接通分类、商品名及风格筛选、历史状态、原图与成片对比、单张及批量 ZIP 下载，并展示实际质量、耗时、成功率、本地运行和已确认费用。`backend/main.py` 新增批次原图读取接口以支持对比。
- 技术栈为 React、TypeScript、Vite、Lucide 图标、FastAPI、SQLite 和原 ComfyUI。前端依赖、npm 缓存和 Edge 验收工具均在项目 D 盘。原工作流模板哈希保持一致，未安装模型或浏览器。
- 启动入口为 `.code/start-studio.ps1`，使用前端 5173、FastAPI 8001、ComfyUI 8188。构建与复验命令见 [本地运行说明](docs/local-run.md) 和 [前端说明](frontend/README.md)。

| 验收项 | 结果 |
| --- | --- |
| 生产构建 | TypeScript 检查与 Vite 构建通过。 |
| 真实生成 | Edge 从工作台上传陶瓷杯测试原图，在同一批次生成植物光影、静物展厅两张照片，分别耗时 26.473 秒、24.928 秒，批次 ID 为 `82287d26-ba54-422c-83bd-6a9a60d0febd`。 |
| 素材与下载 | 在浏览器完成商品名称、分类、风格和历史状态筛选。原图接口与上传源文件逐字节一致，PNG 单张下载与 ZIP 中对应图片一致，ZIP 有两张有效 PNG。 |
| 状态与统计 | 浏览器显示质量和费用统计。受控损坏原图触发真实失败，前端显示失败原因。恢复该测试副本后点击重试，成功出图并保留失败及成功两次尝试。 |
| 响应式 | 使用现有 Edge 核对桌面首页及 390 像素宽的六个页面，没有页面级横向溢出。 |

第四阶段完成后暂停。等体验与视觉确认后，再进入商业广告策划、海报、分镜和视频的第五阶段。

## 2026-12-12 · 第三阶段

第三阶段「图片管理与质量统计」通过真实接口验收。新增素材列表、生成历史、自定义商品分类、风格及商品名称筛选、原图预览、单张下载及批量 ZIP 下载。

- `backend/library.py` 提供素材、历史、分类、质量报告、下载与统计接口。ZIP 写入项目 D 盘运行目录，发送完成后清理临时文件。
- `backend/quality.py` 使用现有 Pillow 与 NumPy 验证 PNG 完整性、分辨率与清晰度。损坏图显示明确提示并阻止下载。低分辨率和低清晰度图可下载作人工复核。
- `backend/store.py` 启动时自动为旧 SQLite 增加分类字段和质量记录。旧批次保留在未分类，旧图首次访问时补做质量检查。`backend/worker.py` 在归档时检测质量，保存种子、执行耗时及失败原因。历史接口展示最新尝试，既有尝试接口保留全部重试记录。
- `backend/main.py` 支持自定义商品和分类，运行时使用通用商品负面提示词。ComfyUI 原工作流和项目内模板的 SHA-256 一致。本阶段复用现有 Python 3.12、FastAPI、SQLite、NumPy、ComfyUI 自带 Pillow 和原模型，未安装依赖。
- 测试新增 `.code/library_smoke.py`。启动仍使用 8001 和 8188，接口、启动命令与复验步骤见 [本地运行说明](docs/local-run.md)。

| 验收项 | 结果 |
| --- | --- |
| 非香水真实出图 | 蓝色陶瓷杯 1024 × 1024，种子 319279，执行 33.234 秒。牛皮纸咖啡包装 1024 × 1024，种子 319281，执行 26.519 秒。原图为本地制作的测试素材，成图由 SDXL 实际生成。 |
| 素材与下载 | 分类、风格、商品名称、分页及失败筛选均通过。预览、单张附件与 ZIP 内图片逐字节一致，重复选择自动去重。 |
| 质量提示 | 两张生成图通过完整性及分辨率检查。破坏 PNG 后质量接口提示错误，ZIP 返回 HTTP 409。256 × 256 的纯色测试图同时触发低分辨率与清晰度提示，恢复原图后报告正常。 |
| 失败与成功率 | 实际提交损坏原图，ComfyUI 失败原因在历史中可查。隔离批次共成功 2 张、失败 1 张，成功率 66.7%。 |
| 费用与旧数据 | 真实运行全为本地 ComfyUI，未产生 API 账单。用隔离测试账目核对未来确认金额按币种精确汇总，并验证旧 SQLite 迁移可重复运行。 |
| 前两阶段回归 | 重新用原香水测试素材运行真实批量验收。两种风格出图均成功，进度为 0%、50%、100%。FastAPI 中途重启恢复、损坏图片失败后修复重试均通过。 |

样图可查看 [陶瓷杯](data/verification/library-v4e5sxog/api/results/c4a48529-3c17-4ca4-9c60-ff35868580d0.png)、[咖啡包装](data/verification/library-v4e5sxog/api/results/d83d257b-59d0-48f3-8f33-2c6d8d896dbb.png)及 [ZIP 下载](data/verification/library-v4e5sxog/stage3-products.zip)。两张图用于接口验收，局部边缘和包装文字仍有生成痕迹。自动清晰度检查只反映像素细节，商品保真与文案可读性由人工复核。

下一阶段为 React、TypeScript 和 Vite 摄影工作室前端，待确认后开始。

## 2026-12-12 · 第一、第二阶段

已建立正式目录和 [完整开发计划](PROJECT_PLAN.md)。第一阶段「项目整合与真实单图生成」及第二阶段「多风格批量生成与任务管理」均通过真实测试。按约定在第二阶段验收后暂停。

- 技术栈为现有 Python 3.12、FastAPI、Uvicorn、SQLite、ComfyUI、SDXL 和 BiRefNet。前端技术栈为 React、TypeScript、Vite，实施安排在第四阶段。
- `backend/main.py` 提供上传、批次创建、任务详情、尝试记录、重试和生成图读取。
- `backend/comfy.py` 复用 ComfyUI API。原商品图导出在 `workflows/product-background.sdxl.api.json`，文件哈希与源文件一致。
- `backend/worker.py` 运行本地单消费者，`backend/store.py` 管理 SQLite 持久化。每张图保存风格、种子、模板哈希、任务号、尝试记录与 ComfyUI 执行耗时。
- 8001 提供项目 API，8188 运行现有 ComfyUI。原 8000 接口文件、工作流和模型保持原样。日常数据在 `data/studio/` 和 `data/comfy/`，验证数据放在单独目录。
- 启动和复验方式见 [本地运行说明](docs/local-run.md)。本轮使用已有运行环境，无新增依赖、模型或付费调用。

### 真实功能测试

| 用例 | 结果 |
| --- | --- |
| 原图上传 → 生成 → 通过项目 API 读取 | Travertine 浅色洞石风格，种子 274139，PNG 为 1024 × 1024，ComfyUI 执行 36.45 秒。批次 ID 为 `421ebe80-9da7-4179-a716-6dd92e9582d2`。 |
| 两种风格一次提交 | Noir 炭黑棚拍和 Botanical 植物光影各成功一张，种子分别为 96521564 与 1469665721。批次进度观察到 0%、50%、100%。两图均可解码，且像素数据不同。 |
| 生成中重启项目 API | 开始执行后停止并重启 FastAPI，SQLite 中的批次与原 ComfyUI 任务号保留，原任务完成后正常归档。 |
| 失败反馈与重试 | 隔离的损坏 PNG 在真实 ComfyUI 上触发失败。恢复测试副本后重试成功，保留种子 272200，SQLite 记录一次失败和一次成功。重试执行中再次请求得到 HTTP 409。 |
| 入参与取图异常 | 重复风格得到 HTTP 422。用定向检查覆盖 ComfyUI 报告成功但取图返回 404 的情况，写入明确失败状态。 |

### 样图位置

- [单图验收 PNG](data/results/8c218c77-7719-40d3-8798-3ac75893b467.png)
- [炭黑棚拍 PNG](data/verification/batch-riqnqaho/api/results/c7ab98db-6208-4d92-aef9-454ce7458ece.png)
- [植物光影 PNG](data/verification/batch-riqnqaho/api/results/9d5be024-cad1-4668-bca0-9c4a648f8a1e.png)
- [失败重试成品 PNG](data/verification/batch-riqnqaho/api/results/59c9517e-f5ae-4460-8bae-acbfba487064.png)

阶段二对外进度为逐图状态与批次完成比例，采样步数进度尚未接入。

