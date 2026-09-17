# 参赛作品源码包说明（Code Package Guide）

> 作品：端云协同 AIoT 智能家居中枢 —— 一个 Agent · 两个闭环
> 本包包含全部业务源代码与工程文档，可用于复现与验证。
> 注意：本包**不含任何凭据/密钥/Token**（此类内容存放于仓库外 `.local/` 或环境变量），部署前请按各模块文档准备。

## 1. 模块地图
| 目录 | 内容 | 关键入口 |
|---|---|---|
| `agent/` | Product Agent（Cangjie）：四接口 requests/authorizations/tasks/snapshot、授权门、Planner/Tool/Memory、RealGatewayAdapter | `agent/build.ps1 -Tests`、`agent/run.ps1` |
| `gateway/` | Python 边缘网关：IoTDA MQTT 接入、状态聚合、control_owner 权限守卫、命令路由、HTTP/SSE Agent API | `gateway/run.ps1 -Action Serve -CredentialDir <外部凭据目录>`；依赖见 `gateway/requirements.txt` |
| `harmony/` | OpenHarmony（ArkTS）中控 Stage/HAP 工程：设备看板、Agent 对话、任务与授权（仅消费 Agent 四接口） | DevEco 打开；依赖见 `oh-package.json5` |
| `voice/` | 小星语音链路：端侧 KWS 工具、SIS 流式 ASR/TTS 与局域网 WebSocket relay | `python -m voice.doctor`；模型、凭据与 SDK 仅放 `.local/` |
| `demo/` | 本机运行编排：偏好存储、CodeArts `PLAN_ONLY` 入口、启动恢复脚本 | `demo/start_xingju_ai.ps1` |
| `hardware/` | WS63 星闪固件（ROOM_NODE/ENV_NODE profile）：PIR/灯/传感器、SLE 链路、IoTDA MQTT | `hardware/ws63/workflow.ps1 -Action Build` |
| `engineering/` | CodeArts 工程底座：Device Manifest / Capability-Interface Registry / Schema / Validator / Doctor / Engineering Memory / 模板与校验 | `python engineering/scripts/validate_engineering.py`；依赖见 `engineering/requirements.txt` |
| `.codeartsdoer/` | CodeArts 智能体项目规则与技能（Rules/Skills），展示"使用码道 CodeArts 完成开发与验证"的工程化方式 | |
| `book/` | 契约文档：Device Contract、环境感知契约、OH-Agent 边界契约、CURRENT_STATE | |
| `tools/` | 辅助脚本（Agent Web 控制台原型等） | |

## 2. 基于华为云码道（CodeArts）改造/生成的核心部分（比赛要求）
- `.codeartsdoer/rules/` 与 `.codeartsdoer/skills/`：定义 CodeArts 智能体在本仓库的规则与可执行技能（create-device / evolve-device / inspect-aiot-project / verify-engineering-change / record-engineering-memory / propagate-interface-change）
- `engineering/`：让 CodeArts 可"发现设备、理解能力、校验跨层一致性"的 Manifest/Registry/Schema/Validator/Doctor，以及真实只读审计运行器 `engineering/tools/codearts-runner.ps1`（凭据在仓库外，按 `engineering/README.md` 使用）
- `agent/`、`gateway/`、`harmony/`、`hardware/`：业务核心代码（控制闭环、端云链路、界面与固件）
- CodeArts 会话证据/审核记录位于仓库外 `.local/`（不随包提交），详见各模块 README/NOTES 中的验证说明。

## 3. 环境依赖
- 语言/工具链：Python 3.12+、Cangjie（Product Agent）、OpenHarmony SDK/DevEco（HAP）、WS63 工具链（固件）、PowerShell 7
- Python 依赖：`pip install -r gateway/requirements.txt`、`pip install -r engineering/requirements.txt`
- Harmony 依赖：DevEco 同步 `oh_modules` 后构建
- 云资源：华为云 IoTDA（产品/设备模型见 `book/contracts` 与 gateway 配置样例）

## 4. 部署与运行步骤（概要，详见各模块 README/engineering/README）
1. 硬件：`hardware/ws63/workflow.ps1 -Action Init/Build` → 烧录 ROOM_NODE 固件（真实 WS63）
2. 网关：配置外部凭据目录 → `gateway/run.ps1 -Action Doctor` 校验 → `-Action Serve`（control_owner=agent）
3. Agent：`agent/build.ps1 -Tests` 自测 → `agent/run.ps1 --real-state room_node_01`（或 --serve 四接口）
4. 中控：DevEco 构建 Harmony HAP → 安装到 OpenHarmony 设备，经 hdc 访问 Agent
5. 校验：`python engineering/scripts/validate_engineering.py`、`python engineering/scripts/project_doctor.py`

## 5. 复现验证建议
- 先跑离线单测/校验（无需硬件）：agent 测试、gateway `python -m unittest discover -s gateway/tests`、engineering validator
- 再按证据门做真机链路（Build → Flash → 启动 → 云端 → E2E），证据按 `book/ROADMAP.md` E0–E5 分级归档
