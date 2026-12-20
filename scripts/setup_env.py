#!/usr/bin/env python3
"""Fill in agent/.env, then ask the agent one question to prove it works.

The setup scripts run this last. Press Enter to skip it when you do not have
the server address yet, then run this file by itself once you do.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / "agent" / ".env"
EXAMPLE = ROOT / "agent" / ".env.example"
# Where the values often end up by mistake; Notepad likes to add ".txt".
MISPLACED = [ROOT / "agent" / ".env.txt", ROOT / ".env.txt", ROOT / ".env"]

# OpenRouter needs a model name. This one picks any free model.
OPENROUTER_MODEL = "openrouter/free"

LABELS = {
    "LLM_BASE_URL": "Alamat server dari panitia (LLM_BASE_URL)",
    "LLM_API_KEY": "Key dari panitia (LLM_API_KEY)",
}


def read_text(path: Path) -> str:
    """Read a file saved by any editor, including Notepad's UTF-16."""
    data = path.read_bytes()
    is_utf16 = data[:2] in (b"\xff\xfe", b"\xfe\xff")
    text = data.decode("utf-16" if is_utf16 else "utf-8-sig", errors="replace")
    return text.replace("\r\n", "\n")


def save(text: str) -> None:
    ENV.write_text(text, encoding="utf-8", newline="\n")


def clean(key: str, value: str) -> str:
    """Forgive common paste mistakes: quotes, "KEY=", "Bearer ", extra path."""
    value = re.sub(rf"^\s*{key}\s*=", "", value).strip().strip("\"'").strip()
    if key == "LLM_API_KEY":
        return re.sub(r"^Bearer\s+", "", value, flags=re.IGNORECASE)
    if key != "LLM_BASE_URL":
        return value
    value = re.sub(r"/chat/completions/?$", "", value).rstrip("/")
    if value and "://" not in value:
        is_local = value.startswith(("localhost", "127."))
        value = f"{'http' if is_local else 'https'}://{value}"
    return value


def get_value(text: str, key: str) -> str:
    found = re.findall(rf"^[ \t]*{key}[ \t]*=(.*)$", text, flags=re.MULTILINE)
    return clean(key, found[-1]) if found else ""


def set_value(text: str, key: str, value: str) -> str:
    line = f"{key}={value}"
    text, count = re.subn(
        rf"^[ \t]*{key}[ \t]*=.*$", lambda _: line, text, flags=re.MULTILINE
    )
    return text if count else f"{text.rstrip()}\n{line}\n"


def choose_model(text: str) -> str:
    """Fill in a model for OpenRouter. Other servers use the project's default."""
    on_openrouter = "openrouter.ai" in get_value(text, "LLM_BASE_URL")
    model = get_value(text, "LLM_MODEL")
    if on_openrouter and not model:
        return set_value(text, "LLM_MODEL", OPENROUTER_MODEL)
    if not on_openrouter and model == OPENROUTER_MODEL:
        return set_value(text, "LLM_MODEL", "")  # left over from OpenRouter
    return text


def is_complete(text: str) -> bool:
    return all(get_value(text, key) for key in LABELS)


def load() -> str:
    """Return agent/.env with gaps filled from misplaced copies."""
    text = read_text(ENV if ENV.exists() else EXAMPLE)
    for key in LABELS:
        value = get_value(text, key)
        for path in MISPLACED:
            if not value and path.is_file():
                value = get_value(read_text(path), key)
                if value:
                    print(f"{key} diambil dari {path.relative_to(ROOT)}.")
        text = set_value(text, key, value)
    return text


def ask(text: str, key: str) -> str:
    """Ask for one value. Enter keeps the current one."""
    hint = "Enter = tetap" if get_value(text, key) else "Enter = lewati"
    answer = clean(key, input(f"{LABELS[key]}, {hint}: "))
    return set_value(text, key, answer) if answer else text


def live_test() -> bool:
    print("\nMencoba bertanya ke agent...", flush=True)
    try:
        result = subprocess.run(
            [sys.executable, str(ROOT / "run.py"), "what day is it?"],
            cwd=ROOT,
            timeout=120,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
    except subprocess.TimeoutExpired:
        print("Server tidak menjawab dalam 2 menit.")
        return False
    if result.returncode == 0:
        print(result.stdout.strip())
        return True
    # Show only our own message; LiteLLM prints a lot of advice around it.
    ours = re.search(r"^error:.*", result.stderr, flags=re.MULTILINE | re.DOTALL)
    print(ours[0].strip() if ours else result.stderr.strip())
    return False


def command(script: str) -> str:
    """Return the command that runs a project script in this terminal."""
    if os.name != "nt":
        return f".venv/bin/python {script}"
    text = f".venv/Scripts/python.exe {script}"
    # Git Bash drops backslashes; cmd.exe does not accept forward slashes.
    return text if os.environ.get("SETUP_FROM_BASH") else text.replace("/", "\\")


def print_how_to_fill() -> None:
    print("Setelah mendapat alamat server dan key, pilih salah satu:")
    print(f"  - jalankan: {command('scripts/setup_env.py')}")
    print("  - atau isi LLM_BASE_URL dan LLM_API_KEY di file agent/.env, lalu simpan")
    print(f"    (khusus OpenRouter, isi juga LLM_MODEL={OPENROUTER_MODEL})")


def main() -> int:
    sys.stdout.reconfigure(errors="replace")  # the answer may contain emoji
    text = load()
    save(text)
    can_ask = sys.stdin.isatty()

    if can_ask and not is_complete(text):
        print("Belum dapat alamat atau key? Tekan Enter saja, bisa diisi nanti.")
        print("Tempel dengan klik kanan (Windows) atau Cmd+V / Ctrl+Shift+V, lalu Enter.")
        for key in LABELS:
            if not get_value(text, key):
                text = ask(text, key)
                save(text)
            if not get_value(text, key):
                break  # skipped, so do not ask for the rest either

    works = False
    while is_complete(text):
        text = choose_model(text)
        save(text)
        works = live_test()
        if works or not can_ask:
            break
        print("\nBelum berhasil. Periksa internet, lalu perbaiki nilai yang salah.")
        before = text
        for key in LABELS:
            text = ask(text, key)
        if text == before:
            break
        save(text)

    if works:
        print("\nSETUP SELESAI. Project siap dipakai.")
        print(f'Cara bertanya ke agent:\n   {command("run.py")} "what day is it?"')
    else:
        if is_complete(text):
            print("\nSETUP SELESAI, tetapi agent belum bisa menjawab.")
        else:
            print("\nSETUP SELESAI. Alamat server dan key bisa diisi nanti.")
        print_how_to_fill()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nDilewati.")
        print_how_to_fill()
        raise SystemExit(0)
