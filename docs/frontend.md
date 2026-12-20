# 界面如何复用，又在哪里分开

公共资源在 [src/web](../src/web)。Windows 的 WebView2、Android 的 WebView 和浏览器共享界面的语言与大部分代码。它们取数据、保存身份和更新的方式各有不同。

| 客户端 | 从哪里装入界面 | 谁执行请求 | 如何更新 |
| --- | --- | --- | --- |
| Windows | 核心程序内的界面资源，经本机回环访问 | 本地 API，再按需访问其他设备 | 更新 Windows 程序 |
| Android | APK 的 assets 和 Android 桥 | 移动客户端向已配对的电脑申请，保存等操作交给系统 | 同签名 APK 更新 |
| 浏览器 | 部署者的 HTTPS 网站 | 站点中的客户端使用自己的身份向电脑申请 | 重新部署静态资源，浏览器刷新并更新缓存 |

## 从界面问题找入口

| 文件 | 优先查看的行为 |
| --- | --- |
| [index.html](../src/web/index.html)、[desk.js](../src/web/desk.js) | 窗口入口、底部导航、事件绑定、核心状态和 API |
| [workspace.js](../src/web/workspace.js) | 搜索、设备与对话、保存的连接、官网目标、解释与评审 |
| [you.js](../src/web/you.js)、[you.css](../src/web/you.css) | 工作台图、助手节点、拖线、尺寸变化、主题与交互细节 |
| [flow.js](../src/web/flow.js)、[flow.css](../src/web/flow.css) | 首次连接、手机底部面板、手势、展开和退出 |
| [mobile.js](../src/web/mobile.js)、[sw.js](../src/web/sw.js) | 移动身份、网络、文件和浏览器端资源缓存、系统分享 |
| [compose396.js](../src/web/compose396.js)、[collab.js](../src/web/collab.js)、[exchanges.js](../src/web/exchanges.js) | 草稿、多选、接收者、协作操作与记录 |
| [official311.js](../src/web/official311.js)、[webjobs.js](../src/web/webjobs.js) | 官网目录、阅读、网页任务、历史记录和后续动作 |
| [reply395.js](../src/web/reply395.js)、[always.js](../src/web/always.js) | 待答问题、批准、运行策略 |
| [dsh312.js](../src/web/dsh312.js)、[updates314.js](../src/web/updates314.js) | DSH 会话、运行状态及应用更新 |

### 为什么拖一条线要专门测试

一个节点既能点开对话，又能当作拖拽起点。手指按下时需要记住指针编号，保持捕获，超过移动阈值后才进入连线。拖动经过文字、图标、装饰线或其他节点时，靠当前坐标判断目标。状态推送会更新计数和布局，不能让一次普通刷新把正在进行的手势清掉。结束时要区分有效松手、取消和普通点击，避免同时打开两个界面。

验证脚本 [drag3152.py](../tests/drag3152.py) 测试多宽度和刷新时机。[avd3152.py](../tests/avd3152.py) 使用独立 Android 模拟器上的真实应用手势。改动节点间距、动画或刷新策略后，两条路径都值得复跑。

## 一份文件是怎样打开的

1. [reader39.js](../src/web/reader39.js) 解析消息、代码围栏、链接和点击意图。Markdown、公式和代码着色在本地处理。检查彩色代码时也要核对复制得到的原文。
2. [materials.js](../src/web/materials.js) 与 [preview311.js](../src/web/preview311.js) 按实际材料和类型选择展示或保存。PDF 通过随包的 PDF.js 及 worker 翻页。Office 预览取可读内容，精确排版仍交给原软件。
3. HTML 的 [viewer398.html](../src/web/viewer398.html) 在隔离页面展示。页面可以运行受限的交互代码，网络、父页面与本地文件访问受约束。要另取资源，由已授权的来源端根据入口文档和依赖清单处理。
4. 本地打开文件不等于发给助手。用户选「保存到设备」时才请求系统另存。外发要经材料选择和任务调度。

## 修改资源后的检查

打包会复制这个目录，避免在这里放日志、截图或额外的说明文件。增加资源时同步 [部署清单](../cloud/deploy.mjs)、浏览器缓存列表和版本、[桌面静态服务](../src/main.py) 的资源策略，以及 Android 路径处理。重新生成云端目录，不要把编辑器缓存带上去。更新第三方组件还需核实 [许可声明](../THIRD_PARTY.md)。

[模块导览](../src/README.md) · [从源码构建](build.md) · [回归验证](../tests/README.md)
