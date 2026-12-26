from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("huaweicloudsdkiotda")

from huaweicloudsdkcore.exceptions.exceptions import RequestTimeoutException
from huaweicloudsdkiotda.v5 import CreateCommandResponse

from iot_gateway.iotda import IoTDAError, reported_properties
from iot_gateway.signed_device_api import SignedDeviceApi


def test_signed_auth_rejects_non_huawei_endpoint():
    config = SimpleNamespace(endpoint="https://iotda.cn-north-4.myhuaweicloud.com.example.com")
    with pytest.raises(ValueError, match="Huawei Cloud IoTDA HTTPS endpoint"):
        SignedDeviceApi(config)


def test_signed_command_maps_response_without_retrying_timeout():
    api = SignedDeviceApi.__new__(SignedDeviceApi)
    api.instance_id = "test"
    api.client = Mock()
    response = CreateCommandResponse()
    response.raw_content = b'{"response":{"result_code":0,"paras":{"power":"ON"}}}'
    api.client.create_command.return_value = response
    result = api.send_command("device", "smarthome", "set_light", {"power": "ON"})
    request = api.client.create_command.call_args.args[0]
    assert result["response"]["result_code"] == 0
    assert request.device_id == "device"
    assert request.instance_id == "test"
    assert request.body.to_dict() == {
        "service_id": "smarthome", "command_name": "set_light", "paras": {"power": "ON"},
    }
    api.client.create_command.reset_mock(side_effect=True)
    api.client.create_command.side_effect = RequestTimeoutException("fixture")
    with pytest.raises(IoTDAError, match="RequestTimeoutException"):
        api.send_command("device", "smarthome", "set_light", {"power": "OFF"})
    api.client.create_command.assert_called_once()


def test_signed_shadow_preserves_existing_reported_properties_format():
    api = SignedDeviceApi.__new__(SignedDeviceApi)
    api.instance_id = "test"
    api.client = Mock()
    api.client.show_device_shadow.return_value.to_json_object.return_value = {
        "shadow": [{"service_id": "smarthome", "reported": {"properties": {"power": "OFF"}}}],
    }
    assert reported_properties(api.get_shadow("device"), "smarthome") == {"power": "OFF"}
