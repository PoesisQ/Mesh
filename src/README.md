# 桌面核心源码地图

从 [main.py](main.py) 的 `main` 开始。它处理命令行模式、浏览器本机通信和常规工作台启动。`Server.api` 负责本地 HTTP 边界，授权后的操作再分派给网格节点、任务调度和各专用模块。

文件名中的数字标记模块最初进入工程的阶段。例如 `review397.py`、`evidence399.py` 和 `delivery310.py` 共同参与同一条评审链。不要按数字大小挑一份当作最新实现。

## 长对话和额度记录

- [reading321.py](reading321.py) 先返回有序目录，再按指纹和版本号取消息片段。同一条消息重复出现也有独立的位置。远程读取沿用设备的会话授权，翻页时复查。来源端只在内存中保留有限的读取缓存。
- [web/reading321.js](web/reading321.js) 根据提问分轮，正文只渲染当前阅读窗口。前插或回收相邻轮次时以可见消息为锚点。[web/mobile.js](web/mobile.js) 分开处理链路中断和明确撤权。前者可保留个人设备已经打开的画面，后者清空视图。恢复页面使用本机加密书签，不重放命令。
- [quotas321.py](quotas321.py) 将 [usage313.py](usage313.py) 的额度快照分系列写入本机加密记录，按保留期裁剪。趋势图按时间分桶保留极值，明细按原始变化分页。

## 设备、配置和传输

| 找什么 | 进入哪个文件 | 关键责任 |
| --- | --- | --- |
| 设备从启动到上线 | [fabric.py](fabric.py) | `Node` 管全局配置、转发和联系人，`Contact` 对应设备，`Edge` 处理设备间操作 |
| 授权后能看到什么 | [library392.py](library392.py) | 逐段、目录只读、本人控制等授权及其撤回。官网阅读另见 `webread311.access` |
| 本地数据 | [desk.py](desk.py) | `Desk` 维护聊天、档案与投递，`Vault` 存取受保护数据，事件循环串行处理变更 |
| 界面多处同时编辑 | [workbook.py](workbook.py) | 合并不同工作台窗口的独立改动，避免较旧视图覆盖全部数据 |
| 私网和离线媒介 | [wire.py](wire.py)、[nearby.py](nearby.py) | 共享编码和标识，直连证书核对、特定网卡临时发现、目录通道 |
| 第二台电脑首次加入 | [rendezvous33.py](rendezvous33.py) | 临时交接文件与分开传达的口令，验证后进入正常配对 |
| 新用户扫码入网 | [managed316.py](managed316.py)、[移动端](web/mobile.js)、[公共转发](../cloud/shared/README.md) | 新建网格、邀请与入网凭证、按网格隔离、到期和移除设备 |
| 自管 WebSocket 转发 | [switchboard.py](switchboard.py) | Python 转发实现。Cloudflare 版本见 [Worker](../cloud/worker.mjs) |
| 大文件 | [transfers.py](transfers.py)、[storage35.py](storage35.py) | 协商分块、检查偏移和摘要、磁盘余额与用户额度、清理临时状态 |
| 本机选文件 | [desktop38.py](desktop38.py) | 允许当前电脑选择文件，维护本地传输。远端不直接调用本机文件选择器 |

## 目录、运行与提问

| 功能 | 代码入口 | 建议阅读顺序 |
| --- | --- | --- |
| 发现项目 | [catalog36.py](catalog36.py)、[projects394.py](projects394.py)、[history37.py](history37.py) | 扫目录元数据，补项目标签，打开时读历史，执行前核实工作目录 |
| 原生请求 | [native.py](native.py) | `install` 寻找可执行文件，`read_codex` 与 `read_agy` 读会话，`run_turn` 分派回合 |
| 所有者设置 | [owner34.py](owner34.py) | 读取执行策略、工作目录、运行容量、模型和控制器。`native`、`project`、`ask`、`owner` 对应不同授权方式 |
| 共享 Codex 服务 | [shared34.py](shared34.py)、[proxy36.py](proxy36.py) | `Router` 区分本机服务和其他已接入服务，按线程定位实际持有者。代理处理协议帧 |
| 独立 Codex | [ownership37.py](ownership37.py)、[writer393.py](writer393.py)、[recovery310.py](recovery310.py) | 追踪回合，匹配设置，确认本条提交及后续回执。恢复路径不能随意重发 |
| 运行通知 | [bridge35.py](bridge35.py)、[hook35.py](hook35.py) | 注册与识别助手支持的通知，接收运行节点、结束和控制结果 |
| Antigravity | [headless37.py](headless37.py)、[native.py](native.py) | 同一个 ACP 客户端跟踪请求与取消。另有 [window36.py](window36.py) 面向可交互的原生窗口 |
| 回答与批准 | [decisions395.py](decisions395.py) | `Inbox` 绑定原请求，跟踪有效性，把答案送回原通道 |
| DeepSeek Harness | [dsh312.py](dsh312.py) | `Manager` 选择 Windows 或 WSL，`Host` 管理每个运行环境、队列、会话和附件 |
| 用量 | [usage313.py](usage313.py) | 区分服务报告的额度和本机估算，不把账号原始对象传给远端 |

## 交付和协作

3.20 的协作组将任务的发起、材料传输、模型执行和收件分开实现。要从「问 Mesh」跟到实际执行，按下面的顺序读。

1. [pilot317.py](pilot317.py) 将明确的组队指令交给 [team_intent320.py](team_intent320.py)。课题、带引号的标题和调度口令分开解析。
2. [team_endpoints320.py](team_endpoints320.py) 在每台执行电脑上解析名字，核对对话身份、设备权限和占用。选中的原生项目只在归属电脑本地解析路径。
3. [teams320.py](teams320.py) 保存组别、任务、轮次和每步的来源。读 `launch` 看如何防止重复启动，读 `next_stage` 看并行评审和顺序接力，读 `tick` 和 `execute` 看恢复过程。
4. [team_material320.py](team_material320.py) 从已提交的回执组成材料。大文件单独存放，查看交接详情时只需读取正文和附件摘要。
5. [team_worker320.py](team_worker320.py) 在成员所在电脑上核验授权、接收分块，分别调用原生助手、DSH 和官网执行器。网页任务沿用同一套浏览器租约和收件检查。
6. [web/team320.js](web/team320.js) 和 [web/team320.css](web/team320.css) 共用一套手机和桌面界面。验收入口见 [测试说明](../tests/README.md)。

- [pilot317.py](pilot317.py) 负责本机凭据、意图解析与只读总结。密钥和接续位置分开写进 Vault。密钥只传给固定的 OpenAI Responses 接口，禁用重定向，发送时设置 `store=false`。意图模式通过 [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) 限定字段，另在宿主机复核字段、枚举和待发原文。总结模式只返回文本。客户端 [pilot317.js](web/pilot317.js) 从当前授权目录解析目标，复用原生编辑器、回合控制和网页交接。模型没有任意 API、命令或文件入口。
- 远程请求走 `native34` 的临时回执。设备必须具备本人控制权限，提供密钥的电脑还需允许共享。请求发出前和结果返回时均核验授权与版本。网络超时不会自动重发付费请求。时间线单独检查官网连接的读写权限，传回状态和数量，接续位置按可见目录过滤。

- [reader39.py](reader39.py) 处理本机显式点击与安卓下载入口。[references398.py](references398.py) 按远端设备、原对话、引用和权限选择文件。两者的文件读取范围需要分别测试。
- [parcels.py](parcels.py) 记录成果版本和投递。[bundle310.py](bundle310.py) 形成文档依赖图。[delivery310.py](delivery310.py) 准备适合网页阅读的原件、索引和图版。[evidence399.py](evidence399.py) 把材料同指定助手修订关联。
- [webread311.py](webread311.py) 负责官网阅读。[webhistory3102.py](webhistory3102.py) 只查本机 Mesh 的交接历史。这两个模块回答的是不同问题。
- [webjobs.py](webjobs.py) 存单据、材料、阶段与恢复规则。[automation34.py](automation34.py) 的 `lanes315` 按浏览器配置与目标网址排队，`progress315` 说明原因，`browser` 对接扩展，`run` 安排后续执行。
- [host34.py](host34.py) 是浏览器 Native Messaging 入口。[webcli.py](webcli.py) 和 [webmcp.py](webmcp.py) 让助手从命令行或 MCP 使用同一套任务。参见 [接入例子](../docs/助手接入.md)。
- [review397.py](review397.py) 推进官网评审计划，[rounds313.py](rounds313.py) 保存 DSH 多轮任务的调用前后状态，[panel.py](panel.py) 协调多位评审及汇总。

## 启动、更新和修改建议

[resident.py](resident.py) 管理 Windows 登录启动。[upgrade314.py](upgrade314.py) 检查签名、版本、磁盘、运行中的工作和更新文件。[mesh-release.pub](mesh-release.pub) 是验证更新使用的公钥。它不具备签发能力。

增加新功能时先决定操作所在的边界。读取用户选择的本地文件从本机接口进入，远端请求经过联系人授权，网页操作经浏览器侧规则和回执。给长任务增加阶段时，至少覆盖断线、重复提交、原请求失效、重启恢复、撤权和只读显示。

[架构全图](../docs/architecture.md) · [前端](../docs/frontend.md) · [测试](../tests/README.md)
