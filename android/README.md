# Android 客户端

手机切回前台时保留原页面，只在链路失效时重连。安卓回收应用后，Mesh 尝试按本机加密书签找回上次看的对话和位置。恢复需要来源电脑在线，不会自动发送草稿。详见[读长对话](../docs/日常使用.md#读长对话)。

<a href="https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Android.apk"><img src="../docs/images/android.png" width="190" alt="公开下载码"></a>

[直接下载 APK](https://github.com/PoesisQ/Mesh/releases/latest/download/Mesh-Android.apk) · [二维码图片](../docs/images/android.png) · [校验值](https://github.com/PoesisQ/Mesh/releases/latest)

1. 用系统相机扫上面的码。打开下载的 APK，按系统提示允许当前来源安装。已有官方同签名版本时选择更新，保留手机上的配对资料。无需 USB 调试。
2. 电脑在「添加设备」选「手机扫码」。全新安装会自动开通私人网格，设备加入码只用一次，5 分钟后过期。已有网格仍走原地址。打开 Android 应用，点「扫描连接码」，扫电脑生成的私人邀请。也可以从相册选码或粘贴邀请。
3. 核对两端显示的短码，两边都确认。电脑在「设备」中选择手机，按需要设置「对话权限」、官网阅读或 DSH。手机点「对话」并选来源电脑。
4. 验收时先打开一段认识的历史消息，点一份 PDF，翻到第二页。再试切换网络。未授权时无法看到全部目录，重新安装无法改变电脑上的授权。

## 实现

- [AndroidManifest.xml](AndroidManifest.xml) 标识 `dev.meshdesk.kiwi`，版本 3.21.1 / 3211，最低 API 26，目标 API 36。使用当前系统 WebView，网络和加密能力还受实际 WebView 版本影响。
- [Kiwi.java](Kiwi.java) 托管本地资源、处理返回手势和原生文件交互。[android39.js](android39.js) 在应用环境中连接这些能力。网页和应用各自保留身份。Android 使用 `appassets.androidplatform.net` 的本地资源来源，界面来自 APK。
- [Finder.java](Finder.java) 使用 ZXing 识别相机或图片中的二维码。相机是可选能力，不影响粘贴邀请。无须为下载应用授予读取全部目录的权限。
- [Upgrade314.java](Upgrade314.java) 读取已配置服务的签名更新信息，检查版本、摘要、包名和签名身份，通过 Android PackageInstaller 请求安装。系统可能要求你确认，遇到不同签名不要先把旧应用卸载。
- [build.ps1](build.ps1) 复制公共前端和验证公钥，注入 Android 桥，编译资源和 Java，生成 DEX，执行对齐、签名和复核。构建细节见 [源码构建](../docs/build.md)。

## 连接问题

能打开网页但应用没有设备时，先确认之前是不是只在浏览器配对。能看到设备却没有对话时，核对电脑授予的是这一个应用身份，查看设备筛选。网络切换后无法连接时，确认两端能访问同一 HTTPS 地址并允许 WSS，电脑没有休眠或彻底退出。

手机可以锁屏离开已经交给电脑的任务。手机本地尚未发送的队列、取文件和回传操作受系统后台限制，必要时回到应用等待恢复。
