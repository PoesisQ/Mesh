# 从一个干净目录构建发行文件

以下以 Windows x64、PowerShell 7、CPython 3.12 为基线。只使用 Mesh 时请直接下载 [发行包](https://github.com/PoesisQ/Mesh/releases/latest)。构建不会继承发布者的 Android 签名或更新签名。正常运行不需要这些私钥。

## 目录与依赖

```powershell
git clone https://github.com/PoesisQ/Mesh.git
Set-Location Mesh
py -3.12 -m venv .runtime/env
$py = (Resolve-Path .runtime/env/Scripts/python.exe).Path
& $py -m pip install -r requirements-dev.txt
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Resolve-Path src).Path
& $py -B -m unittest discover -s tests -p 'test_*.py'
```

[运行依赖](../requirements.txt) 包括 aiohttp、cryptography、segno、wsproto、h11、Pillow 和 zstandard。最后一项用于按需核实已压缩的 Codex 回合。[开发依赖](../requirements-dev.txt) 再增加 PyInstaller 和 Playwright。图形测试使用已安装的 Edge 浏览器。生成的程序、私钥、本地会话、日志和工作目录都不应该进 Git。

| 目录 | 放什么 |
| --- | --- |
| `src`、`src/web` | 桌面核心和三端公共页面 |
| `launch`、`android` | Windows 原生窗口与安装器，Android WebView 和系统能力 |
| `web-control`、`extension` | 当前官网扩展及旧版兼容扩展 |
| `brand`、`media` | 品牌资源和早期 FAM 私网操作演示。视频里有旧菜单，当前操作以 README 为准 |
| `cloud`、`tools` | 可独立部署的转发服务和本地发布工具 |
| `.runtime`、`dist`、`cloud/web` | 构建中间文件、产物和部署暂存区，默认不纳入版本管理 |

## Windows

需要 Windows 的 .NET Framework 4.x 编译器和 WPF 引用。第一次构建从 NuGet 取得脚本指定的 WebView2 SDK，校验压缩包摘要。使用干净的检出目录，脚本会拒绝在已经包含同版程序的目录上覆盖构建。

```powershell
$env:MESH_BUILD_PY = $py
.\build39.ps1
$package = (Resolve-Path 'dist/Mesh-3.21.1.exe').Path
$result = Start-Process -FilePath $package -ArgumentList '--check' -Wait -PassThru -WindowStyle Hidden
if ($result.ExitCode -ne 0) { throw "Installer self-check failed" }
.\tests\installer.ps1
```

构建从 [build39.ps1](../build39.ps1) 进入。它编译 C# 组件，用 PyInstaller 将桌面服务、Web 资源和发布公钥封装成 Mesh-Core，复制扩展、说明与第三方声明，最后把校验清单和文件压进单个安装器。公开发布用外层 EXE，展开目录主要用于复验。安装器校验和应用内签名清单各有用途，均不能替代 Windows Authenticode。

## Android

需要 JDK（含 `javac`、`keytool`、`jar`）、Android SDK Platform 36、Build Tools 36.0.0 和 [ZXing Core 3.5.3](https://repo.maven.apache.org/maven2/com/google/zxing/core/3.5.3/core-3.5.3.jar)。在 SDK 根目录另存为 `zxing.jar`，脚本会核对 SHA-256。Android 应用使用相同的 `src/web`，不用启动开发服务器。

```powershell
$sdk = $env:ANDROID_SDK_ROOT
if (-not $sdk) { throw 'Set ANDROID_SDK_ROOT to the Android SDK directory' }
$sign = Join-Path $env:LOCALAPPDATA 'Mesh-Dev\Signing'
.\android\build.ps1 -sdk $sdk -sign $sign
& java -jar "$sdk/build-tools/36.0.0/lib/apksigner.jar" verify --verbose --print-certs dist/Mesh-3.21.1.apk
```

首次开发构建会在指定的独立签名目录准备 `Kiwi.p12` 和 Windows 当前用户保护的 `Kiwi.dpapi`。保留自己的签名材料，永远不要放进仓库、网盘分享包或截图。开发签名和发布签名不同，不能直接覆盖已有正式安装。测试请使用独立模拟器。发布方还应保留应用 ID 与签名身份，递增 `versionCode`。

## 浏览器扩展与转发

扩展目录可直接加载，详见 [扩展说明](../web-control/README.md)。开发时修改文件后在扩展管理页重新加载，核对版本和授权。Node.js 24 与 npm 用于部署和测试转发服务。

```powershell
& $py -B tools/stage_web.py
.\cloud\Start-Relay.cmd --dry-run
node tests/relay.mjs
```

以上从源文件准备通用客户端，试打包，再在本机启动隔离的 Worker 与 Durable Object。第一次会下载工具，未使用个人房间，不实际发布。部署时另见 [cloud/README.md](../cloud/README.md)。源码单独部署的网页可以转发，若要让内置更新通道提供官方二进制，直接使用发布页对应版本的 `Mesh-Relay.zip`。

## 公共转发的本地复验

安装 [Cloudflare 工具](../cloud/README.md) 后，在仓库根目录执行以下两步。测试在临时目录启用本机 Worker，不需要向任何人的网格发送数据。

```powershell
& $py -B tools/stage_managed.py
node tests/managed316.mjs
```

新装用户不用做这一步。两个 Worker 的域名、绑定和发布目录不同。公共服务的发布顺序见[维护说明](../cloud/shared/README.md)。安装包中的官方地址由 `src/managed316.py` 与 `src/web/mobile.js` 共同指定。

## 发布者专用

1. 在干净的发布目录更新 [应用版本](../src/upgrade314.py)、Windows 安装目录和程序集版本、Android 清单与版本码、前端缓存号、[Worker 的 APK 别名](../cloud/worker.mjs)、测试期望和发布说明。对照 `release314.py` 的默认版本。浏览器扩展有独立版本。
2. 核对桌面和安卓产物，运行 [回归验证](../tests/README.md)。第一次生成网站目录用 `tools/stage_web.py`。`--refresh` 只刷新界面，可能保留先前的二进制块，正式发布更适合全新暂存目录。
3. 只有持有对应密钥的维护人才能签发当前发布渠道的更新。在本机用 `release314.py --publish` 生成包、分块与签名清单。这个命令只写本地文件，不推送 GitHub，也不会更新现有的 Cloudflare 部署。已有公钥时不要重新初始化密钥。
4. 再运行 `tools/package.py`。它验证签名清单、两个安装文件、各分块、网页与扩展文件，并把发布物放进 `dist/github`。用新解压的服务包复验，运行 `node tests/releases.mjs --release`。对外上传这个目录里的六件发布物，源码通过 Git 标签分发。
5. 先发布草稿，核对标签与文件名，确认后设为 GitHub 最新稳定版。按 [GitHub 最新发布链接规则](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases) 保持下载名称不变。回下载并比较所有文件的摘要，实际解码公开二维码，避免指向登录页、旧文件或私人邀请。
6. [官方更新服务](../cloud/updates/README.md)会自行发现稳定版并同步，通常在下一个 5 分钟周期内开始。运行 `node tests/releases.mjs --github` 和 `python tests/check_updates.py --desktop` 核对 GitHub、公共通道及本机已连接的通道。三处核对一致后再通知用户。今后更新服务端程序时，按官方部署说明保留更新绑定。独立自建部署不受影响。

```powershell
& $py -B release314.py --publish --version 3.21.1
& $py -B tools/package.py
Expand-Archive -LiteralPath dist/github/Mesh-Relay.zip -DestinationPath .runtime/release-check
.\.runtime\release-check\Start-Relay.cmd --dry-run
node tests/relay.mjs .runtime/release-check
```

自建发行渠道时需使用独立的包标识、更新公钥、Android 签名、下载地址和二维码，并同步测试。不要让二次发行包误导用户下载其他发行方的应用。重新构建的压缩时间、签名和工具版本会影响字节，验收时区分功能复验与原发行文件的 SHA-256 核对。
