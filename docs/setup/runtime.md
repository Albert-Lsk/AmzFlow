# AmzFlow Runtime Baseline

## 推荐运行环境

- WSL2 Ubuntu
- Python `3.10` 或 `3.11`
- `python3-venv` 或用户级 `virtualenv`
- Node.js `18 LTS`
- npm `9+`

不要混用 Windows 和 WSL 里的 Node/npm。这个项目当前最容易炸的点，就是在 WSL 里调用到了 Windows 的 `npm.cmd`。

## 必做自检

在项目根目录执行：

```bash
python3 --version
node -v
npm -v
command -v python3
command -v node
command -v npm
```

通过标准：

- `python3` 指向 WSL 路径，比如 `/usr/bin/python3`
- `node` 指向 WSL 路径，比如 `/usr/bin/node` 或 `$HOME/.nvm/.../bin/node`
- `npm` 指向 WSL 路径，比如 `/usr/bin/npm` 或 `$HOME/.nvm/.../bin/npm`

如果 `npm` 指到 `/mnt/c/.../npm`，说明你在 WSL 里误用了 Windows npm，前端脚本大概率会报错。

## 后端安装

```bash
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

如果 `python3 -m venv` 报 `ensurepip is not available`，说明系统没装 `python3-venv`。没有 sudo 权限时可先走兜底方案：

```bash
python3 -m pip install --user virtualenv
~/.local/bin/virtualenv ../.venv
source ../.venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

验证依赖版本：

```bash
python - <<'PY'
import fastapi, starlette, httpx, pydantic
print("fastapi", fastapi.__version__)
print("starlette", starlette.__version__)
print("httpx", httpx.__version__)
print("pydantic", pydantic.__version__)
PY
```

目标版本：

- `fastapi 0.104.1`
- `starlette 0.27.0`
- `httpx 0.25.2`
- `pydantic 2.5.0`

## 前端安装

当前已验证可用的 Node 版本为 WSL 原生 `v18.20.8`。推荐通过 `nvm` 管理：

```bash
nvm install 18
nvm alias default 18
nvm use 18
cd frontend
npm install
```

如需固定版本，可使用仓库里的 `.nvmrc`：

```bash
nvm install
nvm use
```

## 已知故障

### 1. `react-scripts` 不是内部或外部命令

根因通常不是项目代码，而是 WSL 里拿到了 Windows 的 `npm`。

排查：

```bash
command -v npm
command -v node
```

如果返回路径里出现 `/mnt/c/Program Files/nodejs/`，说明你又退回 Windows npm 了，先执行：

```bash
export NVM_DIR="$HOME/.nvm"
. "$NVM_DIR/nvm.sh"
nvm use 18
```

### 2. `TestClient` 报 middleware stack 相关异常

这是依赖漂移导致的。必须在项目 `.venv` 里安装 `backend/requirements.txt`，不要直接复用系统 Python 里已经污染过的包。

## 推荐验证命令

后端：

```bash
cd backend
source ../.venv/bin/activate
python -m unittest -v test_main.py
python -m unittest -v test_storage.py
```

前端：

```bash
cd frontend
npm run test:ci
npm run build
```
