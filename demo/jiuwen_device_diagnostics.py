"""Read-only cloud diagnostics for one configured space device."""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime, timezone
from importlib.metadata import version
import os
from pathlib import Path

from openjiuwen.core.foundation.tool import tool
from openjiuwen.core.session.agent import create_agent_session
from openjiuwen.core.single_agent.agents.react_agent import ReActAgent, ReActAgentConfig
from openjiuwen.core.single_agent.schema.agent_card import AgentCard

from gateway.iot_gateway.config import GatewayConfig
from gateway.iot_gateway.iotda import IoTDAError, reported_properties
from gateway.iot_gateway.signed_device_api import SignedDeviceApi

from .jiuwen_space_agent import emit


def build_agent(config: GatewayConfig) -> tuple[ReActAgent, AgentCard]:
    config.require_device()
    client = SignedDeviceApi(config)

    @tool(description="从华为云 IoTDA 查询已配置的实验室灯光节点的连接状态及设备影子。")
    async def inspect_light() -> dict:
        device = await asyncio.to_thread(client.get_device, config.cloud_device_id)
        shadow = await asyncio.to_thread(client.get_shadow, config.cloud_device_id)
        fields = reported_properties(shadow, config.service_id)
        facts = {
            "device": config.logical_device_id,
            "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "cloud_status": device.get("status", "UNKNOWN"),
            "shadow_reported": {key: fields[key] for key in ("power", "presence", "brightness") if key in fields},
        }
        emit("openJiuwen 工具 inspect_light", facts)
        return facts

    card = AgentCard(id="xingju-jiuwenos-diagnostics", name="星居 JiuwenOS 设备诊断")
    agent = ReActAgent(card).configure(ReActAgentConfig(
        prompt_template=[{"role": "system", "content": (
            "你是实验室灯光设备的值守助手。查询和诊断灯光节点时调用 inspect_light。"
            "根据工具结果，用中文简洁报告连接状态与影子字段。影子仅表示最近一次上报，"
            "离线时将当前实体状态记为未知。只提供查询与诊断，任何控制请求均不执行。"
        )}],
        max_iterations=3,
    ).configure_model_client(
        "OpenAI", os.environ["JIUWEN_MODEL_API_KEY"], os.environ["JIUWEN_MODEL_BASE_URL"],
        os.environ["JIUWEN_MODEL"], verify_ssl=True,
    ))
    agent.ability_manager.add_ability(inspect_light.card, inspect_light)
    return agent, card


async def run(args: argparse.Namespace) -> int:
    agent, card = build_agent(GatewayConfig.from_sources(args.config))
    print(f"星居 JiuwenOS 设备诊断 · openJiuwen agent-core {version('openjiuwen')}", flush=True)
    default_query = "请核对实验室灯光节点是否在线，并区分当前设备状态与设备影子。"
    count = args.samples
    while True:
        if args.samples:
            query = default_query
            print(f"你 > {query}", flush=True)
        else:
            try:
                query = input("你 > ").strip()
            except EOFError:
                return 0
        if query == "/exit":
            return 0
        if not query or len(query) > 500:
            print("请输入 1～500 字的设备诊断问题。")
            continue
        try:
            result = await asyncio.wait_for(
                agent.invoke({"query": query}, session=create_agent_session(card=card)), timeout=75,
            )
        except (TimeoutError, IoTDAError):
            print("本次查询未取得数据，请检查连接。", flush=True)
            if args.samples:
                return 1
        else:
            print(f"星居 > {result.get('output', '')}", flush=True)
            if args.samples and result.get("result_type") != "answer":
                return 1
        if args.samples:
            count -= 1
            if count == 0:
                return 0
            await asyncio.sleep(args.interval)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(".local/gateway/config.json"))
    parser.add_argument("--samples", type=int, default=0, help="定期查询次数，0 表示开启交互")
    parser.add_argument("--interval", type=int, default=300, help="查询间隔，单位秒")
    args = parser.parse_args()
    if args.samples < 0 or args.interval < 1:
        parser.error("samples 须非负，interval 须为正")
    for key in ("JIUWEN_MODEL_API_KEY", "JIUWEN_MODEL_BASE_URL", "JIUWEN_MODEL"):
        if not os.environ.get(key):
            parser.error(f"缺少环境变量 {key}")
    if not os.environ["JIUWEN_MODEL_BASE_URL"].startswith("https://"):
        parser.error("模型服务地址须使用 HTTPS")
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        return 130
    except (ValueError, IoTDAError) as exc:
        print(f"设备诊断无法启动（{type(exc).__name__}）。")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
