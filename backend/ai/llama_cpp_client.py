import asyncio
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
import weakref
import httpx

from backend.ai.config import AISettings, get_ai_settings
from backend.ai.schemas import AIStatusResponse


class AIServiceError(Exception):
    """Base error for local llama.cpp AI service failures."""


class AIConnectionError(AIServiceError):
    """Raised when local llama.cpp server is unreachable or AI integration is disabled."""


class AIModelNotLoadedError(AIServiceError):
    """Raised when configured model is not loaded by the llama.cpp server."""


class AITimeoutError(AIServiceError):
    """Raised when local model inference exceeds configured timeout."""


class AIMalformedResponseError(AIServiceError):
    """Raised when llama.cpp server returns invalid or unparseable JSON."""


def _extract_json_from_text(raw_text: str) -> Dict[str, Any]:
    """
    Safely parses JSON output from Qwen3 served via llama.cpp, stripping optional
    <think>...</think> reasoning blocks and markdown code fences without inventing data.
    """
    if not raw_text or not isinstance(raw_text, str):
        raise AIMalformedResponseError("Model returned an empty response.")

    cleaned = raw_text.strip()
    cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL | re.IGNORECASE).strip()

    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, flags=re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
        raise AIMalformedResponseError(f"Expected JSON object, got {type(parsed).__name__}.")
    except json.JSONDecodeError:
        pass

    start = cleaned.find("{")
    if start == -1:
        raise AIMalformedResponseError("No JSON object found in model output.")

    depth = 0
    in_string = False
    escape = False
    for idx in range(start, len(cleaned)):
        ch = cleaned[idx]
        if escape:
            escape = False
            continue
        if ch == "\\":
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start : idx + 1]
                    try:
                        parsed = json.loads(candidate)
                        if isinstance(parsed, dict):
                            return parsed
                    except json.JSONDecodeError as ex:
                        raise AIMalformedResponseError(f"Invalid JSON structure in model response: {ex}") from ex

    raise AIMalformedResponseError("Incomplete or malformed JSON object in model output.")


def _extract_choice_content(payload: Any) -> str:
    """Extracts assistant text content from llama.cpp /v1/chat/completions payload."""
    if not isinstance(payload, dict):
        raise AIMalformedResponseError("llama.cpp returned a non-object JSON payload.")

    choices = payload.get("choices")
    if isinstance(choices, list) and len(choices) > 0:
        first = choices[0]
        if isinstance(first, dict):
            msg = first.get("message")
            if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                return msg["content"]
            if isinstance(first.get("text"), str):
                return first["text"]
        raise AIMalformedResponseError("llama.cpp 'choices[0]' is missing message content.")

    if isinstance(payload.get("content"), str):
        return payload["content"]

    raise AIMalformedResponseError("llama.cpp response is missing 'choices[0].message.content'.")


class LlamaCppClient:
    """
    Asynchronous HTTPX client communicating directly with a local llama.cpp server (`llama-server`).
    Uses localhost-only endpoints (/health, /v1/models, /v1/chat/completions) with conservative timeouts.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        connect_timeout: Optional[float] = None,
        read_timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        ai_enabled: Optional[bool] = None,
    ):
        self._explicit_base_url = base_url.rstrip("/") if base_url else None
        self._explicit_model = model
        self._explicit_connect_timeout = connect_timeout
        self._explicit_read_timeout = read_timeout
        self._explicit_max_retries = max_retries
        self._explicit_ai_enabled = ai_enabled
        self._loop_locks: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]" = weakref.WeakKeyDictionary()

    def _get_inference_lock(self) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        lock = self._loop_locks.get(loop)
        if lock is None:
            lock = asyncio.Lock()
            self._loop_locks[loop] = lock
        return lock

    def _effective_settings(self) -> AISettings:
        cfg = get_ai_settings()
        return AISettings(
            ai_provider=cfg.ai_provider,
            ai_base_url=self._explicit_base_url or cfg.ai_base_url,
            ai_model=self._explicit_model or cfg.ai_model,
            ai_enabled=cfg.ai_enabled if self._explicit_ai_enabled is None else self._explicit_ai_enabled,
            ai_model_path=cfg.ai_model_path,
            ai_n_gpu_layers=cfg.ai_n_gpu_layers,
            ai_ctx_size=cfg.ai_ctx_size,
            connect_timeout=self._explicit_connect_timeout or cfg.connect_timeout,
            read_timeout=self._explicit_read_timeout or cfg.read_timeout,
            max_retries=cfg.max_retries if self._explicit_max_retries is None else self._explicit_max_retries,
        )

    @property
    def base_url(self) -> str:
        return self._effective_settings().ai_base_url

    @property
    def model(self) -> str:
        return self._effective_settings().ai_model

    @staticmethod
    def _model_matches(loaded_id: str, target_model: str) -> bool:
        norm_target = re.sub(r"[^a-z0-9]+", "-", target_model.strip().lower()).strip("-")
        if not norm_target:
            return False

        raw_name = Path(loaded_id.strip()).name.lower()
        if raw_name.endswith(".gguf"):
            raw_name = raw_name[:-5]
        norm_loaded = re.sub(r"[^a-z0-9]+", "-", raw_name).strip("-")

        if norm_loaded == norm_target:
            return True

        # Allow GGUF filenames like "qwen3-4b-instruct-q4-k-m" to match configured "qwen3-4b"
        target_tokens = [t for t in norm_target.split("-") if t]
        loaded_tokens = [t for t in norm_loaded.split("-") if t]
        if target_tokens and all(tok in loaded_tokens for tok in target_tokens):
            return True

        return False

    @staticmethod
    def setup_instructions(settings: Optional[AISettings] = None) -> List[str]:
        cfg = settings or get_ai_settings()
        model_path_arg = cfg.ai_model_path or r".\models\Qwen3-4B-Q4_K_M.gguf"
        return [
            "1. Install llama.cpp via WinGet (winget install ggml.llamacpp) or download a Windows CUDA/CPU build from https://github.com/ggml-org/llama.cpp/releases.",
            "2. Place a compatible Qwen3 4B GGUF model (e.g., Qwen3-4B-Q4_K_M.gguf, ~2.5 GB) in .\\models\\ and set AI_MODEL_PATH in .env.",
            f"3. Run .\\start_optiforge.ps1 from project root, or launch llama-server manually: llama-server.exe -m \"{model_path_arg}\" --host 127.0.0.1 --port 8080 --alias {cfg.ai_model} -c {cfg.ai_ctx_size} -ngl {cfg.ai_n_gpu_layers}",
            "   (For CPU fallback, set -ngl 0 or run .\\start_optiforge.ps1 -CpuOnly).",
            "4. Verify http://127.0.0.1:8080/health returns {\"status\":\"ok\"}, then click Refresh AI Status.",
        ]

    @staticmethod
    def _extract_loaded_model_names(models_payload: Any) -> List[str]:
        names: List[str] = []
        if not isinstance(models_payload, dict):
            return names
        # OpenAI standard returned by llama-server /v1/models
        data_list = models_payload.get("data")
        if isinstance(data_list, list):
            for entry in data_list:
                if isinstance(entry, dict) and entry.get("id"):
                    names.append(str(entry["id"]))
        # Alternate schema compatibility check
        models_list = models_payload.get("models")
        if isinstance(models_list, list):
            for entry in models_list:
                if isinstance(entry, dict):
                    val = entry.get("name") or entry.get("model") or entry.get("id")
                    if val and str(val) not in names:
                        names.append(str(val))
        return names

    async def check_status(self) -> AIStatusResponse:
        """Checks whether local llama.cpp server is running and the required Qwen3 4B model is loaded."""
        cfg = self._effective_settings()
        instructions = self.setup_instructions(cfg)

        if not cfg.ai_enabled:
            return AIStatusResponse(
                ai_provider=cfg.ai_provider,
                ai_enabled=False,
                service_available=False,
                model_available=False,
                configured_model=cfg.ai_model,
                base_url=cfg.ai_base_url,
                available_models=[],
                status_code="service_unavailable",
                message="Local AI integration is disabled via configuration (AI_ENABLED=false). Core OptiForge optimization features remain fully operational.",
                setup_instructions=instructions,
            )

        if cfg.ai_provider != "llama_cpp":
            return AIStatusResponse(
                ai_provider=cfg.ai_provider,
                ai_enabled=True,
                service_available=False,
                model_available=False,
                configured_model=cfg.ai_model,
                base_url=cfg.ai_base_url,
                available_models=[],
                status_code="error",
                message=f"Unsupported AI_PROVIDER '{cfg.ai_provider}'. Expected 'llama_cpp'.",
                setup_instructions=instructions,
            )

        status_timeout = httpx.Timeout(min(4.0, cfg.connect_timeout + 1.5), connect=min(2.5, cfg.connect_timeout))
        try:
            async with httpx.AsyncClient(timeout=status_timeout) as client:
                health_resp = await client.get(f"{cfg.ai_base_url}/health")
                if health_resp.status_code == 503:
                    detail = ""
                    try:
                        h_json = health_resp.json()
                        if isinstance(h_json, dict) and isinstance(h_json.get("error"), dict):
                            detail = str(h_json["error"].get("message", ""))
                    except Exception:
                        detail = health_resp.text[:200]
                    return AIStatusResponse(
                        ai_provider=cfg.ai_provider,
                        ai_enabled=True,
                        service_available=True,
                        model_available=False,
                        configured_model=cfg.ai_model,
                        base_url=cfg.ai_base_url,
                        available_models=[],
                        status_code="model_missing",
                        message=f"llama.cpp server is running, but the model is still loading or not loaded yet{(': ' + detail) if detail else '.'}",
                        setup_instructions=instructions,
                    )
                health_resp.raise_for_status()

                models_resp = await client.get(f"{cfg.ai_base_url}/v1/models")
                models_resp.raise_for_status()
                models_payload = models_resp.json()
        except (httpx.ConnectError, httpx.NetworkError):
            return AIStatusResponse(
                ai_provider=cfg.ai_provider,
                ai_enabled=True,
                service_available=False,
                model_available=False,
                configured_model=cfg.ai_model,
                base_url=cfg.ai_base_url,
                available_models=[],
                status_code="service_unavailable",
                message=f"Local llama.cpp server is not reachable at {cfg.ai_base_url}. Core OptiForge optimization features remain fully operational.",
                setup_instructions=instructions,
            )
        except httpx.TimeoutException:
            return AIStatusResponse(
                ai_provider=cfg.ai_provider,
                ai_enabled=True,
                service_available=False,
                model_available=False,
                configured_model=cfg.ai_model,
                base_url=cfg.ai_base_url,
                available_models=[],
                status_code="service_unavailable",
                message=f"Timed out checking llama.cpp server at {cfg.ai_base_url}.",
                setup_instructions=instructions,
            )
        except Exception as ex:
            return AIStatusResponse(
                ai_provider=cfg.ai_provider,
                ai_enabled=True,
                service_available=False,
                model_available=False,
                configured_model=cfg.ai_model,
                base_url=cfg.ai_base_url,
                available_models=[],
                status_code="error",
                message=f"Unexpected error communicating with llama.cpp server: {str(ex)}",
                setup_instructions=instructions,
            )

        available_names = self._extract_loaded_model_names(models_payload)
        has_model = any(self._model_matches(name, cfg.ai_model) for name in available_names)

        if not has_model:
            return AIStatusResponse(
                ai_provider=cfg.ai_provider,
                ai_enabled=True,
                service_available=True,
                model_available=False,
                configured_model=cfg.ai_model,
                base_url=cfg.ai_base_url,
                available_models=available_names,
                status_code="model_missing",
                message=(
                    f"llama.cpp server is running, but configured model '{cfg.ai_model}' is not loaded. "
                    "Start llama-server with a compatible Qwen3 4B GGUF file and --alias qwen3-4b."
                ),
                setup_instructions=instructions,
            )

        return AIStatusResponse(
            ai_provider=cfg.ai_provider,
            ai_enabled=True,
            service_available=True,
            model_available=True,
            configured_model=cfg.ai_model,
            base_url=cfg.ai_base_url,
            available_models=available_names,
            status_code="ready",
            message=f"Local llama.cpp server ready with model '{cfg.ai_model}'.",
            setup_instructions=[],
        )

    async def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_retries: Optional[int] = None,
        temperature: float = 0.1,
        max_tokens: int = 2048,
        repeat_penalty: float = 1.08,
    ) -> Dict[str, Any]:
        """
        Sends an OpenAI-compatible chat completion request to local llama.cpp server
        expecting strict JSON back. Serializes concurrent local inference calls via per-loop
        locking to avoid exhausting llama-server's KV cache, retries transient timeouts or
        malformed outputs once, and never returns fabricated responses.
        """
        cfg = self._effective_settings()
        if not cfg.ai_enabled:
            raise AIConnectionError(
                "AI integration is disabled (AI_ENABLED=false). Core OptiForge optimization algorithms remain usable."
            )
        if cfg.ai_provider != "llama_cpp":
            raise AIServiceError(f"Unsupported AI_PROVIDER '{cfg.ai_provider}'. Expected 'llama_cpp'.")

        async with self._get_inference_lock():
            return await self._execute_chat_json(
                cfg=cfg,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_retries=max_retries,
                temperature=temperature,
                max_tokens=max_tokens,
                repeat_penalty=repeat_penalty,
            )

    async def _execute_chat_json(
        self,
        *,
        cfg: AISettings,
        system_prompt: str,
        user_prompt: str,
        max_retries: Optional[int],
        temperature: float,
        max_tokens: int,
        repeat_penalty: float,
    ) -> Dict[str, Any]:
        retries = cfg.max_retries if max_retries is None else max(0, max_retries)
        timeout = httpx.Timeout(cfg.read_timeout, connect=cfg.connect_timeout)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        last_err: Optional[Exception] = None
        for attempt in range(retries + 1):
            attempt_messages = list(messages)
            if attempt > 0 and isinstance(last_err, AIMalformedResponseError):
                attempt_messages.append({
                    "role": "user",
                    "content": "Your previous output was not valid JSON. Respond ONLY with one valid JSON object matching the schema.",
                })

            request_body = {
                "model": cfg.ai_model,
                "messages": attempt_messages,
                "stream": False,
                "cache_prompt": True,
                "temperature": temperature,
                "repeat_penalty": repeat_penalty,
                "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
                "chat_template_kwargs": {"enable_thinking": False},
            }

            try:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    resp = await client.post(f"{cfg.ai_base_url}/v1/chat/completions", json=request_body)
            except (httpx.ConnectError, httpx.NetworkError) as ex:
                raise AIConnectionError(
                    f"Cannot connect to local llama.cpp server at {cfg.ai_base_url}. "
                    "Start llama-server with your Qwen3 4B GGUF model on port 8080."
                ) from ex
            except httpx.TimeoutException as ex:
                last_err = AITimeoutError(
                    f"Local llama.cpp model '{cfg.ai_model}' timed out waiting for a response. "
                    "Check GPU offloading (-ngl) or reduce prompt/context size."
                )
                if attempt < retries:
                    continue
                raise last_err from ex
            except Exception as ex:
                raise AIServiceError(f"HTTP error calling llama.cpp server: {str(ex)}") from ex

            if resp.status_code == 404:
                raise AIModelNotLoadedError(
                    f"Model '{cfg.ai_model}' or chat endpoint was not found on llama.cpp server at {cfg.ai_base_url}."
                )
            if resp.status_code == 503:
                last_err = AIModelNotLoadedError(
                    f"llama.cpp server is still loading or does not have '{cfg.ai_model}' ready yet."
                )
                if attempt < retries:
                    continue
                raise last_err
            if resp.status_code >= 400:
                detail = resp.text[:400]
                lowered = detail.lower()
                if "model" in lowered and ("not found" in lowered or "not loaded" in lowered or "unavailable" in lowered):
                    raise AIModelNotLoadedError(
                        f"Configured model '{cfg.ai_model}' is not loaded on llama.cpp server: {detail}"
                    )
                raise AIServiceError(f"llama.cpp server returned HTTP {resp.status_code}: {detail}")

            try:
                data = resp.json()
            except Exception as ex:
                last_err = AIMalformedResponseError(f"llama.cpp server returned non-JSON HTTP body: {ex}")
                if attempt < retries:
                    continue
                raise last_err from ex

            try:
                raw_content = _extract_choice_content(data)
                return _extract_json_from_text(raw_content)
            except AIMalformedResponseError as ex:
                last_err = ex
                if attempt < retries:
                    continue
                raise

        raise last_err or AIServiceError("Unknown llama.cpp service failure.")


global_llama_cpp_client = LlamaCppClient()
