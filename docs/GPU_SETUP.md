# GPU 小包：环境安装与验证

GPU 小包只包含程序、视频处理工具和 PP-OCRv6 small 模型，**不包含 Python、Paddle GPU 及其 CUDA 12.9/cuDNN 9 OCR 运行环境**。没有环境的电脑安装小包后，还需要完成以下步骤。希望安装后直接使用，请下载 CPU 完整版。

## 1. 确认电脑条件

- 使用 Windows x64、NVIDIA 显卡及兼容驱动。AMD/Intel 显卡不适用这套 CUDA 配置，请使用 CPU 完整版。
- 本项目实测组合：RTX 5070 Ti、NVIDIA 驱动 621.47、Python 3.12 x64、Paddle GPU 3.3.0 / CUDA 12.9、PaddleOCR/PaddleX 3.7.0。
- 其他型号，尤其旧显卡，需要通过下方计算验证；不能仅凭“有 NVIDIA 显卡”就保证所选 Paddle 二进制支持。
- 驱动通过 [NVIDIA 官网](https://www.nvidia.com/Download/index.aspx) 安装或更新。`nvidia-smi` 能显示显卡，只说明驱动可用；其中的 CUDA Version 不是已安装的 CUDA Toolkit 版本。

这套方案由 pip 安装锁定的 CUDA/cuDNN 依赖，不需要先安装完整 CUDA Toolkit 或编译 Paddle。不要把其他软件目录中的 DLL 复制过来，也不要同时安装 CPU 和 GPU 两种 Paddle 包。

## 2. 安装 Python 3.12 x64

从 [Python 官网](https://www.python.org/downloads/windows/) 安装 **Python 3.12 的 64 位版本**。打开 PowerShell，确认：

```powershell
python --version
```

必须输出 `Python 3.12.x`。如果系统默认 Python 是其他版本，下面的 `python` 要替换为你安装的 Python 3.12 的完整路径，例如 `& 'C:\...\Python312\python.exe'`。程序不要求重新编译源码。

## 3. 在软件目录创建独立环境

先安装 GPU 小包。以下是默认安装位置；如果安装时改了位置，请修改 `$InstallDir`。
安装目录内附带 `requirements-windows-gpu-lock.txt`，不需要再下载源码。

```powershell
$InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\Video Subtitle Extractor Raymond'
Set-Location -LiteralPath $InstallDir
python -m venv .\runtime
$GpuPython = Join-Path $InstallDir 'runtime\Scripts\python.exe'
& $GpuPython -m pip install --no-cache-dir --upgrade pip
& $GpuPython -m pip install --no-cache-dir -r .\requirements-windows-gpu-lock.txt
```

等待依赖安装成功后再启动软件。`--no-cache-dir` 避免另外保留大体积 wheel 下载缓存。
这个过程会下载数 GB 的依赖并占用数 GB 磁盘，**小安装包并不意味着 GPU 环境不占空间**。以后更新程序可以复用兼容环境，无需每次重新创建。
虚拟环境仍依赖创建它的 Python 3.12 安装，请保留该 Python。

核心版本是 `paddlepaddle-gpu==3.3.0`（官方 cu129 源）、`paddleocr==3.7.0`、`paddlex==3.7.0`；完整版本以随包的锁定文件为准。

## 4. 验证 GPU 确实参与计算

在上一个 PowerShell 窗口运行：

```powershell
& $GpuPython -c "import paddle; print('Paddle:', paddle.__version__); print('CUDA:', paddle.version.cuda()); print('GPU count:', paddle.device.cuda.device_count()); assert paddle.is_compiled_with_cuda() and paddle.device.cuda.device_count()>0; paddle.set_device('gpu:0'); x=paddle.ones([32,32]); y=x@x; print('Device:', y.place); print('Result:', float(y[0,0]))"
```

需要显示至少 1 张 GPU、`Device` 为 GPU，以及 `Result: 32.0`，且无异常退出。看到版本号或检测到显卡本身不等于计算验证通过。

## 5. 让软件使用这个环境

启动程序；新版本可自动找到安装目录的 `runtime\Scripts\python.exe`。若弹出选择框，选择上面的 `$GpuPython`。也可以在“高级设置 → 识别运行环境”选择它，重启生效。

开启“硬件加速”，运行一个短视频。日志应显示 GPU、`PP-OCRv6_small_det` 和 `PP-OCRv6_small_rec`。VideoSubFinder 的视频扫描仍使用 CPU；不能仅靠任务管理器里的瞬时 GPU 占用判断 OCR 是否启用 GPU。

## 常见问题

- **缺少模块／环境检查不通过**：确认 pip 安装用的是 `$GpuPython`，而非系统其他 Python；检查上方安装命令是否以错误结束。
- **`No ccache found`**：这是可选构建缓存的提示。本方案使用预编译 Paddle，不需要为了运行软件安装 ccache 或编译器。
- **`GPU count: 0`／CUDA DLL／显卡架构错误**：先确认驱动、显卡和 Paddle/cu129 组合。不要反复安装不同 CUDA 包到同一个环境；本组合不适用时先使用 CPU 完整版。
- **只看到 CPU Paddle**：当前选择了 CPU 环境。重新选择 GPU 环境；CPU 完整版固定使用其内置 CPU 环境。
- **软件异常退出**：日志在 `%LOCALAPPDATA%\VideoSubtitleExtractor-Raymond\logs\application.log`。提供日志和上方 GPU 计算验证输出，便于定位。

本地源码使用：若源码根目录已有 `runtime\python.exe`，双击 `start-gpu.cmd` 或根目录启动器即可打开 GUI，无需安装另一份程序。源码目录的环境不会打进 GPU 小包。
