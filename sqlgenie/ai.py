import json
import urllib.request
import urllib.error

SYSTEM_PROMPT = (
    "You are a SQL expert. Convert natural language questions to SQL queries. "
    "Return ONLY the SQL query, no explanation, no markdown formatting."
)

SYSTEM_PROMPT_WITH_SCHEMA = (
    "You are a SQL expert. Convert natural language questions to SQL queries. "
    "Use the provided table schemas to generate accurate queries. "
    "Return ONLY the SQL query, no explanation, no markdown formatting."
)


def build_messages(question, schemas=None):
    system = SYSTEM_PROMPT_WITH_SCHEMA if schemas else SYSTEM_PROMPT
    if schemas:
        schema_text = "\n".join(
            f"Table: {name}\nColumns: {cols}" for name, cols in schemas
        )
        system += f"\n\nAvailable table schemas:\n{schema_text}"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": question},
    ]


def _call_openai(messages, api_key, model="gpt-4o-mini"):
    body = json.dumps({
        "model": model,
        "messages": messages,
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"].strip()


def _call_anthropic(messages, api_key, model="claude-3-haiku-20240307"):
    system = None
    user_msg = None
    for m in messages:
        if m["role"] == "system":
            system = m["content"]
        elif m["role"] == "user":
            user_msg = m["content"]
    body = json.dumps({
        "model": model,
        "max_tokens": 1024,
        "system": system or "",
        "messages": [{"role": "user", "content": user_msg or ""}],
    }).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    text = ""
    for block in data.get("content", []):
        if block.get("type") == "text":
            text += block["text"]
    return text.strip()


def _call_ollama(messages, model="llama3.2", base_url="http://localhost:11434"):
    body = json.dumps({
        "model": model,
        "messages": messages,
        "stream": False,
    }).encode()
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/chat",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read())
    return data["message"]["content"].strip()


def generate_sql(question, provider="openai", api_key=None, model=None, schemas=None, ollama_url=None):
    messages = build_messages(question, schemas)

    if provider == "openai":
        if not api_key:
            raise ValueError("OpenAI API key required. Set via: sqlgenie config set OPENAI_API_KEY <key>")
        return _call_openai(messages, api_key, model or "gpt-4o-mini")

    elif provider == "anthropic":
        if not api_key:
            raise ValueError("Anthropic API key required. Set via: sqlgenie config set ANTHROPIC_API_KEY <key>")
        return _call_anthropic(messages, api_key, model or "claude-3-haiku-20240307")

    elif provider == "ollama":
        return _call_ollama(messages, model or "llama3.2", ollama_url or "http://localhost:11434")

    else:
        raise ValueError(f"Unknown provider: {provider}. Choose: openai, anthropic, ollama")
