# Mesh

**把分散在不同电脑、助手和浏览器里的工作接起来。**

你让书房电脑上的 Codex 改了一份报告。出门后，它停在一个等你决定的问题上。你在手机上答完，翻到新生成的 PDF，把报告和原始表格交给 Gemini 核对。等它指出单位有误，再把意见送回原来的 Codex 对话。改动仍然落在书房电脑的项目里。

这就是 Mesh 要解决的事。每台电脑继续使用自己的文件、工具、账号和模型。Mesh 负责找到对应的对话，把选定的材料送过去，跟踪回复，让你知道下一步轮到谁。

[下载 Windows x64 安装器](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Windows-x64.exe) · [下载 Android APK](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Android.apk) · [所有版本与校验值](https://github.com/PoesisQ/Mesh/releases) · [使用指南](docs/workflows.md) · [技术架构](docs/architecture.md)

![从 Codex 拖向 Gemini，选择要连接的两段对话](docs/images/workspace.png)

## 先选一件你想做的事

| 你想做什么 | 从这里开始 | 需要什么 |
| --- | --- | --- |
| 找回上周的对话，接着改项目 | **对话** → 搜标题、项目或助手 | 运行原助手的电脑 |
| 只想看昨天交付的文件 | **成果**，或直接点聊天里的文件链接 | 已传来的副本，或在线的来源电脑与读取权限 |
| 让网页 AI 帮忙读一份报告 | **协作 → 解释一次** | 已登录的网站、官网扩展和选中的报告 |
| 让一个助手写，另一个评，再改一版 | **协作 → 来回评审** | 支持这条路线的助手、材料和轮数 |
| 从手机处理电脑上的待答问题 | **工作台 → 等你处理** | 已配对、获权的手机，电脑保持运行 |
| 决定手机能读哪些对话、能不能执行 | 来源电脑的 **设备** → 选择手机 | 由这台电脑分配权限 |

首页的五个入口用于按助手浏览。直接把一个入口拖向另一个，可以保存两段对话之间的双向连接。**连接只记住双方。** 需要发送时，再选方向、内容和这次要做的事。自动评审需要另外启动，轮数和收件人会在开始前确定。

## 第一次使用

### 1　先在一台电脑上找到自己的工作

下载 [Mesh-Windows-x64.exe](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Windows-x64.exe)，直接运行，安装后打开 Mesh。适用 Windows 10 / 11 x64，需 .NET Framework 4.8 和 [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)。常规使用不用配 Python 或 Node.js。安装器没有 Windows 发布者签名，系统可能提示未知发布者。可在 [发布页](https://github.com/PoesisQ/Mesh/releases/latest) 对照 SHA256SUMS.txt。

点「对话」，找一段已经在 Codex、Antigravity 或 DSH 里做过的工作。先读最后一条回复，点开它提到的一份文件。**只在本机使用，做到这里就够了。**

- 需要自己安装并登录要用的助手。模型、思考档位和额度沿用所接入的平台，Mesh 不附赠模型服务。
- 首次运行会为当前 Windows 用户登记浏览器连接程序，并按自动接入设置登记本地助手的运行通知。详见 [安装会改动哪些地方](launch/README.md)。
- 要把软件给另一台电脑，直接传上述 EXE 即可。对方会得到自己的工作台。你的设备授权和登录状态不会跟着安装包走。

<details>
<summary>查看 Windows 安装界面</summary>

<img src="docs/images/windows.png" width="680" alt="Windows 安装器及安卓下载码">

</details>

### 2　需要出门接着看，再连接手机

<table>
<tr><td align="center" width="202">
<a href="https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Android.apk"><img src="docs/images/android.png" width="174" alt="扫描下载最新版 Android 安装包"></a><br>
<a href="https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Android.apk">安卓手机下载</a>
</td><td>

用手机相机扫左边的码，或在手机上直接点下载。打开 APK，按系统提示安装。已有同签名旧版时选「更新」即可。

这个码可以公开转发，**只下载应用**。让手机访问电脑用的是下一步生成的私人连接码。

</td></tr>
</table>

1. **电脑点「添加设备 → 手机扫码」。** 全新安装会自动建立你的私人网格。无需注册 Mesh 或配置 Cloudflare。已有配对的电脑继续用原来的连接。
2. **手机打开 Mesh，点「扫描连接码」。** 扫电脑刚显示的码。新网格的邀请 5 分钟内有效，只能用一次。两边点开对方，核对短码，确认相同再连接。
3. 在电脑「设备」里点这部手机，打开「对话权限」。只看一部分内容可逐段分享。要用本人的手机控制电脑，可选「我的设备」。官网阅读和 DSH 权限按需开启。
4. 手机点「对话」，打开刚才电脑上的那一段。如果要验证异地访问，手机切到移动数据后再打开一份新文件。

**接第二台电脑**时，在第一台选「连接另一台电脑」，第二台选「我有邀请」，粘贴邀请。两边都自己建网格，彼此就找不到。详见 [两台电脑怎么分工](docs/workflows.md#两台电脑)。

不装应用也能用系统相机扫私人连接码，打开浏览器版。浏览器和安卓应用各自保存身份，换入口要用新码。转给朋友时只发安装包或上面的下载码，让对方在自己的电脑上生成连接码。

### 3　需要 ChatGPT 或 Gemini，再接浏览器

在**已经登录官网的电脑**上解压 [Mesh-Web-Control.zip](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Web-Control.zip)。在 Chrome 或 Edge 的扩展管理页打开开发者模式，选「加载已解压的扩展」，选中包含 `manifest.json` 的文件夹。保留该文件夹。

打开你想用的官网对话，点「Mesh · 官网执行 → 连接这段对话」。回 Mesh 搜标题，也可以粘贴完整对话网址。读取、发送材料和自动交回修改是不同的操作。[扩展权限与排错](web-control/README.md) · [官网收发指南](docs/网页收发.md)

## 已装 Mesh，怎么更新？

在要更新的设备上打开 **设置 → 软件更新 → 检查更新**。Windows 点「更新并重启」，Android 点「立即更新」，按系统提示安装。保留现有配对，无需卸载。电脑上有任务在执行时，等它结束再点更新。

官方通道每 5 分钟检查一次 GitHub 稳定版，Windows 和 Android 安装包都通过校验后一起上线。设备默认在启动时和之后约每 6 小时检查一次，也可以随时手动检查。自动检查不会主动重启设备。自建服务的更新由部署者管理。[了解发布同步](cloud/updates/README.md)

## 一次能检查结果的协作

假设你想知道一份分析报告里的数字能否从原表复算。让 Codex 先交付 `report.md` 和 `samples.csv`。在「协作 → 来回评审」选择「助手写，网页评」，选原对话和一段 Gemini 对话。第一轮把目标写具体些。

> 对照表格复算第二节的数字。指出有问题的行、列和单位。如果无法打开表格，请直接说明缺了什么。修订时保留原表，另存一份更正说明。

第一次设一轮就好。核对材料清单里有报告和表格，然后开始。回到任务详情，看本轮交了哪些文件、收到了哪条回复、原助手有没有开始修订。只传最后一条文字时，对方看不到它提到的本地路径。

<img src="docs/images/pair.png" width="570" alt="从一对已保存的对话选择发送方向或发起评审">

如果想让 DSH 和 Antigravity 合作，可用「DSH 写，助手评」。如果只需要有人讲明白一张表，选「解释一次」，不必建长期连接。各路线支持的设备和运行条件见 [场景指南](docs/workflows.md)。

## 电脑关了会怎样？文件放在哪？

| 位置 | 它承担的工作 | 关掉之后 |
| --- | --- | --- |
| Windows 工作台 | 调用本机助手，读项目，保存任务和成果，决定其他设备的权限 | 关闭窗口通常仍在后台。彻底退出、休眠或关机后，手机无法让这台电脑执行新任务 |
| 手机应用或浏览器 | 浏览、批注、发送、应答和取文件 | 电脑已经接手的任务可继续跑。手机已另存的副本仍在 |
| 已登录的 Chrome / Edge | 通过扩展读写 ChatGPT、Gemini 官网 | 官网路线需要等浏览器和登录恢复。本机助手仍能工作 |
| Mesh 公共转发或自建服务 | 提供浏览器页面、安装更新和在线加密转发 | 依靠该地址的异地连接会中断，电脑项目文件留在原处 |

每个新网格有独立的成员名单和消息通道，最多 20 台设备，包含待确认的设备。转发服务保留设备标识、凭证摘要和临时邀请信息。聊天正文和成果留在设备上，投递时经过加密转发。交给网页 AI 的材料会另外发送给对应网站。

公共服务使用共享的免费额度。高峰时可能需要稍后再试，本机工作不依赖转发。想自己管理额度和服务地址可以[单独部署](cloud/README.md)。详见[数据位置、容量和权限](docs/storage.md)和[公共转发实现](cloud/shared/README.md)。

## 使用前值得知道的几件事

- **同一段对话的写入权**由实际运行它的客户端决定。遇到独立进程占用，Mesh 可能需要等待交接。没有把握确认送达时，先核对原对话再重试。
- **远程执行具有实际影响。** 获权的设备可以让本机助手运行命令、修改项目，也可能消耗模型额度。共享给别人时请只开放需要的范围。收回授权不会擦除已下载的副本。
- **网页自动化依赖网站界面。** 账号不可用、附件未成功、指定档位无法核实时，检查任务给出的原因。保存了连接、看见旧交接记录，都不代表模型正在运行。
- **网页入口和官网扩展分工不同。** 前者让另一台设备使用 Mesh，后者连接你的 ChatGPT、Gemini。只用本地助手时两者都可省去。

## 继续阅读

| 读者 | 建议顺序 |
| --- | --- |
| 日常使用 | [按场景操作](docs/workflows.md) · [日常功能](docs/日常使用.md) · [网页收发](docs/网页收发.md) |
| 搭建和维护 | [扫码入网与隔离](cloud/shared/README.md) · [自建转发](cloud/README.md) · [数据边界与容量](docs/storage.md) · [Windows](launch/README.md) · [Android](android/README.md) |
| 给助手接工具 | [CLI 与 MCP](docs/助手接入.md) · [浏览器执行端](web-control/README.md) |
| 开发与审查 | [一次请求的完整路径](docs/architecture.md) · [后端模块](src/README.md) · [界面与阅读器](docs/frontend.md) · [构建发行](docs/build.md) · [验证记录](tests/README.md) |

[第三方组件与许可](THIRD_PARTY.md) · [报告问题](https://github.com/PoesisQ/Mesh/issues)　提交问题时请遮住私人连接码、身份信息和聊天正文。
