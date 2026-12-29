# CodeArts AIoT 智慧空间自主决策系统

面向真实开发板、传感器和执行器的端云协同 AIoT 工程。系统连接 Product Agent、华为云 IoTDA、边缘网关、WS63 节点与 OpenHarmony 中控，提供从自然语言请求、授权与任务回读，到设备状态反馈的完整软件链路。

本仓库仅包含可公开复现的源码、配置样例、工程规则与测试；不包含云端凭据、设备密钥、个人配置、签名材料、模型二进制、构建缓存或运行日志。

## 星居 JiuwenOS 演示入口

`demo/jiuwen_device_diagnostics.py` 使用 openJiuwen ReActAgent 查询实验室节点的 IoTDA 在线状态和设备影子。需要控制灯光时，`demo/jiuwen_space_agent.py` 连接仓颉 Product Agent 与 Gateway，接收操作员授权并回读结果。 [JiuwenOS 部署说明](demo/JIUWENOS.md)

## 本次补全能力

- 小星语音链路：端侧 KWS 门控、局域网 relay、华为 SIS 流式 ASR/TTS，以及手动唤醒保底入口。
- 偏好管理：保存温度、灯光、亮度与窗帘偏好；例如“我喜欢 25° 的空调”会被规范化保存为 `25 °C`。
- CodeArts 接入：将新增设备需求提交为受约束的 `PLAN_ONLY` 工程规划，保留人工审查边界。
- 运行恢复：Windows 一键启动、服务端口校验、设备上线后的安全基线恢复，以及可逆的干净工作桌面脚本。

语音模型和本地运行时的准备方式见 [`voice/README.md`](voice/README.md)；完整源码包结构与构建入口见 [`CODE_PACKAGE_GUIDE.md`](CODE_PACKAGE_GUIDE.md)。

## 码道 / CodeArts 快速上手

Windows 新机器从 clone 到第一次真实只读审计的完整步骤见
[`engineering/README.md`](engineering/README.md#5-分钟完成第一次真实-codearts-调用)。最短路径是：

```powershell
git clone https://github.com/LucianWangChn/codearts-aiot-smart-space.git
Set-Location .\codearts-aiot-smart-space
python .\engineering\scripts\validate_engineering.py
codearts --version # 必须精确为 26.8.8
# 按 engineering/README.md 完成一次项目 Skill bootstrap 和本机 secret 初始化后：
pwsh -NoProfile -File .\engineering\tools\codearts-env-launcher.ps1 -ValidateOnly
pwsh -NoProfile -File .\engineering\tools\codearts-env-launcher.ps1 -Execute
```

成功的真实调用以 `CODEARTS_ENV_LAUNCHER_PASS evidence=...` 和该目录内
`runner/harness-verdict.json` 的 `verdict: PASS` 为准，不能以模型最终文字或离线单元测试代替。
AK/SK、CLI 缓存、session export 和 raw JSONL 只留在 Git 忽略的本机目录，不进入仓库。

## 模块

| 目录 | 内容 | 状态 |
|---|---|---|
| [`book/`](book/) | 比赛目标、架构、路线与当前事实 | 持续维护 |
| [`engineering/`](engineering/) | Device Manifest、Capability/Interface Registry、通用任务/结果、Engineering Memory、Rule、Skill 与验证脚本 | 仓库项目资产软件基线及真实 CodeArts 只读 Launcher 链已验证 |
| [`hardware/`](hardware/) | 实体硬件固件、配置、构建烧录与测试 | WS63 实板已接入 IoTDA/Gateway |
| [`gateway/`](gateway/) | Python 真实 IoTDA Gateway；Node.js 离线模拟参考 | 现役实板基线闭环已验证，多设备 Runtime 为 E1；2026-08-24 云端只读 Doctor 与应用侧 MQTT 双 Topic 订阅验证通过 |
| [`agent/`](agent/) | 契约模型、Mock/Real Adapter、Planner、Tool、Memory 与场景测试 | Product Agent 四接口与 RealGatewayAdapter 已完成 localhost E1；非默认诊断 relay 10/10 软件验证，正式 Gateway/实体链待验 |
| [`harmony/`](harmony/) | OpenHarmony / ArkTS 中控 | Product Agent 四接口客户端、端侧 KWS 与局域网语音会话；模型资产与签名材料由本机部署准备 |
| [`voice/`](voice/) | 语音服务 | SIS 流式 ASR/TTS、WebSocket relay、KWS 工具与离线回归 |
| [`demo/`](demo/) | 本机运行编排 | 偏好存储、CodeArts 规划入口、服务启动/恢复脚本与测试 |

## 当前入口

```powershell
pwsh -File .\hardware\ws63\workflow.ps1 -Action Init
pwsh -File .\hardware\ws63\workflow.ps1 -Action Doctor
pwsh -File .\hardware\ws63\workflow.ps1 -Action Build
powershell -ExecutionPolicy Bypass -File .\agent\build.ps1 -Tests
powershell -ExecutionPolicy Bypass -File .\agent\run.ps1 --real-state room_node_01
$env:PYTHONPATH = ".\gateway"
python -m unittest discover -s .\gateway\tests -v
python .\engineering\scripts\validate_engineering.py
python .\engineering\scripts\project_doctor.py
pwsh -NoProfile -File .\engineering\tools\codearts-runner\internal\Test-CodeArtsAuditEvidenceUnit.ps1
python -m unittest engineering.tests.test_codearts_runner -v
python -m unittest engineering.tests.test_codearts_env_launcher -v
# 首次按 engineering/README.md 生成本机 .local/secrets/codearts.env；日常调用由 Launcher 先跑严格 Doctor，再启动真实 Runner：
pwsh -NoProfile -File .\engineering\tools\codearts-env-launcher.ps1 -ValidateOnly
pwsh -NoProfile -File .\engineering\tools\codearts-env-launcher.ps1 -Execute
pwsh -File .\gateway\run.ps1 -Action Doctor -CredentialDir <华为云凭据目录>
pwsh -File .\gateway\run.ps1 -Action Serve -CredentialDir <华为云凭据目录>
node .\gateway\tests\run.js # 无硬件时运行 Node.js 模拟参考测试
```

所有实体设备、云端凭据、签名材料与模型二进制都应在本机按模块文档配置。构建成功、接口测试通过和实体设备闭环属于不同验证层级，当前能力边界以 [`book/CURRENT_STATE.md`](book/CURRENT_STATE.md) 为准。
