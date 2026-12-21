# Windows 安装、窗口和卸载

转发给其他人用 [Mesh-Windows-x64.exe](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Windows-x64.exe)。它内置桌面启动器、核心程序、WebView2 连接组件、扩展目录、帮助和二维码。普通安装不依赖旁边的文件。目标机需有兼容的 Windows x64、.NET Framework 4.8 和 WebView2 Runtime。没有 Windows 发布者签名，下载后可用 [发布页](https://github.com/PoesisQ/Mesh/releases/latest) 提供的摘要核对。

<img src="../docs/images/windows.png" width="645" alt="安装 Mesh，左侧是当前用户安装，右侧是安卓下载码">

## 安装器做的事

- [Kiwi.cs](Kiwi.cs) 根据启动方式选择安装、验证、邀请加入或升级路径。安装包内的清单用于核对恢复出的文件，同版本目录有冲突时保护已有文件。`--check` 在临时目录验证并清理，不切换当前工作台。
- [Setup.cs](Setup.cs) 绘制安装界面。正常安装按当前 Windows 用户处理，可以选择桌面入口。界面中的公共安卓码只指向 GitHub 下载。
- [Remove.cs](Remove.cs) 管理当前用户的开始菜单和 Windows「已安装的应用」登记，卸载时检查已有文件与安装内容是否一致。更改过的文件、额外文件和个人配置保留。
- [Version.cs](Version.cs) 提供程序集版本信息。`Mesh-Connect.exe` 是安装器在已安装目录中的副本。使用工作台专门为另一台电脑准备的临时入网包时才需要旁边的 `Mesh.kiwi`。不要把带邀请信息的文件夹当作通用安装包分享。

## 第一次正常启动会改变什么

| 位置 | 用途 |
| --- | --- |
| `%LOCALAPPDATA%\FAM\Mesh-3.16.1` | 当前版本应用、帮助、扩展目录、程序副本 |
| `%LOCALAPPDATA%\FAM\Mesh` | 当前 Windows 用户的持久数据。多次应用升级共用它 |
| `%LOCALAPPDATA%\FAM\kiwi-native.json` 和当前用户的 Chrome / Edge NativeMessagingHosts 登记 | 让已授权的 Mesh 扩展能找到本机核心。浏览器是否加载扩展由用户另行决定 |
| `%USERPROFILE%\.codex\hooks.json` 或 `CODEX_HOME` 下的同名文件，以及 `%USERPROFILE%\.gemini\config\hooks.json` | 自动接入启用并发现对应助手时，用于登记运行通知。具体以助手支持情况及信任设置为准 |
| 用户的启动目录 | 仅在启用登录后启动时维护对应快捷方式 |

沿用 `FAM`、`Kiwi` 的路径和本机连接名是为了让老设备升级后仍能找到原配置。[FAMStart.cs](FAMStart.cs) 负责本机窗口、启动与复用后台核心。[FAMHook.cs](FAMHook.cs) 传递运行通知。[FAMWindow.cs](FAMWindow.cs) 支持部分依赖 Windows 交互桌面的操作。不能由此推断所有独立客户端都能在锁屏时操作。

## 更新或卸载

设置里的更新检查使用已配置的服务地址和签名清单。程序检查版本和摘要，等待运行中的关键操作结束后再切换。用官网下载的新版安装包手动更新时也建议先完成当前任务。浏览器若指向旧的扩展目录，需要单独更新对应目录并重载。

卸载前按需要在「设置 → 自动接入」关闭运行通知和登录启动，再点「彻底退出 Mesh」。在 Windows「已安装的应用」中选对应版本。仍被助手配置引用的通知程序会保留。浏览器登记只在仍指向该版本时移除。已加载的扩展可从浏览器的扩展管理页单独移除。卸载后多出的受保护配置、成果和项目文件不会自动删除。

[打包脚本](../build39.ps1) · [验证步骤](../tests/README.md) · [数据边界](../docs/storage.md)
