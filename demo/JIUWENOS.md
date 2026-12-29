# 星居 JiuwenOS 部署说明

星居 JiuwenOS 面向教学实验室的设备互联，提供云端只读诊断和带人工授权的灯光控制。

## 独立运行设备诊断

设备诊断只需要 Python 3.11–3.13、支持工具调用的 OpenAI 兼容 HTTPS 模型服务，以及有设备查询和影子读取权限的 IoTDA 应用侧账号。Windows PowerShell 在仓库根目录执行。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r demo/requirements-jiuwen.txt -r gateway/requirements-iotda-sdk.txt
New-Item -ItemType Directory -Path .local/gateway -Force
Copy-Item gateway/config.example.json .local/gateway/config.json
```

在本机配置中填写 IoTDA endpoint、项目 ID、实例 ID、云端设备 ID、产品 ID 和服务 ID。由本机安全环境注入 `HUAWEICLOUD_ACCESS_KEY_ID`、`HUAWEICLOUD_SECRET_ACCESS_KEY`、`JIUWEN_MODEL_API_KEY`、`JIUWEN_MODEL_BASE_URL` 和 `JIUWEN_MODEL`。

```powershell
.\.venv\Scripts\python.exe -m demo.jiuwen_device_diagnostics
```

输入“请核对实验室灯光节点是否在线，并区分当前设备状态与设备影子。”CLI 显示工具调用结果和自然语言诊断。输入 `/exit` 退出。

## 运行环境

- Windows 和 PowerShell。仓颉 1.0.0、stdx 1.0.0.1，按 [仓颉 Agent 安装说明](../agent/README.md) 准备编译器与标准扩展库。
- Python 3.11–3.13。实测开发环境为 Python 3.12 和 openJiuwen agent-core 0.1.23.post1。[openJiuwen agent-core](https://github.com/openJiuwen-ai/agent-core)
- 支持原生工具调用的 OpenAI 兼容 HTTPS 模型服务。评委或部署者需要有权使用模型。
- 实机体验需要已授权且在线的 WS63 灯光节点、对应 IoTDA 项目、应用侧 MQTT 和设备映射。配置见 [Gateway 运行说明](../gateway/README.md)。此演示不需要重新烧录、改物模型或新建云设备。

## 启动

从仓库根目录执行以下命令。仓颉环境初始化和 IoTDA 本机配置按照前述模块文档完成，访问凭据由部署者注入相应进程。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r demo/requirements-jiuwen.txt -r gateway/requirements.txt
.\agent\build.ps1 -SkipRun
```

Gateway 使用 `agent` 控制权模式并仅监听本机。先完成只读 Doctor，确认目标设备和凭据可用，再在一个终端启动 Gateway。

```powershell
$env:Path = "$(Join-Path (Get-Location) '.venv\Scripts');$env:Path"
.\gateway\run.ps1 -Action Doctor -Config .local/gateway/config.json
.\gateway\run.ps1 -Action Serve -ControlOwner agent -Config .local/gateway/config.json
```

Gateway 默认使用 IAM 认证。如果部署账号使用华为云 AK/SK，可为设备运行接口启用官方 SDK。安装 `gateway/requirements-iotda-sdk.txt`，设置 `GATEWAY_IOTDA_AUTH=sdk`，由部署环境注入 `HUAWEICLOUD_ACCESS_KEY_ID` 和 `HUAWEICLOUD_SECRET_ACCESS_KEY`。使用已有 IoTDA 项目 ID、实例 ID 和授权设备映射。应用侧 MQTT 配置仍独立，使用 `IOTDA_APP_ACCESS_KEY` 和 `IOTDA_APP_ACCESS_CODE`。本次使用 SDK 通过只读 Doctor，目标设备当时离线。

第二个终端启动仓颉 Product Agent。`JBG_AGENT_API_TOKEN` 和 `GATEWAY_API_TOKEN` 是两个不同的本机服务访问凭据，分别由调用双方共享。

```powershell
$env:JBG_GATEWAY_BASE_URL = "http://127.0.0.1:8787"
.\agent\run.ps1 --serve
```

第三个终端配置 `JIUWEN_MODEL_BASE_URL`、`JIUWEN_MODEL`、`JIUWEN_MODEL_API_KEY` 与同一 `JBG_AGENT_API_TOKEN`，启动对话入口。设备 ID 采用部署者授权的逻辑 ID。

```powershell
.\.venv\Scripts\python.exe -m demo.jiuwen_space_agent --device room_node_01
```

输入 `现在灯亮了吗？` 可获取设备快照。输入 `请把灯打开` 可看到待授权任务。操作员核对设备和动作后输入 `ON`，其他输入按拒绝处理。终态由 Product Agent 返回。可用 `请把灯关掉` 体验对应的 `OFF` 授权。按 Gateway 原有停止流程确认停止与现场控制模式恢复，再结束体验。

## 调用链和边界

- openJiuwen ReActAgent 根据自然语言选择 `read_light_state` 或 `prepare_light_change`。后者只向 Product Agent 申请任务。
- 人工确认发生在 CLI。Product Agent 校验调用身份和待授权任务，再按已有 Planner、Policy、Tool 和 Gateway 运行，最后返回回读结果。
- CLI 报告任务 ID、终态、设备可用性、状态序号及回读年龄。网络异常时按任务 ID 查询，不重复提交授权。离线或过期状态以原系统反馈为准。
- openJiuwen 默认写入本地 `logs/`。这些运行日志已设为 Git 忽略，评审证据使用脱敏后的任务字段。
- 原有鸿蒙界面、星闪固件和工程 Skill 属于项目基线。本入口只覆盖 CLI 灯光场景，调用的是 agent-core 的单 Agent 能力。

## 验证

设备诊断通过真实模型和 IoTDA 云端设备接口运行。仓颉 Product Agent 本机黑盒测试和九问 CLI 联调覆盖灯光状态读取、拒绝授权以及批准后回读。控制联调环境使用本地测试网关。
