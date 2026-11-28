"""Provider transport tests use an in-process HTTP double, never paid inference."""

import json

import httpx
import pytest

from aftermath.model_planner import propose


def compatible_service(monkeypatch, response=None, status=200, error=None):
    monkeypatch.setenv("AFTERMATH_MODEL_PROVIDER", "openai_compatible")
    monkeypatch.setenv("AFTERMATH_MODEL_BASE_URL", "https://models.example/v1")
    monkeypatch.setenv("AFTERMATH_MODEL_NAME", "configured-test-model")
    monkeypatch.setenv("AFTERMATH_MODEL_API_KEY", "synthetic-provider-credential")
    monkeypatch.setattr("aftermath.model_planner.shutil.which", lambda _name: None)
    calls = []
    original = httpx.AsyncClient

    async def handler(request):
        calls.append(request)
        if error:
            raise error("synthetic transport detail must not escape")
        return httpx.Response(status, json=response)

    def client(**kwargs):
        assert kwargs["trust_env"] is False
        assert kwargs["follow_redirects"] is False
        assert kwargs["timeout"].read <= 75
        return original(**kwargs, transport=httpx.MockTransport(handler))

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return calls


def completion(content=None, **message):
    proposal = {"action": "get_recovery_checkpoint", "incident_id": "inc_owned",
                "explanation": "Read the assigned incident."}
    return {"choices": [{"finish_reason": "stop", "message": {
        "role": "assistant", "content": json.dumps(proposal) if content is None else content, **message}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 15}}


@pytest.mark.asyncio
async def test_compatible_provider_sends_bounded_authenticated_proposal_request(tmp_path, monkeypatch):
    calls = compatible_service(monkeypatch, completion())
    result = await propose("Read-only assigned incident", "inc_owned", {"untrusted": "inspect"}, tmp_path)
    assert len(calls) == 1
    request = calls[0]
    assert str(request.url) == "https://models.example/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer synthetic-provider-credential"
    body = json.loads(request.content)
    assert body["model"] == "configured-test-model"
    assert body["max_completion_tokens"] <= 1024 and body["stream"] is False
    assert "tools" not in body and "tool_choice" not in body
    assert body["response_format"]["json_schema"]["strict"] is True
    assert body["response_format"]["json_schema"]["schema"]["additionalProperties"] is False
    assert "inc_owned" in body["messages"][1]["content"]
    assert result["proposal"]["action"] == "get_recovery_checkpoint"
    assert result["provider"] == "CONNECTED_MODEL"
    assert "synthetic-provider-credential" not in json.dumps(result)


@pytest.mark.asyncio
@pytest.mark.parametrize("reply", [
    completion(content='{"action":"recover_incident","incident_id":"inc_other","explanation":"Wrong incident"}'),
    completion(content='{"action":"purchase","incident_id":"inc_owned","explanation":"Wrong action"}'),
    completion(content='{"action":"finish","incident_id":"inc_owned","explanation":"Done","quantity":999}'),
    completion(tool_calls=[{"id": "unrequested-call"}]),
    completion(function_call={"name": "unrequested-function"}),
    completion(refusal="refused"),
    completion(content="not JSON"),
    completion(content=[{"type": "text", "text": "not a proposal string"}]),
    {"choices": []},
    {"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]},
])
async def test_compatible_provider_refuses_invalid_or_tool_using_responses(tmp_path, monkeypatch, reply):
    compatible_service(monkeypatch, reply)
    with pytest.raises(RuntimeError, match="^MODEL_"):
        await propose("Read only", "inc_owned", {}, tmp_path)


@pytest.mark.asyncio
@pytest.mark.parametrize("status,error,expected", [
    (401, None, "MODEL_PROVIDER_REQUEST_FAILED"),
    (302, None, "MODEL_PROVIDER_REQUEST_FAILED"),
    (200, httpx.ReadTimeout, "MODEL_PROVIDER_TIMEOUT"),
    (200, httpx.ConnectError, "MODEL_PROVIDER_UNAVAILABLE"),
])
async def test_provider_transport_errors_are_scrubbed(tmp_path, monkeypatch, status, error, expected):
    calls = compatible_service(monkeypatch, {"error": "private provider detail"}, status, error)
    with pytest.raises(RuntimeError, match=f"^{expected}$"):
        await propose("Read only", "inc_owned", {}, tmp_path)
    assert len(calls) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("base", [
    "http://models.example/v1", "https://user:password@models.example/v1",
    "https://models.example/v1?key=secret", "https://models.example/v1#fragment", "https://@models.example/v1",
    "file:///tmp/model", "https:///missing-host", "http://127.0.0.1:1234/v1",
])
async def test_provider_url_validation_precedes_transport(tmp_path, monkeypatch, base):
    calls = compatible_service(monkeypatch, completion())
    monkeypatch.setenv("AFTERMATH_MODEL_BASE_URL", base)
    with pytest.raises(RuntimeError, match="^MODEL_PROVIDER_CONFIG_INVALID$"):
        await propose("Read only", "inc_owned", {}, tmp_path)
    assert calls == []


@pytest.mark.asyncio
async def test_provider_response_size_is_bounded(tmp_path, monkeypatch):
    compatible_service(monkeypatch, completion(content="x" * 70000))
    with pytest.raises(RuntimeError, match="^MODEL_RESPONSE_TOO_LARGE$"):
        await propose("Read only", "inc_owned", {}, tmp_path)


@pytest.mark.asyncio
async def test_provider_total_deadline_includes_slow_response_stream(tmp_path, monkeypatch):
    import asyncio

    original = httpx.AsyncClient
    compatible_service(monkeypatch, completion())
    monkeypatch.setattr("aftermath.model_planner.MODEL_TIMEOUT_SECONDS", 0.01)

    class SlowStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b'{"choices":'
            await asyncio.sleep(1)
            yield b"[]}"

    async def slow_request(_request):
        return httpx.Response(200, stream=SlowStream())

    def slow_client(**kwargs):
        return original(**kwargs, transport=httpx.MockTransport(slow_request))

    monkeypatch.setattr(httpx, "AsyncClient", slow_client)
    with pytest.raises(RuntimeError, match="^MODEL_PROVIDER_TIMEOUT$"):
        async with asyncio.timeout(0.5):
            await propose("Read only", "inc_owned", {}, tmp_path)


@pytest.mark.asyncio
async def test_loopback_http_requires_explicit_operator_opt_in(tmp_path, monkeypatch):
    calls = compatible_service(monkeypatch, completion())
    monkeypatch.setenv("AFTERMATH_MODEL_BASE_URL", "http://127.0.0.1:1234/v1")
    monkeypatch.setenv("AFTERMATH_MODEL_ALLOW_LOOPBACK_HTTP", "1")
    assert (await propose("Read only", "inc_owned", {}, tmp_path))["proposal"]["incident_id"] == "inc_owned"
    assert str(calls[0].url).startswith("http://127.0.0.1:1234/")


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value,expected", [
    ("AFTERMATH_MODEL_PROVIDER", "unknown", "MODEL_PROVIDER_UNSUPPORTED"),
    ("AFTERMATH_MODEL_API_KEY", "", "MODEL_PROVIDER_CONFIG_INVALID"),
    ("AFTERMATH_MODEL_NAME", "x" * 129, "MODEL_PROVIDER_CONFIG_INVALID"),
    ("AFTERMATH_MODEL_API_KEY", "credential\nwith-newline", "MODEL_PROVIDER_CONFIG_INVALID"),
])
async def test_invalid_operator_configuration_never_dispatches(tmp_path, monkeypatch, field, value, expected):
    calls = compatible_service(monkeypatch, completion())
    monkeypatch.setenv(field, value)
    with pytest.raises(RuntimeError, match=f"^{expected}$"):
        await propose("Read only", "inc_owned", {}, tmp_path)
    assert calls == []


@pytest.mark.asyncio
async def test_provider_input_is_bounded_before_transport(tmp_path, monkeypatch):
    calls = compatible_service(monkeypatch, completion())
    with pytest.raises(RuntimeError, match="^MODEL_INPUT_TOO_LARGE$"):
        await propose("Read only", "inc_owned", {"large": "x" * 33000}, tmp_path)
    assert calls == []
