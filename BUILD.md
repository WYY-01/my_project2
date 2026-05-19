# 打包指南

把整个项目打包成一个 Windows 可执行程序,**双击即用,无需启动后端 / 前端**。

## 🎯 打包后的效果

```
DocExtractor/
├── DocExtractor.exe         ← 双击启动
├── .env                     ← 你的 DEEPSEEK_API_KEY (需手动创建)
├── _internal/               ← Python 解释器 + 全部依赖 (PyInstaller 自动生成)
└── (运行时会生成 data/ 用来存 SQLite / Chroma / 上传的文档)
```

双击 `DocExtractor.exe`:
1. 后端在本地 `localhost:8000` 启动
2. 1.8 秒后自动用默认浏览器打开 UI
3. 关闭命令行窗口 = 退出程序

体积大致 **1.2 ~ 2.5 GB**(因为带了 torch、chromadb、bge 中文 embedding 模型)。

---

## 🛠 打包步骤

### 前置条件

- Windows 10/11
- 已经按 [README](README.md) 把项目本地跑通过一次(确保 `backend/.venv` 装好依赖,且 bge 模型已下载到 `~/.cache/huggingface`)
- 已装 Node.js 用于前端构建

### 一键打包

```bash
cd backend
build.bat
```

脚本会自动:
1. `npm run build` 生成 `frontend/dist`
2. `pip install pyinstaller`(如未装)
3. `pyinstaller build_exe.spec --noconfirm --clean` 打包

打包用时:首次约 3 ~ 10 分钟(取决于磁盘速度)。

### 产物位置

```
DocExtractor/DocExtractor.exe   (位于项目根目录下)
```

把整个 `DocExtractor/` 目录(连同 `_internal/`)整体复制到目标机器即可使用,**不要单独拷 .exe**。

---

## 📋 在目标机器上首次运行

1. 把 `DocExtractor/` 整个文件夹放到任意位置(例如 `D:\DocExtractor\`)
2. 在该文件夹内创建一个 `.env` 文件(也可以直接从开发机的 `backend/.env` 复制),内容至少包含:

```env
JWT_SECRET=一段长随机串
DEEPSEEK_API_KEY=sk-你的真实key
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat
HF_ENDPOINT=https://hf-mirror.com
```

3. 双击 `DocExtractor.exe`
4. 黑色命令行窗口出现 + 自动打开浏览器到 `http://localhost:8000` → 直接使用

**关闭程序**:关闭那个黑色命令行窗口即可(`Ctrl+C` 或直接 ×)。

---

## 🧩 内置的离线模型

`build_exe.spec` 会自动把你本地 `~/.cache/huggingface/hub/models--BAAI--bge-small-zh-v1.5` 一并打包进去。意味着:
- 目标机器**无需联网下载模型**
- 离线机器也能运行
- 唯一需要联网的是调用 DeepSeek API(走 https://api.deepseek.com)

如果目标机器**完全离线**,也可以改成本地 Ollama 模式(把 `.env` 里的 `mode` 默认值改成 `ollama`)。

---

## ⚠️ 常见问题

### Q1: 打包失败,提示找不到 frontend/dist
先在 `frontend/` 跑 `npm run build`,或直接用 `build.bat` 一键脚本。

### Q2: 运行时报 `ModuleNotFoundError: ...`
PyInstaller 静态分析没抓到某个动态 import。打开 `backend/build_exe.spec`,在 `hiddenimports` 列表末尾加上缺失的包名,重新跑 `build.bat`。

### Q3: 双击 .exe 没反应 / 闪退
打开命令行手动跑看错误:
```
cd D:\DocExtractor
DocExtractor.exe
```

### Q4: 体积太大,能压缩吗
- 删掉 `_internal/torch/` 下用不到的 cuda DLL(我们是 CPU 版,有些 cuda 文件没用但还在)
- `build_exe.spec` 的 `excludes` 列表里加更多不用的库(tkinter / matplotlib 已排除)
- 用 UPX 压缩二进制(`upx=True`),但 torch.dll 经常被压坏,谨慎使用

### Q5: 我想把数据库 / 上传目录放别处
打包后,`.env` 里改 `DB_URL` / `UPLOAD_DIR` / `CHROMA_DIR` 即可,所有路径都从环境变量读。

### Q6: 不想要黑色命令行窗口
把 `build_exe.spec` 里的 `console=True` 改成 `False`。但出错时就没法看日志了,建议初期保留。

---

## 🗂 与开发环境的区别

| 模式 | 启动方式 | 前端 | 后端 |
|---|---|---|---|
| **开发** | 两个终端: `python main.py` + `npm run dev` | Vite 5173 + HMR | 8000,可改代码热重载 |
| **打包后** | 双击 `DocExtractor.exe` | 同源 8000(FastAPI 直接 serve 静态文件) | 8000,只读 |

打包模式下,前端是 build 出来的静态文件,不能改代码。要改前端要重新跑 `build.bat`。
