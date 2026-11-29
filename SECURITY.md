# 安全与隐私

## 1. 默认边界

- **本地优先**：HTTP 平台默认监听 `127.0.0.1:8770`，只接受本机连接；照片不出机器。
- **无账户、无数据库、无遥测**：不收集使用数据，不写照片副本，不把正文写进日志。
- **临时参照**：上传的参照色阶存在进程内字典，带 TTL；进程退出即消失。
- **上传上限**：`MAX_BODY` 40 MB；批量接口有张数上限，避免内存耗尽。

## 2. 不要把平台直接暴露到公网

`readladder serve --host 0.0.0.0` 或 Docker 的 `-p 8770:8770` 会让同网段任何人访问判读接口。当前版本**没有认证、没有 TLS、没有速率限制**。若必须跨机使用：

1. 放在反向代理后，加 TLS 与身份认证；
2. 限制来源网段；
3. 不要挂载含临床原图的目录；
4. 处理完立即停止容器/进程。

Dockerfile 为了容器内可访问默认绑 `0.0.0.0`，这是容器网络的需要，不是公网部署建议。

## 3. MCP 的文件访问

MCP 服务器以宿主进程权限运行。0.2.1 起，所有本地路径工具（`readladder_read_image`、`readladder_read_batch`、`readladder_colorcard`）都会先做路径解析，并且必须落在 `READLADDER_ALLOWED_ROOTS` 之内：

```powershell
# Windows：分号分隔；不设时只允许当前工作目录与自带 samples
set READLADDER_ALLOWED_ROOTS=D:\cases;E:\reference
```

```bash
# macOS / Linux：冒号分隔
export READLADDER_ALLOWED_ROOTS=/data/cases:/data/reference
```

- 路径会做 `realpath`，`..` 与符号链接逃逸都会被拒绝；
- 批次模式里的 `pattern` 不能是绝对路径，也不能含 `..`；
- 只读授权给具体目录，不要把整个用户主目录或磁盘根目录加进去；
- 处理敏感影像时，仍建议用单独的受限账户运行，或在容器内只挂载目标目录；
- 不要把 `readladder` 暴露成网络 MCP。

`readladder_health` 会返回当前 `path_roots`，便于在宿主里核对授权范围。

## 4. 依赖与供应链

- 运行时依赖仅 `numpy` 与 `opencv-python-headless`；PDF 参照额外需要 `PyMuPDF`。
- Windows 包内置固定版本的 Python 运行时与上述依赖，不联网安装。
- 发布资产附 `SHA256SUMS.txt`；下载后先校验再解压。
- 仓库的 CI 模板在 Ubuntu / Windows × Python 3.11 / 3.12 上跑九个测试与公共基准；本地等价入口是 `python scripts/verify_all.py`。

## 5. 报告问题

请通过 GitHub Security Advisory 或 issue 私下描述复现步骤，不要在公开 issue 里贴临床影像、受试者编号或医院信息。我们会在确认后给出修复版本与致谢方式。

## 6. 明确不做的承诺

ReadLadder 不是医疗器械，不提供临床级安全保证；它不替代医院检验流程，也不对错误读数造成的临床决策负责。把输出用于任何真实诊疗之前，必须完成本地验证、伦理审批与法规评估。
