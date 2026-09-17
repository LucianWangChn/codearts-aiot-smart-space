# 小星语音服务

语音链路采用“端侧唤醒、唤醒后上传”的边界：未命中唤醒词时，16 kHz PCM 只在平板内存中处理；命中后才经带 Bearer 令牌的局域网 WebSocket 送至电脑 relay，再由 relay 调用华为 SIS 实时 ASR/TTS。云端 AK/SK、relay 令牌和模型缓存都不进入 HAP 或 Git。

## 组件

- `wake.py` / `xiaoxing.py`：本地 sherpa-onnx KWS 工具。
- `relay.py` / `finals_relay.py`：SIS 流式 ASR/TTS relay。
- `sis.py`：SIS 配置与音频发送适配。默认 VAD 收尾为 1200 ms，可用 `SIS_VAD_TAIL_MS=200..2000` 调整。
- `doctor.py`：本地或云端连接检查。

## 本机准备

模型与 Python 运行时均放在 Git 忽略的 `.local/`。先准备一个 CPython 3.11 MSVC 解释器，再创建 wake 运行时：

```powershell
$env:WAKE_BASE_PYTHON = 'C:\path\to\python.exe'
python .\voice\setup_wake_runtime.py
python -m voice.fetch_wake_model
```

将下载模型中的 `encoder.int8.onnx`、`decoder.onnx`、`joiner.int8.onnx` 与 `tokens.txt` 复制到 OpenHarmony 工程的 `harmony/entry/src/main/resources/rawfile/kws/` 后再构建 HAP。模型二进制不随本仓库分发；关键词语法 `keywords-v2.txt` 已纳入源码，且仅接受“小星小星”。

启动云端语音前，凭据只应由父进程环境或受控启动器临时注入：

```powershell
$credentialCsv = 'C:\path\to\credential.csv'
$env:PROJECT_ID = '<cloud-project-id>'
pwsh -NoProfile -File .\voice\run_xiaoxing.ps1 -CredentialCsv $credentialCsv
```

不要把 CSV、AK/SK、Token、模型缓存或 SIS SDK 写入仓库。

## 验证

```powershell
python -m voice.doctor
python -m voice.doctor --cloud
python -m unittest voice.tests.test_sis voice.tests.test_finals_relay voice.tests.test_wake -v
```
