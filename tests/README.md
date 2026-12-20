# 验证记录与复验方法

## 3.15.4 的覆盖范围

| 检查 | 本次得到的结果 | 证据的范围 |
| --- | --- | --- |
| Python 回归 | 150 项通过 | 对话目标、状态恢复、回执、原生问答、材料、文件引用、网页、DSH、更新验证等 |
| 扩展与网页 | 后台 13 项，两个网站的本地页面样本通过 | 受控页面样本，未往真实账号提交材料 |
| Windows | 安装器自检通过。隔离安装、重复安装、入口、卸载与保留改动均通过 | 使用真实安装代码和测试用的独立路径、快捷方式与登记项，未替换日常工作台 |
| 工作台 | 已编译核心配合 Edge，鼠标与触控拖动共 160 次通过 | 6 种宽度，覆盖刷新、长按、重新排版、移出返回、取消、多指与捕获丢失。另测连接双向选择、材料和代码着色 |
| Android | APK 的 v2 和 v3 签名校验通过。Android 16 模拟器安装、配对、三次拖动和轻点通过 | 连接独立 Windows 核心，使用本机映射。没有把模拟器记成实体手机或蜂窝网络 |
| 下载码 | 文档图片、安装器绘制、未配对工作台响应、工作台实际界面四处都能解码 | ZXing 实际解码，和程序中的公共 GitHub APK 地址对比 |
| 异地服务包 | 解压版 56 份客户端与更新资源预检通过。真实本地 Worker、Durable Object、双向密文收发和下载范围通过 | 测试使用临时随机房间，未更换个人线上服务。额外检查错误房间、静态文件、APK、Windows 分块与摘要 |

这些检查只覆盖列出的环境。新的 Windows 系统、真实浏览器账号、设备厂商的后台策略、跨网条件和网站当天模型仍需单独验证。

## 一次本地回归

先按 [构建指南](../docs/build.md) 准备 Python 环境、Windows 产物及已安装的 Edge。以下均在仓库根目录运行。

```powershell
$py = (Resolve-Path .runtime/env/Scripts/python.exe).Path
$bin = (Resolve-Path dist/Mesh-3.15.4/Mesh-Core.exe).Path
$env:PYTHONPATH = (Resolve-Path src).Path
$env:PYTHONUTF8 = '1'
& $py -B -m unittest discover -s tests -p 'test_*.py'
node tests/worker315.cjs
& $py -B tests/web315.py
& $py -B tests/ui3151.py $bin
& $py -B tests/drag3152.py $bin --fixed
.\tests\installer.ps1
```

二维码复验需 JDK、ZXing 和 SDK 路径。异地转发测试需 Node.js 24 和已暂存的 web 目录或解压好的转发包。

```powershell
& $py -B tests/download.py dist/Mesh-3.15.4.exe $bin
.\cloud\Start-Relay.cmd --dry-run
node tests/relay.mjs
```

## 单独进行 Android 交互复验

[avd3152.py](avd3152.py) 会清空**测试模拟器内的应用数据**。只在一次性的 Android 16 模拟器上运行。脚本核对端口 5584、系统模拟器属性和应用版本。不要把脚本改指个人手机。先准备好带 WebView 的 API 36 模拟器，使用只读临时实例并在环境里指定 SDK 目录。

```powershell
$adb = Join-Path $env:ANDROID_SDK_ROOT 'platform-tools\adb.exe'
& $adb -s emulator-5584 install -r dist/Mesh-3.15.4.apk
$env:MESH_DISPOSABLE_AVD = 'yes'
try { & $py -B tests/avd3152.py $bin }
finally { Remove-Item Env:MESH_DISPOSABLE_AVD -ErrorAction SilentlyContinue }
```

## 改动后的最小复测

- 改对话发现或选择，跑 `test_targets3151.py`、`test_routes396.py`、`ui3151.py`。检查同名不同设备、只有网址和已归档三种输入。
- 改收发，跑 `test_queue315.py`、`test_long3101.py`、`test_recovery310.py`、`worker315.cjs`。在发送后、收件前模拟重启，确保没有误报为完成或再次提交。
- 改文件，跑 `test_bundle310.py`、`test_evidence399.py`、`test_references398.py`。对比交付清单、原件字节、权限撤销和已移动文件。
- 改更新，跑 `test_upgrades314.py`、`installer.ps1`、`download.py`、`relay.mjs`。包含版本回退、摘要不符和错误地址场景。
- 临时报告可能包含本机路径、工作台访问标记或邀请信息，保存在忽略目录。对外提交只给脱敏的现象、步骤和判定结果。
