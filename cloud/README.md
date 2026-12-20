# 自建专用转发服务（可选）

日常连接从 Mesh 3.16 起只需点「添加设备 → 手机扫码」。第二台电脑用「我有邀请」。公共服务会分开每个网格，不用注册 Cloudflare。下面介绍有独立域名、独立运维或自有配额需求时使用的专用部署。

**这个可选包每次部署只接一个网格。** 这份包只含通用客户端、转发程序和公开的安装文件。没有预设的个人服务器、账号、聊天或加入凭据。部署人员能更新浏览器运行的代码，请选你信任的人管理。

## 第一次部署

1. 在准备发邀请的 Windows 电脑上安装并打开 [Mesh](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Windows-x64.exe)。确认面前是长期使用的工作台。已有网格时请先核对当前服务地址，避免切换其他设备正在用的服务。
2. 安装 [Node.js](https://nodejs.org/) 24 或更新版本，保留 npm。准备能使用 Workers 和 Durable Objects 的 Cloudflare 账号。初次使用请在控制台设置 workers.dev 子域名。
3. 把 [Mesh-Relay.zip](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Relay.zip) 完整解压到一个新目录。双击 `Start-Relay.cmd`。它会在 `%LOCALAPPDATA%\FAM\cloud-cli` 准备 Wrangler 4.174.0 和系统凭据组件。使用源码时先在仓库根目录运行 `python tools/stage_web.py`，再进 cloud 目录。
4. 跟随提示在浏览器登录 Cloudflare。核对账号以及项目名 `mesh-relay`。**同名部署会被替换**。确认是要创建或更新的项目，再在窗口输入 `YES` 并回车。直接回车会退出。脚本没有开通付费套餐的步骤。
5. 等待窗口给出固定的 HTTPS 地址。脚本检查 `/ready`、两端加密收发和当前网格编号，通过后尝试让本机接入。若只看到地址，回到工作台的连接设备界面，在「服务地址」粘贴完整 HTTPS 地址。已经用这个地址的设备无需切换。
6. 回到「添加设备」，选择「手机扫码」或「连接另一台电脑」。两端核对短码，完成后在来源电脑的「设备」中分配对话权限。用另一条网络读一段历史消息，确认你真正需要的路径可用。

要在同一个账号中另建一个独立部署，在新网格的电脑上解压后用 PowerShell 指定**另一个** Worker 名称。账号的用量仍然合计。

```powershell
$env:FAM_WORKER_NAME = 'mesh-studio-b'
.\Start-Relay.cmd
```

## 部署的内容和边界

| 文件或路径 | 用途 |
| --- | --- |
| `deploy.mjs` | 从运行中的本机工作台取得网格选择编号，校验文件清单，调用 Wrangler 部署，核对后切换服务地址 |
| `check-relay.mjs` | 用两个临时端点检查双向加密收发，不读取聊天 |
| `worker.mjs`、`wrangler.toml` | Worker 检查请求路径、来源和 `FAM_ROOM`，将一个房间交给一个 Hub Durable Object |
| `web/` | 可直接服务的网页客户端。发布压缩包还带有签名清单、APK 和分块的 Windows 安装器 |
| `/`、`/connect`、`/ready` | 浏览器客户端、连接说明、协议就绪信息。就绪只说明服务配置有效 |
| `/install/…` | 工作台检查这一部署的发布版本及取回安装文件。更新检查仍需校验签名和文件摘要 |

房间编号用于路由。只有配对完成、获得对应权限的设备才能在 Mesh 中使用对话和文件。转发程序不会把项目、消息正文、成果或离线任务写入数据库。服务方仍可以看见连接元数据。公网地址允许访问通用页面，个人邀请和工作台的本机地址请只留给自己的设备。

## 检查、升级与停用

- 只检查打包可在解压后的目录执行 `.\Start-Relay.cmd --dry-run`。首次仍会下载部署工具。该模式不用当前网格，不发布或切换服务。
- 若出现 503，先访问固定地址下的 `/ready`。就绪正常时，检查两端是否能保持 WebSocket 连接、来源电脑是否休眠、是否超过 20 条并发连接。仅打开网页无法唤醒关机的电脑。
- 更新已有部署时，从新版本重新解压，使用同一台加入该网格的电脑、同一个 Cloudflare 账号和原 Worker 名称，避免把不同版本的静态文件混用。选无任务时操作，已有连接可能短暂重连。GitHub 更新发布后，自己部署的安装文件需要随之更新。
- 停用单台设备时先在工作台撤销授权。停用整个服务前，通知其他设备并完成需要的文件传输。再到 Cloudflare 的 Workers & Pages 中删除对应 Worker。此操作会中断依赖它的异地连接，不会删除已经保存到各端的文件。

参阅 [数据位置、信任边界与免费额度](https://github.com/PoesisQ/Mesh/blob/main/docs/storage.md) · [Cloudflare 的用量口径](https://developers.cloudflare.com/durable-objects/platform/pricing/)
