# Windows 和 Android 的正式更新

设备在「设置 → 软件更新」查看自己所连服务提供的版本。官方公共服务和维护者原有的私人服务都读取同一份已校验的发行文件。设备仍通过各自的地址检查更新，原有连接与配对保持不变。

## 发布一次，两个通道生效

1. 按[发布流程](../../docs/build.md)准备六件发行文件。确认 Windows 和 Android 版本一致，Android 的版本码递增。签名私钥只用于本地签发。
2. 将完整的 GitHub Release 设为最新稳定版，标签使用 `v主版本.次版本.修订号`。普通提交、草稿和预发布不会推送。每次修订使用新版本号。同一版本覆盖上传不会替换已经生效的包。
3. 云端在首次访问时启动[周期检查](worker.mjs)，之后每 5 分钟访问一次 [GitHub 最新发布](https://github.com/PoesisQ/Mesh/releases/latest)。即使维护者电脑关机，定时检查也会继续。出现网络问题时保留当前版本，下一轮重试。
4. 从 `Mesh-Relay.zip` 读取 `web/stable314.bin`，用客户端内置的同一把[发布公钥](../../src/mesh-release.pub)验证。核对标签、版本及两个平台的大小限制，再分别下载 `Mesh-Windows-x64.exe` 和 `Mesh-Android.apk`，按签名清单校验字节数与 SHA-256。仅访问固定仓库和 GitHub 下载域名。
5. 两份文件都通过后才会[切换可见版本](store.mjs)。新版本准备期间，旧版仍可下载。安装器仍会自行验证下载内容。Windows 中途遇到发布换版导致校验失败时，保留现有程序，重新检查即可。
6. 维护者用 `node tests/releases.mjs --github` 核对 GitHub 原件，在连接原私人服务的电脑上运行 `python tests/check_updates.py --desktop` 回读两条线上通道。可用 `--version` 指定预期版本。设备默认约每 6 小时检查，想立即使用可点「检查更新」。

这条流程只发布 Windows 和 Android 客户端。浏览器扩展、网页界面、转发逻辑和数据库迁移有各自的部署步骤。独立自建服务默认仍提供部署者随包放入的更新文件。

## 数据、流量和排错

[转发入口](../channel.mjs)只向更新服务请求更新清单、某个 Windows 分块或 Android 安装包。原始设备地址、请求头、网格编号和私人下载路径不会传入更新服务。该服务没有公开管理接口。它不需要 GitHub 写权限，也不需要用户设备提供 Cloudflare 凭证。

签名清单和安装文件存放在单独的 Cloudflare Durable Object 中。文件以 1 MiB 分段读写，Windows 仍按每块 20 MiB 下载。切换版本时保留前一代，下一版到来前清理。以 3.16.0 为例，一代约 40.2 MiB。这个存储只放公开软件包和同步状态，消耗同一 Cloudflare 账号的免费资源。[官方计量说明](https://developers.cloudflare.com/durable-objects/platform/pricing/)

| 读取更新清单的响应头 | 含义 |
| --- | --- |
| `X-Mesh-Feed: updated` | 最近一次检查完成了换版 |
| `X-Mesh-Feed: current` | GitHub 稳定版与已生效版本一致 |
| `X-Mesh-Feed: bundled-…` | 更新服务正在启动或暂时不可用，当前提供部署时随附的签名包 |
| 其他状态 | 最近一次同步未完成。检查发行文件、签名和版本，再看下一次回读结果 |
| `X-Mesh-Checked`、`X-Mesh-Version` | 最近一次检查的 UTC 时间与实际提供的版本 |

## 首次启用或修改服务程序

面向官方部署维护者。日常发布桌面和安卓新版无需再次执行。用已配置发布工具的 Windows 账号，在仓库根目录准备好签名包及 `dist/github`。将 `$privateName` 设为现有私人 Worker 名称。以下命令默认只在本地检查。正式部署时按顺序在命令末尾加 `--deploy`。

```powershell
python tools/deploy_official.py updates
python tools/deploy_official.py shared
python tools/deploy_official.py private --private-name $privateName
```

首次接入时先部署更新服务，再接公共服务，核验后接私人服务。部署脚本会在临时配置中增加跨服务绑定，私人服务保留已有远端参数。不要把私人网格编号提交到仓库。若今后连接服务使用基础配置直接部署，更新绑定会丢失，需重新使用上面的入口。
