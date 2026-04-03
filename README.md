# AmzFlow

竞品驱动的亚马逊内容自动化工作台。当前主链路已经从“搜索竞品”扩到“规则文案”和“图片 brief”两段：

- 竞品调研：支持关键词搜索和 ASIN 单品分析
- 规则文案：基于落盘搜索结果生成更像 Amazon listing 的结构化文案
- 历史资产：可回看最近搜索记录，并恢复对应竞品、文案和图片 brief
- 图片工作流：先生成图片 brief，为后续 AI 出图或设计执行预留接口

当前版本适合放 GitHub 作为持续开发中的公开项目，还不是生产级产品。

## 当前能力

- 关键词模式：返回类目竞品池，首屏展示 Top3，支持继续加载到 Top10
- ASIN 模式：先标记目标单品，再展示同类型竞品 Top3，支持继续加载更多
- ASIN 召回增强：基于目标单品标题和 features 生成多组查询词，再按标题/特征重合度和价格带接近度排序
- 规则文案生成 v3：支持 `balanced`、`conversion`、`feature`、`premium` 四种风格
- 文案结构增强：多套标题方案、分层 Bullet、差异化备注、搜索词种子和 Listing 描述段
- 历史回看：展示最近记录列表，可恢复某次搜索的竞品、文案和图片 brief
- 导出入口：支持下载当前搜索 JSON、下载文案 JSON、复制文案文本、下载图片 brief JSON
- 图片工作流 v1：从搜索结果和已有文案生成逐张出图卡片式 brief
- 真实样本回放：提供 `backend/asin_replay.py` 批量发现真实 ASIN、回放召回并输出评估报告
- 基础测试链路：后端 `unittest`、前端 `test:ci` 和 `build` 已打通

## 技术栈

- Backend: FastAPI
- Frontend: React 18 + CRA + TailwindCSS
- Data Source: ScraperAPI
- Runtime: WSL2 Ubuntu + Python 3.10/3.11 + Node 18

## 快速开始

### 1. 环境准备

运行环境基线见 [docs/setup/runtime.md](docs/setup/runtime.md)。

准备好根目录 `.env`：

```env
SCRAPER_API_KEY=your_scraper_api_key_here
BACKEND_PORT=8000
CORS_ALLOW_ORIGINS=http://localhost:3000
REACT_APP_API_BASE_URL=http://localhost:8000
```

### 2. 后端安装

```bash
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

如果系统没有 `python3-venv`：

```bash
python3 -m pip install --user virtualenv
~/.local/bin/virtualenv ../.venv
source ../.venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. 前端安装

```bash
cd frontend
nvm use 18
npm install
```

### 4. 开发启动

后端：

```bash
./scripts/dev-backend.sh
```

前端：

```bash
./scripts/dev-frontend.sh
```

默认地址：

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

## 一键检查

```bash
./scripts/check.sh
```

等价于依次执行：

- 后端单测：`python -m unittest -v test_main.py test_storage.py test_competitor_service.py test_copy_service.py test_history_service.py test_image_brief_service.py`
- 前端测试：`npm run test:ci`
- 前端构建：`npm run build`

## 部署与公开 Demo

项目已经补了 Render 部署基线，最短路径是：

- 后端：Render `Web Service`
- 前端：Render `Static Site`
- 蓝图文件：[`render.yaml`](/home/alskai/workspace/AmzFlow/render.yaml)

部署步骤和环境变量说明见 [docs/deploy/render.md](docs/deploy/render.md)。

如果你只想先把公开 Demo 跑起来，关键就三个点：

- Render 导入仓库时识别根目录 `render.yaml`
- 后端填好 `SCRAPER_API_KEY`
- 前端把 `REACT_APP_API_BASE_URL` 指向后端公开 URL 后重新部署一次

## 目录结构

```text
AmzFlow/
├── backend/                 # FastAPI 服务、服务层与测试
├── frontend/                # React 前端工作台
├── data/                    # 搜索结果与导出产物目录，仅保留 .gitkeep
├── docs/                    # 运行环境与规划文档
├── scripts/                 # 启动与校验脚本
├── LICENSE
├── README.md
└── 开发进度表.md
```

## 主要接口

### `POST /api/competitors`

请求体：

```json
{
  "keyword": "laptop",
  "num_competitors": 10
}
```

响应特征：

- 关键词模式返回 `input_mode=keyword`
- ASIN 模式返回 `input_mode=asin`
- ASIN 模式下 `target_product` 为目标单品，`competitors` 只保留同类竞品

### `POST /api/copy`

请求体：

```json
{
  "record_id": "20260319T140000Z_laptop",
  "style": "conversion"
}
```

可选 `style`：

- `balanced`
- `conversion`
- `feature`
- `premium`

### `GET /api/history`

用途：

- 获取最近搜索记录列表
- 标记是否已有文案产物
- 返回文案标题预览和对应产物文件路径

### `GET /api/history/{record_id}`

用途：

- 回看指定搜索记录
- 恢复搜索竞品、文案结果和图片 brief

### `POST /api/image-brief`

请求体：

```json
{
  "record_id": "20260319T140000Z_laptop"
}
```

用途：

- 基于已存档搜索结果生成图片工作流 v1 brief
- 如已有文案产物，会一并拿来补充图片方向

## 调试与校准

### 真实 ASIN 回放

可用下面的命令批量发现真实样本并生成召回评估报告：

```bash
cd backend
../.venv/bin/python asin_replay.py --keywords "desk lamp" "laptop stand" "water bottle" "paddle board pump"
```

输出会写入 `data/outputs/asin-replay-*.json`，用于观察：

- query 构造是否偏题
- Top3 竞品是否具备品牌多样性
- 同品牌变体是否被过度召回

## 已知限制

- ASIN 相似品召回已升级为“多查询召回 + 规则排序”，但还不是成熟推荐系统
- ScraperAPI 返回字段不稳定时，个别商品可能缺图、缺价或 ASIN 缺失
- 规则文案仍属于模板增强版，不是最终 AI 成稿
- 图片工作流 v1 目前只生成 brief，不直接调用图像模型
- 当前已补 Render 公开 Demo 基线，但还没做鉴权、配额控制和多用户隔离

## 当前阶段

- M1: 工程和环境基线已收敛
- M2: 错误响应统一、服务层和前端组件拆分已完成
- M3: 搜索结果落盘和最近一次搜索摘要已完成
- M4: 规则文案生成 v3 已完成，搜索交互已支持 ASIN/关键词双模式
- M5: ASIN 相似品召回已升级为多查询召回 + 相似度排序
- M5.1: 已补真实 ASIN 样本回放工具，可持续校准 query 构造和排序规则
- P1: 历史回看、导出入口和图片工作流 v1 已落地为可继续迭代的基础版
- P1.1: 已补 Render 部署蓝图与公开 Demo 文档，可进入上线验证阶段

详细过程见 [开发进度表.md](开发进度表.md)。

## 许可证

MIT，见 [LICENSE](LICENSE)。
