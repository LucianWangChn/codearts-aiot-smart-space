"""Huawei Cloud SDK authentication for the Gateway's existing device operations."""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

from huaweicloudsdkcore.auth.credentials import BasicCredentials
from huaweicloudsdkcore.exceptions.exceptions import SdkException, ServiceResponseException
from huaweicloudsdkcore.http.http_config import HttpConfig
from huaweicloudsdkcore.region.region import Region
from huaweicloudsdkiotda.v5 import (
    CreateCommandRequest,
    DeviceCommandRequest,
    IoTDAClient,
    ShowDeviceRequest,
    ShowDeviceShadowRequest,
)

from .config import GatewayConfig
from .iotda import IoTDAError


class SignedDeviceApi:
    """Use built-in SDK signing without changing command admission or retry policy."""

    def __init__(self, config: GatewayConfig) -> None:
        endpoint = urlsplit(config.endpoint)
        match = re.fullmatch(
            r"(?:[a-z0-9-]+\.)*iotda(?:-app)?\.(cn-[a-z]+-\d+)\.myhuaweicloud\.com",
            endpoint.hostname or "",
        )
        if (not match or endpoint.scheme != "https" or endpoint.port not in (None, 443)
                or endpoint.username is not None or endpoint.password is not None
                or endpoint.path not in ("", "/") or endpoint.query or endpoint.fragment):
            raise ValueError("SDK authentication requires a Huawei Cloud IoTDA HTTPS endpoint")
        access_key = os.getenv("HUAWEICLOUD_ACCESS_KEY_ID", "").strip()
        secret_key = os.getenv("HUAWEICLOUD_SECRET_ACCESS_KEY", "").strip()
        if not all((access_key, secret_key, config.project_id, config.instance_id)):
            raise ValueError("SDK authentication requires AK/SK, project ID and IoTDA instance ID")

        credentials = BasicCredentials(access_key, secret_key, config.project_id).with_derived_predicate(
            BasicCredentials.get_default_derived_predicate()
        )
        region = Region(match[1], config.endpoint)
        self.instance_id = config.instance_id
        self.client = (
            IoTDAClient.new_builder()
            .with_credentials(credentials)
            .with_region(region)
            .with_http_config(HttpConfig(timeout=(5, config.command_timeout_seconds), retry_times=0))
            .build()
        )

    @staticmethod
    def _call(operation: Callable[..., Any], request: Any) -> dict[str, Any]:
        try:
            body = operation(request).to_json_object()
        except ServiceResponseException as exc:
            raise IoTDAError(f"IoTDA SDK HTTP {exc.status_code}", exc.status_code) from None
        except SdkException as exc:
            raise IoTDAError(f"IoTDA SDK request failed: {type(exc).__name__}") from None
        except ValueError:
            raise IoTDAError("IoTDA SDK returned invalid JSON") from None
        if not isinstance(body, dict):
            raise IoTDAError("IoTDA SDK did not return a JSON object")
        return body

    def get_device(self, device_id: str) -> dict[str, Any]:
        return self._call(
            self.client.show_device, ShowDeviceRequest(instance_id=self.instance_id, device_id=device_id)
        )

    def get_shadow(self, device_id: str) -> dict[str, Any]:
        return self._call(
            self.client.show_device_shadow,
            ShowDeviceShadowRequest(instance_id=self.instance_id, device_id=device_id),
        )

    def send_command(
        self, device_id: str, service_id: str, command_name: str, paras: dict[str, Any],
    ) -> dict[str, Any]:
        return self._call(
            self.client.create_command,
            CreateCommandRequest(
                instance_id=self.instance_id,
                device_id=device_id,
                body=DeviceCommandRequest(service_id=service_id, command_name=command_name, paras=paras),
            ),
        )
