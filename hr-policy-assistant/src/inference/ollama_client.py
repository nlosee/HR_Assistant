"""
Ollama Inference Client
========================
Handles communication with a locally-running Ollama instance.

Design notes:
  - Uses the Ollama REST API (no SDK dependency needed)
  - Supports streaming and non-streaming responses
  - Keeps a clean API boundary so the model runtime can be
    swapped (e.g., LM Studio, vLLM) without touching the RAG logic
  - All inference stays on local infrastructure
"""

import json
import time
from dataclasses import dataclass
from typing import Optional

import requests


@dataclass
class InferenceResult:
    """Structured result from a model inference call."""
    response_text: str
    model: str
    prompt_version: str
    total_duration_ms: float
    eval_token_count: int
    tokens_per_second: float
    prompt_tokens: int
    metadata: dict


class OllamaClient:
    """
    Client for local Ollama inference.

    Connects to a locally-running Ollama server — designed for
    on-premise deployment where no data leaves the network.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3.2",
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate(
        self,
        prompt: str,
        prompt_version: str = "unknown",
        system_message: Optional[str] = None,
    ) -> InferenceResult:
        """
        Send a prompt to Ollama and return the full response.

        Args:
            prompt: The assembled prompt (system + context + question)
            prompt_version: Which prompt version was used (for logging)
            system_message: Optional system-level instruction

        Returns:
            InferenceResult with response text and performance metrics
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            },
        }

        if system_message:
            payload["system"] = system_message

        start_time = time.time()

        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()
        except requests.ConnectionError:
            return InferenceResult(
                response_text=(
                    "[ERROR] Could not connect to Ollama. "
                    "Make sure Ollama is running locally: `ollama serve`"
                ),
                model=self.model,
                prompt_version=prompt_version,
                total_duration_ms=0,
                eval_token_count=0,
                tokens_per_second=0,
                prompt_tokens=0,
                metadata={"error": "connection_failed"},
            )
        except requests.HTTPError as e:
            return InferenceResult(
                response_text=f"[ERROR] Ollama returned an error: {e}",
                model=self.model,
                prompt_version=prompt_version,
                total_duration_ms=0,
                eval_token_count=0,
                tokens_per_second=0,
                prompt_tokens=0,
                metadata={"error": str(e)},
            )

        elapsed_ms = (time.time() - start_time) * 1000

        # Extract metrics from Ollama's response
        total_duration = data.get("total_duration", 0) / 1_000_000  # ns → ms
        eval_count = data.get("eval_count", 0)
        eval_duration = data.get("eval_duration", 1)  # avoid div by zero
        tokens_per_sec = (eval_count / eval_duration * 1_000_000_000) if eval_duration else 0
        prompt_eval_count = data.get("prompt_eval_count", 0)

        return InferenceResult(
            response_text=data.get("response", ""),
            model=data.get("model", self.model),
            prompt_version=prompt_version,
            total_duration_ms=total_duration,
            eval_token_count=eval_count,
            tokens_per_second=round(tokens_per_sec, 1),
            prompt_tokens=prompt_eval_count,
            metadata={
                "ollama_total_duration_ns": data.get("total_duration"),
                "wall_clock_ms": round(elapsed_ms, 1),
            },
        )

    def chat(
        self,
        messages: list,
        prompt_version: str = "unknown",
    ) -> InferenceResult:
        """
        Use Ollama's chat endpoint (multi-turn format).

        Args:
            messages: List of {"role": "system"|"user"|"assistant", "content": str}
            prompt_version: Which prompt version was used (for logging)

        Returns:
            InferenceResult with response text and performance metrics
        """
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
            },
        }

        start_time = time.time()

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()
        except requests.ConnectionError:
            return InferenceResult(
                response_text="[ERROR] Could not connect to Ollama.",
                model=self.model,
                prompt_version=prompt_version,
                total_duration_ms=0,
                eval_token_count=0,
                tokens_per_second=0,
                prompt_tokens=0,
                metadata={"error": "connection_failed"},
            )
        except requests.HTTPError as e:
            return InferenceResult(
                response_text=f"[ERROR] Ollama error: {e}",
                model=self.model,
                prompt_version=prompt_version,
                total_duration_ms=0,
                eval_token_count=0,
                tokens_per_second=0,
                prompt_tokens=0,
                metadata={"error": str(e)},
            )

        elapsed_ms = (time.time() - start_time) * 1000
        msg = data.get("message", {})
        total_duration = data.get("total_duration", 0) / 1_000_000
        eval_count = data.get("eval_count", 0)
        eval_duration = data.get("eval_duration", 1)
        tokens_per_sec = (eval_count / eval_duration * 1_000_000_000) if eval_duration else 0

        return InferenceResult(
            response_text=msg.get("content", ""),
            model=data.get("model", self.model),
            prompt_version=prompt_version,
            total_duration_ms=total_duration,
            eval_token_count=eval_count,
            tokens_per_second=round(tokens_per_sec, 1),
            prompt_tokens=data.get("prompt_eval_count", 0),
            metadata={"wall_clock_ms": round(elapsed_ms, 1)},
        )

    def check_health(self) -> dict:
        """Check if Ollama is running and the target model is available."""
        try:
            # Check server
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            resp.raise_for_status()
            models = resp.json().get("models", [])
            model_names = [m["name"] for m in models]

            return {
                "server_reachable": True,
                "available_models": model_names,
                "target_model_available": any(
                    self.model in name for name in model_names
                ),
                "target_model": self.model,
            }
        except Exception as e:
            return {
                "server_reachable": False,
                "error": str(e),
                "target_model": self.model,
            }


# ── Standalone usage ──
if __name__ == "__main__":
    client = OllamaClient()
    health = client.check_health()
    print("Ollama Health Check:")
    for k, v in health.items():
        print(f"  {k}: {v}")
