# 端云协同闭环演示说明

## 演示材料

- 视频文件：[`evidence/closed-loop-demo.mp4`](../evidence/closed-loop-demo.mp4)
- 时长：4 分 01 秒
- 演示对象：端云协同 AIoT 智慧空间自主决策系统

## 本次演示证明的内容

视频记录一次完整的空间服务闭环：用户在中控侧发起控制目标，系统经 Product Agent、云端与网关协同后驱动 WS63 设备执行，并通过界面与设备侧状态反馈呈现执行结果。

这份视频用于帮助评委快速理解“目标输入—端云协同—设备执行—状态回传”的产品体验。源码、设备配置样例、工程 Skill 和验证入口均位于本仓库；涉及云端凭据和个人环境配置的内容不公开。

## 复现入口

1. 阅读根目录 `README.md` 和 `CODE_PACKAGE_GUIDE.md`。
2. 使用 `hardware/ws63/workflow.ps1` 准备 WS63 固件与设备环境。
3. 按 `gateway/README.md` 配置仓库外的凭据目录并启动网关。
4. 按 `agent/README.md` 启动 Product Agent，再使用 `harmony/` 中控工程发起控制目标。

> 视频反映一次实际闭环演示；不同网络、设备和云端环境下的运行结果应以现场配置和实际执行记录为准。
