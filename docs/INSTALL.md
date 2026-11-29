# 安装与启动

ReadLadder 只依赖 Python 标准库 + numpy + OpenCV，全程 CPU。Python 3.9–3.13 均可，推荐 3.11/3.12。

## 1. 三条安装路径

### 1.1 Windows 一键版（不需要装 Python）

1. 打开 [Releases](https://github.com/gongqixian/readladder/releases/latest)，下载 `readladder-0.1.1-win.zip`。
2. 解压到任意目录（路径不要带空格以外的特殊字符）。
3. 双击根目录的 `ReadLadder.exe`。
   - 原生 Windows 程序，不弹终端窗口；
   - 自动以 `pythonw` 启动服务，端口通了以后打开 `http://127.0.0.1:8770`；
   - 如果 SmartScreen 提示“Windows 已保护你的电脑”，点“更多信息 → 仍要运行”；
   - 若 exe 被拦截，可改双击 `scripts\start_platform.vbs`（同样不弹黑框）；
   - 想生成桌面快捷方式：右键 `scripts\create_shortcut.ps1` → 使用 PowerShell 运行。
4. 停止服务：任务管理器结束 `pythonw.exe`，或在命令行运行 `taskkill /im pythonw.exe /f`。

压缩包内已含 `python/` 运行时与 `pylibs/`，无需联网。

### 1.2 pip 安装（推荐给开发者）

```bash
git clone https://github.com/gongqixian/readladder.git
cd readladder
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e ".[pdf]"    # 需要读 PDF 参照时加 pdf extra
python -m readladder --version
```

只装最小依赖：`python -m pip install -e .`（numpy + opencv-python-headless）。

### 1.3 Docker

```bash
docker build -t readladder .
docker run --rm -p 8770:8770 readladder
```

容器内默认监听 `0.0.0.0:8770`，只建议在本机或可信内网使用。

## 2. 启动平台

```bash
python -m readladder serve              # http://127.0.0.1:8770
python -m readladder serve --port 9000  # 换端口
python -m readladder serve --open       # 启动后自动开浏览器
```

源码目录内也可直接运行 `python scripts/start_platform.py 8770`。

启动成功时终端只打印一行：

```text
ReadLadder 0.1.1 serving on http://127.0.0.1:8770
```

浏览器打开后，右上角显示 `服务正常` 即表示模型与参照存储都已就绪；`GET /api/health` 可脚本化探活。

## 3. 验证安装

```bash
python -m readladder read samples/sample_01.jpg
python -m pytest tests -q
```

期望输出：`sample_01` 甲流阳性（约 9 级）、乙流阴性（1 级），耗时 3–5 秒。测试覆盖四条样例的阴阳性与等级范围。

## 4. 依赖说明

| 依赖 | 版本 | 用途 | 是否必需 |
|---|---|---|---|
| Python | ≥3.9 | 运行时 | 是 |
| numpy | ≥1.23 | 数值与图像矩阵 | 是 |
| opencv-python-headless | ≥4.6 | 解码、定位、透视、色彩 | 是 |
| PyMuPDF | ≥1.23 | PDF 参照页渲染 | 否（`[pdf]`） |
| pytest | ≥7 | 测试 | 否（`[dev]`） |

没有 GPU 依赖，没有模型下载，没有网络请求。

## 5. 常见问题

**`ModuleNotFoundError: readladder`** — 没有安装或不在仓库根目录。用 `python -m pip install -e .`，并确认 `python -c "import readladder; print(readladder.__version__)"` 能输出版本号。

**`ImportError: libGL.so.1`** — 装的是 `opencv-python` 而非 headless 版。`pip uninstall opencv-python && pip install opencv-python-headless`。

**端口被占用** — `python -m readladder serve --port 8788`，或改 VBS 里的端口参数。

**打不开 PDF 参照** — 安装 `.[pdf]` extra；扫描版 PDF 没有文本层也能渲染，但请确认页面里色块清晰、无大面积反光。

**Windows 双击 ReadLadder.exe 没反应** — 必须先解压整个压缩包，exe 需要同级的 `python\pythonw.exe`；被 SmartScreen 拦截时点“更多信息 → 仍要运行”；仍不行就改双击 `scripts\start_platform.vbs`，或在命令行运行 `python -m readladder serve --open`。

**企业网络无法 pip** — 使用国内镜像：`python -m pip install -e . -i https://pypi.tuna.tsinghua.edu.cn/simple`。

## 6. 卸载

```bash
python -m pip uninstall readladder
```

Windows 一键版直接删除解压目录即可，不写注册表、不装服务。