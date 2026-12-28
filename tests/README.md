# 验证记录与复验方法

## 3.21.1 硬件代码阅读

运行 `python tests/hdl3211_ui.py`，在窄屏亮色和宽屏暗色环境验证 VHDL 消息、文件预览、原文保留和文本回退。可选的 `MESH_TEST_READ_CID` 指向本机已授权对话，逐条只读检查原有 VHDL 代码块，不向外发送。

## 3.21.0 阅读与额度

`test_reading321.py` 验证目录和正文分片、重复消息、授权边界、额度分期和持久化。运行 `python tests/reading321_ui.py` 会启动隔离的电脑端和已配对的移动端，用长回复逐字核对，测试点选、触控、重开、断线后恢复、撤权清屏和官网缓存。默认使用合成材料，无需登录模型。若指定本机 `MESH_READER_NATIVE_ID` 和 `MESH_READER_FIXTURE`，将从本机读取对应 Codex 记录并与含 rows 的 JSON 对照，还会核验现有用量读取。真实资料与界面截图请留在仓库外。

## 3.20.1 协作组

额外验证双机只授权一个方向、对方关闭「Mesh 助手」共享、关闭协作组远程参与、旧版客户端和离线。界面测试先让设备菜单收到一次延迟的滚动事件，再实际移动滚动容器，分别验证菜单保持和关闭。另一台电脑恢复授权后，在同一张表单点「重试」并核对设备、组名、课题。收件异常测试核对设备重新同步后提示会消失，其他连接错误仍然可见。

- `python -m unittest discover -s tests -p "test_team*320.py"` 用合成模型回执覆盖五种端点的 20 个有向组合、并行与接力、旧任务保护、官网提交不确定、原件和多轮停止。网络测试通过回环中继连接两套独立设备身份，检查权限撤回、重启、分块续传和预约到期。
- `python tests/teams320_ui.py` 用真实浏览器访问临时工作台和配对手机页面，检查口令发起、组员选择、进度、原稿、回件与停止。该测试禁用外部模型和站点。
- [avd320.py](avd320.py) 是可选的付费实测。只在下文的可丢弃模拟器上运行。它会清空模拟器的 Mesh 数据，使用当前电脑的 DSH、Codex、Antigravity 创建新对话，交付一份合成算术题。安装本次 APK 后运行 `python tests/avd320.py --live dist/Mesh-3.21.1/Mesh-Core.exe`。追加 `--relay` 会在同一电脑另启一套 Windows 客户端，通过正式托管服务新建空间并配对。试验后撤销成员，空空间可能保留。这项测试不等同于两台物理电脑。

## 3.19.0 持续评审

运行 `python -m unittest discover -s tests -p test_continuity319.py` 检查轮次、手机权限、丢包重试和停止。运行 `python tests/operator317_ui.py --dispatch-only` 用浏览器检查配对后的操作。两项都使用独立测试数据。

[avd319.py](avd319.py) 用签名 APK 和临时电脑复验配对、从第一轮自动刷新到第二轮、回看记录和从手机停止。按下文准备一次性 Android 模拟器，设置 `MESH_DISPOSABLE_AVD=yes`。脚本会清空该模拟器的 Mesh 数据。回件和跟进使用合成数据，不会触发现有对话或模型调用。

## 3.17.1 长回合恢复

运行 `python -m unittest discover -s tests -p test_progress316.py`。覆盖应用重启后补齐较早操作、并发追加、分段写入、同一次任务的后续回合、切换任务、文件替换和缺失起点。没有可靠起点时只显示近期统计。

## 3.17.0 问 Mesh 与阅读接续

`test_operator317.py` 检查密钥隔离、输入处理、返回校验、并发和撤权。`test_live3163.py` 补充本人设备、隐藏聊天和官网权限测试。`python tests/operator317_ui.py` 启动临时客户端，检查阅读接续、时间线和撤权，也可传入构建好的 Mesh-Core 路径。默认不调用模型。只有显式指定环境变量 `MESH_TEST_KEY_FILE` 指向本机密钥文件时，才会做两次可能计费的真实 API 调用，分别解析指令和总结测试用的虚构样本。请勿把密钥文件放在仓库里。

## 3.16.3 长任务同步、设备权限和空闲更新

使用 `python tests/pair3163.py dist/Mesh-3.21.1/Mesh-Core.exe` 启动两个临时 Windows 工作台，在本机回环网络上操作实际配对页，验证双向权限、重连和单向降级。不会修改当前安装的设备列表。

持续评审的回归用例在 [test_continuity319.py](test_continuity319.py)，覆盖连续十二轮、每轮重启、重复提交和停止、权限收回、草稿与已发消息分流、回复漏读后的补核。[tray319.py](tray319.py) 用 Playwright 和 Edge 在本地构造 Gemini 上传栏的不同状态，检查后台页面、用户编辑和上传错误。两组都不调用真实模型。现场验收还要逐轮比对原件、官网回复、核对依据、原 Codex 跟进记录和下一轮是否自行启动。

`test_live3163.py` 用两个独立目录和两套设备密钥测试实际加密收发。刻意漏掉一次进展、倒序送达、清空接收基准和撤销共享，验证下一次同步能补齐且不能越权。另测大日志起始时间、操作脱敏、付费模型和官网权限、访客、撤权、预约及取消更新。

## 3.16.2 长任务进展与消息时间

运行 Python 回归时会包括 [test_progress316.py](test_progress316.py)。它检查追加、截断、跨行与半个 UTF-8 字符、回合切换、末尾流式刷新、旧消息时间匹配，以及进展与正式回复的分离。

用已打包的核心运行 [ui3162.py](ui3162.py)。它在独立工作台测试 1180、390 和 320 像素三种宽度，检查进展展开和跳转、消息时间、等待接手、旧消息滚动位置和异步排版。官网时间使用离线页面样本，检查不会把正文里的日期放在作者旁边。

另有一项可选的 [Android 实验](avd3162.py)。先按下文准备一次性只读模拟器，安装同版本 APK，设置 MESH_DISPOSABLE_AVD 为 yes，并将 MESH_CHECK_THREAD 设为**愿意在模拟器上显示、当前持续有新操作的 Codex 对话 ID**。用打包的核心路径作唯一参数运行脚本。它仅在回环地址建立临时配对，单独分享该对话的阅读权，核对自动增长的操作数、时间和可展开的进展。脚本不向模型发送问题。验证结束后关闭一次性模拟器，丢弃包含对话的临时状态。

本次回归通过 170 项 Python 检查、13 个扩展后台场景、两个网站的页面样本和三种布局。Windows 核心与 Android 16 模拟器分别使用实际发布文件，读取一条运行中的对话，核对进展变化和时间。另读取一条已结束的长任务确认进展收起。未在实体手机或蜂窝网络复验本次变更。

## 3.16.1 浏览器唤醒

Python 回归共 164 项通过。新增的 9 项覆盖同名资料、授权撤回、已提交和回执不明、暂停、手动记录、冷启动、同一资料去重、失败重试和 Windows 启动参数。安装包自检、设置页保存与关闭、原有 160 次拖动、两种转发服务的本地测试及签名包读取也已通过。

`wake316.py` 在临时目录依次启动两个 Edge 个人资料，关闭再打开目标资料。使用实际的扩展后台脚本和加密任务记录，将原生消息传输替换为隔离测试端口，核对收到的资料标识、原任务 ID 和待收件状态。不会打开真实网站、修改浏览器注册或向账号发送消息。启动窗口的最小化效果和电脑锁屏后的行为需要在对应系统另测。

## 3.16.0 的覆盖范围

| 检查 | 本次得到的结果 | 证据的范围 |
| --- | --- | --- |
| Python 回归 | 155 项通过 | 对话目标、状态恢复、回执、原生问答、材料、文件引用、网页、DSH、更新验证等 |
| 扩展与网页 | 后台 13 项，两个网站的本地页面样本通过 | 受控页面样本，未往真实账号提交材料 |
| Windows | 安装器自检通过。隔离安装、重复安装、入口、卸载与保留改动均通过 | 使用真实安装代码和测试用的独立路径、快捷方式与登记项，未替换日常工作台 |
| 工作台 | 已编译核心配合 Edge，鼠标与触控拖动共 160 次通过 | 6 种宽度，覆盖刷新、长按、重新排版、移出返回、取消、多指与捕获丢失。另测连接双向选择、材料和代码着色 |
| Android | APK 的 v2 和 v3 签名校验通过。Android 16 模拟器安装、读二维码、双向核对短码、重启应用前后两次消息回执通过 | 使用发布版 APK 和 Windows 核心走公共服务，系统相册读取二维码。未用真实摄像头或运营商网络 |
| 公共转发 | 两套独立配置、两份移动端浏览器存储、再接一份 Windows 配置。实际传输 300,023 字节并核对 SHA-256，手机回信、刷新重连、撤销连接通过 | 公网部署，同一物理主机的独立进程，未迁移日常工作台。第二个网格无第一组的文件或消息 |
| 身份与隔离 | 同一设备公钥分别连接两组，另一组拒绝兑换。已用邀请再次兑换失败，未使用的码等待 5 分钟后由服务器拒绝 | 另在本地 workerd 验证身份不符、并发抢同一邀请、未确认成员范围、一个网格达到预算时另一组仍可发邀请、移除与重新接入 |
| 下载码 | 文档图片、安装器绘制、未配对工作台响应、工作台实际界面四处都能解码 | ZXing 实际解码，和程序中的公共 GitHub APK 地址对比 |
| 异地服务包 | 解压版 56 份客户端与更新资源预检通过。真实本地 Worker、Durable Object、双向密文收发和下载范围通过 | 测试使用临时随机房间，未更换个人线上服务。额外检查错误房间、静态文件、APK、Windows 分块与摘要 |

这些检查只覆盖列出的环境。新的 Windows 系统、真实浏览器账号、设备厂商的后台策略、跨网条件和网站当天模型仍需单独验证。

## 一次本地回归

先按 [构建指南](../docs/build.md) 准备 Python 环境、Windows 产物及已安装的 Edge。以下均在仓库根目录运行。

```powershell
$py = (Resolve-Path .runtime/env/Scripts/python.exe).Path
$bin = (Resolve-Path dist/Mesh-3.21.1/Mesh-Core.exe).Path
$env:PYTHONPATH = (Resolve-Path src).Path
$env:PYTHONUTF8 = '1'
& $py -B -m unittest discover -s tests -p 'test_*.py'
& $py -B tests/wake316.py
& $py -B tests/wakeui316.py $bin
node tests/worker315.cjs
& $py -B tests/web315.py
& $py -B tests/markup319.py
& $py -B tests/ui3151.py $bin
& $py -B tests/drag3152.py $bin --fixed
.\tests\installer.ps1
```

二维码复验需 JDK、ZXing 和 SDK 路径。异地转发测试需 Node.js 24 和已暂存的 web 目录或解压好的转发包。

```powershell
& $py -B tests/download.py dist/Mesh-3.21.1.exe $bin
.\cloud\Start-Relay.cmd --dry-run
node tests/relay.mjs
```

## 单独进行 Android 交互复验

[avd3152.py](avd3152.py) 会清空**测试模拟器内的应用数据**。只在一次性的 Android 16 模拟器上运行。脚本核对端口 5584、系统模拟器属性和应用版本。不要把脚本改指个人手机。先准备好带 WebView 的 API 36 模拟器，使用只读临时实例并在环境里指定 SDK 目录。

```powershell
$adb = Join-Path $env:ANDROID_SDK_ROOT 'platform-tools\adb.exe'
& $adb -s emulator-5584 install -r dist/Mesh-3.21.1.apk
$env:MESH_DISPOSABLE_AVD = 'yes'
try { & $py -B tests/avd3152.py $bin }
finally { Remove-Item Env:MESH_DISPOSABLE_AVD -ErrorAction SilentlyContinue }
```

## 只用全新配置测公共服务

日常提交先做离线回归。安装本机 Wrangler 工具后，先执行 `python tools/stage_managed.py`，执行 `node tests/managed316.mjs`。脚本用真实的本地 Worker、临时 Durable Object 存储和受控预算，结束后释放存储。

下面几项会在正式服务创建少量临时网格、消耗公共配额，仅在发布验收时手动执行。用前面设置的 `$bin`、Python 环境和 JDK，第一项还要安装 Edge 和 ZXing。最后一项只在前述一次性模拟器中运行。脚本只传合成消息和测试文件，关闭进程后服务端仍保留新建网格的设备摘要。不要把日志、个人连接码或浏览器地址放进问题报告。

```powershell
$env:MESH_HOSTED_TEST = 'yes'
try {
  & $py -B tests/live316.py $bin
  & $py -B tests/expiry316.py
  $env:MESH_DISPOSABLE_AVD = 'yes'
  & $py -B tests/avd316.py $bin
} finally {
  Remove-Item Env:MESH_HOSTED_TEST, Env:MESH_DISPOSABLE_AVD -ErrorAction SilentlyContinue
}
```

`expiry316.py` 等待真实的 5 分钟，再让服务器单独判断一张尚未使用的码是否过期。

## 检查发布与升级

使用 Node 24 运行 `node tests/releases.mjs`。测试在内存数据库中执行，验证旧版保留、下载中切换、缺件、内容不符、签名错误、降级及自建回退。加 `--release` 检查本地 `dist/github`，加 `--github` 则从公开 GitHub 发行页下载正式包并验证重组结果。

用 `python tests/check_updates.py --version 3.21.1` 检查公共服务。发布新版本时替换版本号。加 `--desktop` 可同时核对当前 Windows 桌面已配对的更新地址。测试读取两个通道的签名清单与全部安装文件，只在内存中校验，不安装、不修改设备设置。只在本机连接的是私人服务时才覆盖私人通道。

## 改动后的最小复测

- 改对话发现或选择，跑 `test_targets3151.py`、`test_routes396.py`、`ui3151.py`。检查同名不同设备、只有网址和已归档三种输入。
- 改收发，跑 `test_queue315.py`、`test_long3101.py`、`test_recovery310.py`、`worker315.cjs`。在发送后、收件前模拟重启，确保没有误报为完成或再次提交。
- 改文件，跑 `test_bundle310.py`、`test_evidence399.py`、`test_references398.py`。对比交付清单、原件字节、权限撤销和已移动文件。
- 改更新，跑 `test_upgrades314.py`、`installer.ps1`、`download.py`、`relay.mjs`。包含版本回退、摘要不符和错误地址场景。
- 临时报告可能包含本机路径、工作台访问标记或邀请信息，保存在忽略目录。对外提交只给脱敏的现象、步骤和判定结果。
