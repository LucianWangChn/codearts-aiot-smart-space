"""openJiuwen conversational entry point for the existing Product Agent service."""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
from importlib.metadata import version
import json
import os
import sys
from typing import Any, Literal
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from openjiuwen.core.foundation.tool import tool
from openjiuwen.core.session.agent import create_agent_session
from openjiuwen.core.single_agent.agents.react_agent import ReActAgent, ReActAgentConfig
from openjiuwen.core.single_agent.schema.agent_card import AgentCard

SYSTEM_PROMPT = """你是星居 JiuwenOS 的空间设备助手。当前只支持本实验室灯光。
查询灯光状态时使用 read_light_state；仅当用户明确要求开灯或关灯时，
使用 prepare_light_change。疑问、假设、否定指令及不明确请求不得准备动作。
prepare_light_change 只准备申请，实际授权只能由操作员在终端完成。
收到数据后按结果回答。没有在线回读时明确告知无法确认；不得猜测或声称执行成功。"""


def product_base(value: str) -> str:
    url = urlsplit(value)
    if (
        url.scheme != "http"
        or url.hostname not in {"127.0.0.1", "::1", "localhost"}
        or url.path not in {"", "/"}
        or url.username is not None
        or url.password is not None
        or url.query
        or url.fragment
    ):
        raise argparse.ArgumentTypeError("Product Agent 地址须为本机 HTTP 服务地址")
    return value.rstrip("/")


def emit(label: str, payload: dict[str, Any]) -> None:
    print(f"[{label}] {json.dumps(payload, ensure_ascii=False)}", flush=True)


def result_facts(response: dict[str, Any], device: str) -> dict[str, Any]:
    facts = {key: response[key] for key in ("status", "outcome", "request_id") if key in response}
    envelope = response.get("snapshot") or response
    snapshot = envelope.get("snapshot") or envelope
    device_state = snapshot.get("device") or {}
    gateway = snapshot.get("gateway") or {}
    reported = ((device_state.get("actuators") or {}).get("light") or {}).get("reported") or {}
    if device_state.get("device_id") == device:
        availability = gateway.get("availability") or "UNKNOWN"
        facts.update(
            device_id=device,
            availability=availability,
            power=reported.get("power") if availability == "ONLINE" else None,
            state_seq=device_state.get("seq"),
            state_age_ms=gateway.get("last_state_age_ms"),
        )
    return facts


@dataclass(frozen=True)
class PendingAction:
    request_id: str
    desired: Literal["ON", "OFF"]


class SpaceAssistant:
    def __init__(self, http: httpx.AsyncClient, device: str, principal: str) -> None:
        self.http = http
        self.device = device
        self.principal = principal
        self.pending: PendingAction | None = None
        card = AgentCard(id="xingju-jiuwenos", name="星居 JiuwenOS")
        self.card = card
        config = ReActAgentConfig(
            prompt_template=[{"role": "system", "content": SYSTEM_PROMPT}],
            max_iterations=4,
            parallel_tool_calls=False,
        ).configure_model_client(
            "OpenAI",
            os.environ["JIUWEN_MODEL_API_KEY"],
            os.environ["JIUWEN_MODEL_BASE_URL"],
            os.environ["JIUWEN_MODEL"],
            verify_ssl=True,
        )
        self.agent = ReActAgent(card).configure(config)

        @tool(description="读取真实 Product Agent 的灯光快照、在线状态和设备回读。此工具只读。")
        async def read_light_state() -> dict[str, Any]:
            response = await self.http.get("/api/v1/snapshot", params={"device_id": self.device})
            facts = result_facts(response.raise_for_status().json(), self.device)
            emit("openJiuwen 工具 read_light_state", facts)
            return facts

        @tool(description="经 Product Agent 准备一个开灯 ON 或关灯 OFF 请求。不会授权或执行。")
        async def prepare_light_change(desired: Literal["ON", "OFF"]) -> dict[str, Any]:
            if desired not in ("ON", "OFF") or self.pending is not None:
                return {"status": "NEEDS_INPUT"}
            request_id = str(uuid4())
            response = await self.http.post(
                "/api/v1/requests",
                json={
                    "request_id": request_id, "device_id": self.device,
                    "principal": self.principal, "text": {"ON": "开灯", "OFF": "关灯"}[desired],
                },
            )
            body = response.raise_for_status().json()
            facts = result_facts(body, self.device)
            if (response.status_code == 202 and body.get("request_id") == request_id
                    and body.get("device_id") == self.device
                    and body.get("status") == "PENDING_AUTHORIZATION"):
                self.pending = PendingAction(request_id, desired)
            emit("openJiuwen 工具 prepare_light_change", {**facts, "requested_power": desired})
            return facts

        for capability in (read_light_state, prepare_light_change):
            self.agent.ability_manager.add_ability(capability.card, capability)

    async def turn(self, query: str) -> dict[str, Any]:
        if self.pending is not None:
            raise RuntimeError("上一请求尚待操作员确认")
        session = create_agent_session(card=self.card)
        return await self.agent.invoke({"query": query}, session=session)

    async def authorize(self, approved: bool) -> None:
        action, self.pending = self.pending, None
        if action is None:
            return
        try:
            reply = await self.http.post(
                "/api/v1/authorizations",
                json={"request_id": action.request_id, "principal": self.principal, "approved": approved},
            )
            body = reply.raise_for_status().json()
        except (httpx.TransportError, ValueError):
            # A sent request can have taken effect. Recover by task ID and never replay authorization.
            body = {"status": "UNKNOWN"}
        if body.get("status") in {"RUNNING", "PENDING_AUTHORIZATION", "UNKNOWN"}:
            task = await self.http.get("/api/v1/tasks", params={"request_id": action.request_id})
            body = task.raise_for_status().json()
        if body.get("request_id") != action.request_id or body.get("device_id") != self.device:
            body = {"status": "UNKNOWN"}
        emit("Product Agent 任务", {**result_facts(body, self.device), "request_id": action.request_id})


async def run(args: argparse.Namespace) -> int:
    async with httpx.AsyncClient(
        base_url=args.product_url,
        headers={"Authorization": f"Bearer {os.environ['JBG_AGENT_API_TOKEN']}"},
        timeout=35, trust_env=False,
    ) as http:
        assistant = SpaceAssistant(http, args.device, args.principal)
        print(f"星居 JiuwenOS · openJiuwen agent-core {version('openjiuwen')}")
        print("示例：现在灯亮了吗？／请把灯打开。输入 /exit 退出。")
        while True:
            try:
                query = input("你 > ").strip()
            except EOFError:
                return 0
            if query == "/exit":
                return 0
            if not query or len(query) > 500:
                print("请输入 1～500 字的设备请求。")
                continue
            try:
                result = await asyncio.wait_for(assistant.turn(query), timeout=90)
                print(f"星居 > {result.get('output', '未返回答复。')}")
            except Exception as exc:
                print(f"本轮请求未完成（{type(exc).__name__}）。")
            if assistant.pending is not None:
                desired = assistant.pending.desired
                print(f"待授权：设备 {args.device}，动作 {desired}。")
                try:
                    approved = input(f"核对后输入 {desired} 确认，其余输入均拒绝 > ").strip() == desired
                except EOFError:
                    approved = False
                try:
                    await assistant.authorize(approved)
                except (httpx.HTTPError, ValueError):
                    print("无法确认任务终态。请以 Product Agent 的任务记录为准。")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--product-url", type=product_base, default="http://127.0.0.1:8790")
    parser.add_argument("--device", default="room_node_01", help="部署者授权的逻辑设备 ID")
    parser.add_argument("--principal", default="jiuwen-cli")
    args = parser.parse_args()
    for key in ("JIUWEN_MODEL_API_KEY", "JIUWEN_MODEL_BASE_URL", "JIUWEN_MODEL", "JBG_AGENT_API_TOKEN"):
        if not os.environ.get(key):
            parser.error(f"缺少环境变量 {key}")
    if urlsplit(os.environ["JIUWEN_MODEL_BASE_URL"]).scheme != "https":
        parser.error("模型服务地址须使用 HTTPS")
    try:
        return asyncio.run(run(args))
    except KeyboardInterrupt:
        print()
        return 130


if __name__ == "__main__":
    sys.exit(main())
