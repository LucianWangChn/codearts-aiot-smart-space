# 本机运行编排

本目录提供不写入凭据的运行辅助代码。设备动作仍通过 Product Agent 的
`requests`、`authorizations`、`tasks` 与 `snapshot` 四接口执行。

## 入口

- `start_xingju_ai.ps1`：启动 Gateway、Product Agent、语义桥与语音 relay；设备尚未上线时，会在后台等待并在上线后执行安全基线恢复。
- `启动星居AI.cmd`：Windows 双击入口；启动后可选择创建干净工作桌面。
- `stop_finals_real.ps1`：停止本项目服务。只有确认恢复 AUTO 模式后才会完成网关停机。
- `codearts_plan_cli.ps1`：打开 CodeArts 的交互式 `PLAN_ONLY` 规划窗口，不授予代码、云端或设备写入权限。

运行前需在本机准备 Git 忽略的 `.local/` 配置，并通过参数或环境变量提供云端项目 ID、凭据目录和语音 CSV。脚本不会包含或打印这些值。

## 测试

```powershell
python -m unittest demo.tests.test_preference_memory demo.tests.test_finals_preference_runtime demo.tests.test_semantic_bridge -v
```
