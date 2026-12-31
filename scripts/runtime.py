"""Scope the agent workflow to Astra 6.3. This is a compatibility check, not authentication."""
import os
import re

MODEL = "gpt-6.3-astra"
HOSTS = ("codex", "chatgpt-work")


def normalized(label):
    return re.sub(r"[-_ ]+", "-", label.strip().lower()).strip("-")


def require_session(host, model, basis, environment=None):
    env = os.environ if environment is None else environment
    if host not in HOSTS or basis not in ("host", "user-confirmed"):
        raise ValueError("Use Codex or ChatGPT Work. Check the active model in the picker.")
    if normalized(model or "") != MODEL:
        raise ValueError("Select GPT-6.3 Astra in Codex or ChatGPT Work before reviewing a clip.")
    for key in ("CODEX_MODEL", "OPENAI_ACTIVE_MODEL", "CHATGPT_ACTIVE_MODEL"):
        active = env.get(key)
        if active and normalized(active) != MODEL:
            raise ValueError("Model metadata conflicts with Astra 6.3. Stop and check the active selector.")
    if env.get("CODEX_INTERNAL_ORIGINATOR_OVERRIDE") == "codex_work_desktop" and host != "chatgpt-work":
        raise ValueError("This is ChatGPT Work. Select the matching host.")
    return dict(host=host, model=MODEL, selection_source=basis)
