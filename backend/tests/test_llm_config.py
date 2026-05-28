from textwrap import dedent

from app.modules.assistant.intent_provider import (
    DEFAULT_LLM_CONFIG_FILE,
    OpenAICompatibleIntentProvider,
    build_intent_provider_from_env,
    load_llm_config,
)


def test_load_llm_config_from_yaml_file(tmp_path) -> None:
    config_file = tmp_path / "llm.yaml"
    config_file.write_text(
        dedent(
            """
            enabled: true
            baseUrl: https://example.com/v1
            apiKey: demo-key
            model: gpt-test
            timeoutSeconds: 12
            """
        ).strip(),
        encoding="utf-8",
    )

    config = load_llm_config(str(config_file))

    assert config.enabled is True
    assert config.base_url == "https://example.com/v1"
    assert config.api_key == "demo-key"
    assert config.model == "gpt-test"
    assert config.timeout_seconds == 12


def test_env_overrides_llm_yaml_config(monkeypatch, tmp_path) -> None:
    config_file = tmp_path / "llm.yaml"
    config_file.write_text(
        dedent(
            """
            enabled: false
            baseUrl: https://example.com/v1
            apiKey: demo-key
            model: gpt-test
            """
        ).strip(),
        encoding="utf-8",
    )
    monkeypatch.setenv("LLM_CONFIG_FILE", str(config_file))
    monkeypatch.setenv("LLM_ENABLED", "1")
    monkeypatch.setenv("LLM_MODEL", "gpt-override")

    config = load_llm_config()

    assert config.enabled is True
    assert config.model == "gpt-override"


def test_build_intent_provider_from_config_file(monkeypatch, tmp_path) -> None:
    config_file = tmp_path / "llm.yaml"
    config_file.write_text(
        dedent(
            """
            enabled: true
            baseUrl: https://example.com/v1
            apiKey: demo-key
            model: gpt-test
            """
        ).strip(),
        encoding="utf-8",
    )
    monkeypatch.setenv("LLM_CONFIG_FILE", str(config_file))

    provider = build_intent_provider_from_env()

    assert isinstance(provider, OpenAICompatibleIntentProvider)
    assert DEFAULT_LLM_CONFIG_FILE.name == "llm.yaml"
