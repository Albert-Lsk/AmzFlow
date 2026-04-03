# Render 部署与公开 Demo

这套方案走最短路径：

- 后端部署为 Render `Web Service`
- 前端部署为 Render `Static Site`
- 仓库根目录的 [`render.yaml`](/home/alskai/workspace/AmzFlow/render.yaml) 负责把两项服务一起创建出来

## 为什么选这条路

AmzFlow 当前是标准的 `FastAPI + CRA` 分离架构：

- 后端天然适合挂成独立 API 服务
- 前端 `npm run build` 后就是静态文件，直接交给静态站点托管最省事
- 不需要为了 Demo 再额外引入 Nginx、Docker 或 Next.js SSR 之类的复杂层

## 部署前准备

1. 代码已经推到 GitHub 仓库。
2. Render 账号已能访问该仓库。
3. 你手里有有效的 `SCRAPER_API_KEY`。

## 方案 A：直接用 Blueprint

1. 进入 Render 控制台。
2. 选择 `New +` -> `Blueprint`。
3. 选择当前仓库，Render 会自动识别仓库根目录的 `render.yaml`。
4. 创建服务时填这两个变量：

```text
amzflow-api
  SCRAPER_API_KEY=你的真实 ScraperAPI Key

amzflow-web
  REACT_APP_API_BASE_URL=先填后端公开地址，例如 https://amzflow-api.onrender.com
```

## 第一次部署时最容易踩的坑

`REACT_APP_API_BASE_URL` 是前端构建期变量，而后端公开地址通常要在 API 服务创建后才完全确定。

最稳妥的处理方式：

1. 先让 `amzflow-api` 完成部署。
2. 打开它的公开地址，确认 `/health` 返回 `{"status":"ok"}`。
3. 再把这个 API 地址填到 `amzflow-web` 的 `REACT_APP_API_BASE_URL`。
4. 手动触发一次 `amzflow-web` 重新部署。

如果你在 Blueprint 创建阶段暂时拿不准最终域名，可以先填一个占位 URL，等 API 服务成功后再改掉并重建前端。

## 运行时变量说明

后端：

- `SCRAPER_API_KEY`：必填，竞品抓取上游 Key
- `PORT`：Render 自动注入，无需手填
- `CORS_ALLOW_ORIGINS`：可选，多个域名用逗号分隔

前端：

- `REACT_APP_API_BASE_URL`：必填，必须指向后端公开 URL

## CORS 建议

后端现在支持通过 `CORS_ALLOW_ORIGINS` 控制白名单。例如：

```text
CORS_ALLOW_ORIGINS=https://amzflow-web.onrender.com
```

如果你只是先跑公开 Demo，不想在第一轮部署时卡在跨域配置上，不填也能工作；默认会放开为 `*`。等 Demo 地址稳定后，再把白名单收紧。

## Blueprint 内容概览

当前 [`render.yaml`](/home/alskai/workspace/AmzFlow/render.yaml) 做了这些事：

- `amzflow-api`
  - `rootDir=backend`
  - `pip install -r requirements.txt`
  - `uvicorn main:app --host 0.0.0.0 --port $PORT`
  - 健康检查路径 `/health`
- `amzflow-web`
  - `rootDir=frontend`
  - `npm install && npm run build`
  - 发布目录 `build`
  - SPA 路由统一 rewrite 到 `/index.html`

## 发布后自检

部署完成后至少走一遍：

1. 打开前端首页，确认能正常加载。
2. 输入一个关键词，例如 `desk lamp`，确认能返回竞品结果。
3. 输入一个真实 ASIN，确认目标单品卡片与竞品区都能返回。
4. 点击“生成规则文案”，确认规则文案面板正常渲染。
5. 打开浏览器开发者工具，确认没有 `Network Error` 或明显 CORS 报错。

## 当前公开 Demo 的边界

这版已经适合做公开 Demo，但还不是生产版：

- 没有登录、鉴权和多用户隔离
- 后端仍依赖第三方抓取服务额度
- 规则文案和图片 brief 属于规则增强版，不是完整 AI 生产流水线
