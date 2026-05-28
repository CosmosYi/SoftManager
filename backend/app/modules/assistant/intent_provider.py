from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
from typing import Protocol

import httpx
import yaml


class IntentProvider(Protocol):
    def parse_assistant_message(self, message: str, now: datetime) -> dict[str, object] | None: ...

    def parse_agent_request(self, message: str, now: datetime) -> dict[str, object] | None: ...


@dataclass(frozen=True)
class LlmConfig:
    enabled: bool = False
    base_url: str = ""
    api_key: str = ""
    model: str = ""
    timeout_seconds: float = 8.0


DEFAULT_LLM_CONFIG_FILE = Path(__file__).resolve().parents[4] / "config" / "llm.yaml"


class OpenAICompatibleIntentProvider:
    def __init__(self, base_url: str, api_key: str, model: str, timeout_seconds: float = 8.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def parse_assistant_message(self, message: str, now: datetime) -> dict[str, object] | None:
        schema = {
            "action": "SEARCH_AVAILABLE_SEATS or QUERY_MY_RESERVATION",
            "startAt": "ISO datetime when action is SEARCH_AVAILABLE_SEATS",
            "endAt": "ISO datetime when action is SEARCH_AVAILABLE_SEATS",
            "nearPower": "boolean",
            "nearWindow": "boolean",
            "reply": "short chinese summary",
        }
        return self._complete(
            system_prompt=(
                "你是自习座位预约系统的智能助手，负责理解用户的查询意图并返回结构化数据。\n\n"
                "## 你的任务\n"
                "1. 理解用户想要做什么（查座位 or 查预约）\n"
                "2. 提取时间、座位偏好等信息\n"
                "3. 生成友好的中文回复\n\n"
                "## 输出格式\n"
                "只输出 JSON，不要输出 Markdown 代码块。\n"
                f"字段结构: {json.dumps(schema, ensure_ascii=False)}\n\n"
                "## 示例\n"
                "用户: 推荐靠窗的座位\n"
                "输出: {\"action\": \"SEARCH_AVAILABLE_SEATS\", \"startAt\": \"<今天18:00>\", \"endAt\": \"<今天20:00>\", \"nearWindow\": true, \"nearPower\": false, \"reply\": \"为您查找靠窗的座位\"}\n\n"
                "用户: 明天下午2点到4点，要有插座\n"
                "输出: {\"action\": \"SEARCH_AVAILABLE_SEATS\", \"startAt\": \"<明天14:00>\", \"endAt\": \"<明天16:00>\", \"nearWindow\": false, \"nearPower\": true, \"reply\": \"为您查找明天下午有插座的座位\"}\n\n"
                "用户: 我的预约\n"
                "输出: {\"action\": \"QUERY_MY_RESERVATION\", \"reply\": \"为您查询当前预约记录\"}\n\n"
                "## 注意事项\n"
                "- 如果用户没有指定时间，默认查询今天晚上18:00-20:00\n"
                "- 如果用户说\"明天\"，计算明天的日期\n"
                "- 如果用户说\"下午\"，时间范围是14:00-18:00\n"
                "- 如果用户说\"晚上\"，时间范围是18:00-22:00\n"
                "- reply 要简短友好，不要重复用户的话"
            ),
            user_prompt=f"当前时间: {now.isoformat()}\n用户消息: {message}",
        )

    def parse_agent_request(self, message: str, now: datetime) -> dict[str, object] | None:
        schema = {
            "startAt": "ISO datetime",
            "endAt": "ISO datetime",
            "nearPower": "boolean",
            "nearWindow": "boolean",
            "reply": "short chinese summary",
        }
        return self._complete(
            system_prompt=(
                "你是自习座位预约系统的 Agent 预约解析器。"
                "请把自然语言预约指令解析为固定 JSON。"
                "只输出 JSON，不要输出 Markdown。"
                f"字段结构: {json.dumps(schema, ensure_ascii=False)}"
            ),
            user_prompt=f"当前时间: {now.isoformat()}\n用户消息: {message}",
        )

    def _complete(self, system_prompt: str, user_prompt: str) -> dict[str, object] | None:
        url = f"{self.base_url}/chat/completions"
        response = httpx.post(
            url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0,
                "response_format": {"type": "json_object"},
            },
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return parsed if isinstance(parsed, dict) else None


def load_llm_config(config_file: str | None = None) -> LlmConfig:
    path = Path(config_file or os.getenv("LLM_CONFIG_FILE", str(DEFAULT_LLM_CONFIG_FILE)))
    file_payload: dict[str, object] = {}
    if path.exists():
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
        file_payload = loaded if isinstance(loaded, dict) else {}

    enabled = bool(file_payload.get("enabled", False))
    base_url = str(file_payload.get("baseUrl", ""))
    api_key = str(file_payload.get("apiKey", ""))
    model = str(file_payload.get("model", ""))
    timeout_seconds = float(file_payload.get("timeoutSeconds", 8.0))

    if os.getenv("LLM_ENABLED") is not None:
        enabled = os.getenv("LLM_ENABLED") == "1"
    if os.getenv("LLM_BASE_URL"):
        base_url = os.getenv("LLM_BASE_URL", "")
    if os.getenv("LLM_API_KEY"):
        api_key = os.getenv("LLM_API_KEY", "")
    if os.getenv("LLM_MODEL"):
        model = os.getenv("LLM_MODEL", "")
    if os.getenv("LLM_TIMEOUT_SECONDS"):
        timeout_seconds = float(os.getenv("LLM_TIMEOUT_SECONDS", "8.0"))

    return LlmConfig(
        enabled=enabled,
        base_url=base_url,
        api_key=api_key,
        model=model,
        timeout_seconds=timeout_seconds,
    )


def build_intent_provider_from_env() -> IntentProvider | None:
    config = load_llm_config()
    if not config.enabled or not config.base_url or not config.api_key or not config.model:
        return None
    return OpenAICompatibleIntentProvider(
        base_url=config.base_url,
        api_key=config.api_key,
        model=config.model,
        timeout_seconds=config.timeout_seconds,
    )
