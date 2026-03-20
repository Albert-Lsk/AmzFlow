# AmzFlow

竞品驱动的亚马逊内容自动化工作台。当前聚焦两条主链路：

- 竞品调研：支持关键词搜索和 ASIN 单品分析
- 规则文案：基于落盘搜索结果生成 Amazon listing 风格文案

当前版本适合放 GitHub 作为持续开发中的公开项目，还不是生产级产品。

## 当前能力

- 关键词模式：返回类目竞品池，首屏展示 Top3，支持继续加载到 Top10
- ASIN 模式：先标记目标单品，再展示同类型竞品 Top3，支持继续加载更多
- 规则文案生成：支持 `balanced`、`conversion`、`feature`、`premium` 四种风格
- 搜索结果落盘：原始结果写入 `data/listings`，摘要写入 `data/outputs`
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

- 后端单测：`python -m unittest -v test_main.py test_storage.py test_competitor_service.py test_copy_service.py`
- 前端测试：`npm run test:ci`
- 前端构建：`npm run build`

## 目录结构

```text
AmzFlow/
├── backend/                 # FastAPI 服务与测试
├── frontend/                # React 前端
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

## 已知限制

- ASIN 相似品召回目前还是规则抽词，不是成熟推荐系统
- ScraperAPI 返回字段不稳定时，个别商品可能缺图、缺价或 ASIN 缺失
- 规则文案仍属于模板增强版，不是最终 AI 成稿
- 当前主要针对本地开发体验做优化，还没做部署、鉴权和多用户隔离

## 当前阶段

- M1: 工程和环境基线已收敛
- M2: 错误响应统一、服务层和前端组件拆分已完成
- M3: 搜索结果落盘和最近一次搜索摘要已完成
- M4: 规则文案生成 v2 已完成，搜索交互已支持 ASIN/关键词双模式

详细过程见 [开发进度表.md](开发进度表.md)。

## 许可证

MIT，见 [LICENSE](LICENSE)。
