"""Regression tests for Ollama list responses with and without an additional name."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from ollama import ListResponse

from parllama.ollama_data_manager import OllamaDataManager
from parllama.settings_manager import settings


def _payload(model: str | None, size: int) -> dict:
    return {
        "model": model,
        "modified_at": datetime.now(UTC),
        "size": size,
        "digest": "abc",
        "details": {
            "parent_model": "",
            "format": "gguf",
            "family": "llama",
            "families": ["llama"],
            "parameter_size": "8B",
            "quantization_level": "Q4_K_M",
        },
    }


@pytest.mark.parametrize("name", [None, "server-alias"])
def test_refresh_models_with_current_ollama_response(monkeypatch: pytest.MonkeyPatch, name: str | None) -> None:
    response = ListResponse.model_validate(
        {
            "models": [
                {**_payload("small:latest", 10), "name": name},
                {**_payload(None, 100), "name": name},
                {**_payload("large:latest", 20), "name": name},
            ],
        }
    )
    manager = OllamaDataManager()
    monkeypatch.setattr(manager, "_ollama_list_models", lambda: response)
    monkeypatch.setattr(settings.ollama, "local_model_sort", "size_desc")

    items = manager.refresh_models()

    assert [item.model.name for item in items] == ["large:latest", "small:latest"]
    assert items[0].model.size == 20
    assert items[0].model.details.family == "llama"


def test_refresh_models_with_legacy_response(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _payload("legacy:latest", 10)
    legacy = SimpleNamespace(model=payload["model"], model_dump=lambda: payload.copy())
    manager = OllamaDataManager()
    monkeypatch.setattr(manager, "_ollama_list_models", lambda: SimpleNamespace(models=[legacy]))

    assert [item.model.name for item in manager.refresh_models()] == ["legacy:latest"]
