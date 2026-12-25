import requests
from contextvars import ContextVar

# per-request (provider, key); never stored or logged
creds = ContextVar("creds", default=("", ""))
from .config import settings

class LLMError(RuntimeError):
    pass

def complete(messages, provider=None):
    user_provider, user_key = creds.get()
    provider = (provider or user_provider or settings.llm_provider).lower()
    if provider == "groq":
        key, model = user_key or settings.groq_api_key, settings.groq_model
        if not key:
            raise LLMError("Add your Groq API key in API settings.")
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0},
            timeout=60,
        )
        if response.status_code >= 400:
            raise LLMError(f"Groq error {response.status_code}: {response.text[:300]}")
        return response.json()["choices"][0]["message"]["content"]
    if provider == "gemini":
        key, model = user_key or settings.gemini_api_key, settings.gemini_model
        if not key:
            raise LLMError("Add your Gemini API key in API settings.")
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = [{"role": "model" if m["role"] == "assistant" else "user",
                     "parts": [{"text": m["content"]}]} for m in messages if m["role"] != "system"]
        payload = {"contents": contents, "generationConfig": {"temperature": 0}}
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        response = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": key}, json=payload, timeout=60,
        )
        if response.status_code >= 400:
            raise LLMError(f"Gemini error {response.status_code}: {response.text[:300]}")
        try:
            return response.json()["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError):
            raise LLMError("Gemini returned no generated text.")
    raise LLMError("LLM_PROVIDER must be groq or gemini.")
