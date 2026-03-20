# AmzFlow Roadmap Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 AmzFlow 从“可演示的竞品抓取原型”推进到“可稳定使用的竞品研究 + 内容生成 Beta”。

**Architecture:** 继续采用前后端分离。第一阶段不急着上数据库，先用清晰的 API 边界、文件落盘和可回归测试把 MVP 稳住；内容生成和图像能力以独立 service 模块接入，避免抓取、生成、展示三层继续耦合。

**Tech Stack:** FastAPI, Pydantic, httpx, React 18, axios, TailwindCSS, unittest, React Testing Library

---

## 范围边界

本轮先做这些：
- 稳定竞品抓取与展示主链路
- 让抓取结果可落盘、可回看、可导出
- 基于竞品数据生成文案
- 接入一条可替换的图像工作流
- 补齐部署、环境和运行文档

本轮不做这些：
- 用户系统
- 权限/团队协作
- 支付和订阅
- 数据库重构
- 多平台抓取扩展（先只盯亚马逊）

## 当前状态判断

- 已有后端接口：`/`、`/health`、`/api/competitors`
- 已有前端搜索页和竞品卡片展示
- 后端最小回归测试可通过
- 前端测试和运行环境还不稳定
- 项目还处于“可演示，但不够稳”的阶段

## 里程碑总览

| 里程碑 | 目标 | 产出 | 验收标准 |
|---|---|---|---|
| M1 | 工程基线收敛 | 统一开发环境、修复测试运行链路、补最小冒烟脚本 | 新环境按文档可启动；后端测试通过；前端 `start/test/build` 可执行 |
| M2 | 竞品调研 MVP 稳定版 | 统一错误响应、日志、抓取容错、前端状态管理 | 搜索失败可定位；接口错误语义一致；前端空态/错态/加载态清晰 |
| M3 | 数据落盘与结果可追踪 | 搜索结果保存、输出目录规范、导出能力 | 每次搜索可存档；历史产物可复用；输出目录结构清晰 |
| M4 | 文案生成 v1 | 卖点提炼、标题/Bullet 生成、前端结果面板 | 输入关键词后可得到结构化文案结果；失败有降级策略 |
| M5 | 图片工作流 v1 | 图像提示词/换图链路、产物落盘、状态回传 | 可以生成图片任务结果或最少生成可执行图片 brief |
| M6 | 可部署 Beta | 部署脚本、生产配置、运维文档 | 本地构建和部署流程打通；生产配置独立；可健康检查 |

## 推荐执行顺序

先打穿 `M1 -> M2 -> M3`，把底盘收紧。

原因：
- 现在最大的问题不是“功能不够多”，而是“原型还不够稳”
- 如果先冲 AI 文案和图片，后面每改一次抓取字段和接口都得返工
- 数据落盘不做，后面的文案和图片都没法复用输入和沉淀产物

## 里程碑明细

### Task 1: M1 工程基线收敛

**Files:**
- Create: `docs/setup/runtime.md`
- Create: `backend/smoke_test.py`
- Modify: `README.md`
- Modify: `开发进度表.md`
- Modify: `backend/requirements.txt`
- Modify: `frontend/package.json`
- Test: `backend/test_main.py`
- Test: `frontend/src/App.test.jsx`

**工作内容：**
- 明确唯一推荐开发环境：WSL + Python 3.10/3.11 + Node 18 LTS
- 修正前端当前 `react-scripts` 运行链路，确保 `npm start/test/build` 能走通
- 补一个后端冒烟脚本，验证 `/health` 和 `/api/competitors` 的核心链路
- README 改成真实可执行文档，不再写“看起来能跑”的废话

**完成标志：**
- 新机器按文档能启动前后端
- 后端回归测试稳定通过
- 前端脚本能正常执行
- 有一条命令可做最小冒烟验证

### Task 2: M2 竞品调研 MVP 稳定版

**Files:**
- Create: `backend/logging_config.py`
- Create: `backend/services/competitor_service.py`
- Create: `frontend/src/services/api.js`
- Create: `frontend/src/components/SearchForm.jsx`
- Create: `frontend/src/components/CompetitorGrid.jsx`
- Modify: `backend/main.py`
- Modify: `backend/scraper.py`
- Modify: `backend/models.py`
- Modify: `frontend/src/App.jsx`
- Test: `backend/test_main.py`
- Test: `frontend/src/App.test.jsx`

**工作内容：**
- 统一错误响应结构，别再前端只能显示一句“后端挂了”
- 把抓取和路由逻辑拆开，清理 `main.py` 里的直连调用
- 补超时、字段缺失、空结果、上游报错的处理分支
- 前端拆组件，至少把搜索表单、结果网格、状态提示拆开
- 前端错误提示改成可读信息，不再一律甩锅“请检查后端服务”

**完成标志：**
- 接口返回格式稳定
- 抓取失败能区分是参数问题、配置问题还是上游问题
- 前端具备空态、加载态、错误态、成功态
- 页面结构不再全部堆在 `App.jsx`

### Task 3: M3 数据落盘与结果可追踪

**Files:**
- Create: `backend/storage.py`
- Create: `backend/services/export_service.py`
- Create: `data/listings/.gitkeep`
- Create: `data/outputs/.gitkeep`
- Modify: `backend/main.py`
- Modify: `backend/models.py`
- Modify: `frontend/src/App.jsx`
- Modify: `README.md`
- Test: `backend/test_main.py`

**工作内容：**
- 每次搜索后把原始竞品结果按关键词和时间戳落盘到 `data/listings/`
- 把分析结果或文案结果落盘到 `data/outputs/`
- 设计一套最小但稳定的文件命名规范，后续文案和图片都复用
- 前端增加“最近一次结果”或“导出结果”入口

**完成标志：**
- 数据不是只在页面上一闪而过
- 同一个关键词的不同搜索可追踪
- 后续生成模块可以直接消费已有落盘数据

### Task 4: M4 文案生成 v1

**Files:**
- Create: `backend/services/copy_service.py`
- Create: `backend/prompts/` 
- Create: `frontend/src/components/CopyPanel.jsx`
- Modify: `backend/main.py`
- Modify: `backend/models.py`
- Modify: `frontend/src/App.jsx`
- Test: `backend/test_main.py`
- Test: `frontend/src/App.test.jsx`

**工作内容：**
- 基于竞品标题、特征、评论强信号做卖点提炼
- 输出结构化内容：产品标题建议、五点描述、核心卖点、差异化角度
- 先留两种模式：`template` 规则版、`llm` 模型版
- 如果没有可用模型密钥，系统也要能用规则版跑通，不准直接报废

**完成标志：**
- 搜索结果出来后能继续生成文案
- 文案结果有结构，不是一坨大段文本
- 无 LLM 场景也能得到基础输出

### Task 5: M5 图片工作流 v1

**Files:**
- Create: `backend/services/image_service.py`
- Create: `backend/providers/`
- Create: `frontend/src/components/ImageWorkflowPanel.jsx`
- Modify: `backend/main.py`
- Modify: `backend/models.py`
- Modify: `frontend/src/App.jsx`
- Modify: `README.md`
- Test: `backend/test_main.py`

**工作内容：**
- 先定义统一图片任务接口，不把具体供应商硬编码进主业务
- 基于卖点和竞品图像信息生成图片 brief / prompt
- 如果图像 API 可用，就接一条真实生成链路；如果暂时没定，就先交付 prompt + brief
- 生成结果与输入一起落盘，方便后续复盘

**完成标志：**
- 能从“竞品数据”走到“图像 brief / 生成结果”
- 图片模块可以替换供应商，不影响主流程
- 页面上能看到任务状态和结果入口

### Task 6: M6 可部署 Beta

**Files:**
- Create: `backend/.env.example`
- Create: `frontend/.env.example`
- Create: `docs/deploy.md`
- Create: `docker-compose.yml`
- Modify: `README.md`
- Modify: `backend/main.py`
- Modify: `frontend/package.json`

**工作内容：**
- 拆清开发环境和生产环境配置
- 收紧 CORS、日志级别、环境变量管理
- 提供一套最小部署方案，可以是 Docker Compose，也可以是前后端分离部署文档
- 明确健康检查、构建命令、回滚路径

**完成标志：**
- 后端和前端都可独立构建
- 部署步骤可按文档执行
- 最低限度具备生产可观察性

## 开发节奏建议

建议按下面节奏推进：

1. 第 1 周：M1 + M2
2. 第 2 周：M3
3. 第 3 周：M4
4. 第 4 周：M5
5. 第 5 周：M6

如果中途发现图像能力依赖外部接口不稳定，就把 `M5` 拆成：
- `M5A`: 只交付图片 brief / prompt
- `M5B`: 接入真实生成服务

## 每个里程碑的验收方式

- M1：本地从零启动演练一次
- M2：手工搜索 3 组关键词 + 自动化回归
- M3：检查 `data/listings`、`data/outputs` 产物结构
- M4：验证文案输出结构与失败降级
- M5：验证图片 brief/结果落盘与前端展示
- M6：按部署文档走一遍完整流程

## 风险与决策点

- 当前前端 Node 环境不标准，必须先统一，不然后续所有前端任务都会反复炸
- 当前后端测试只到函数级，没有恢复 HTTP 集成测试，M1/M2 必须补上
- 图像供应商还没定，M5 需要保留 provider adapter 层
- 如果后续需要历史查询和筛选，再考虑上数据库；现在别急着自找麻烦

## 执行入口

确认后，建议直接从 `M1` 开始，顺序执行：

1. 先统一运行环境和脚本
2. 再做后端与前端稳定性收敛
3. 然后补数据落盘
4. 最后上文案与图片能力

Plan complete and saved to `docs/plans/2026-03-19-amzflow-roadmap.md`.
