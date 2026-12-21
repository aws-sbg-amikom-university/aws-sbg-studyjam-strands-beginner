# Strands Agentic Beginner Starter

A small AI agent built with **[Strands Agents](https://strandsagents.com)**, the open-source agent SDK from AWS. It answers questions and calls a Python function, called a **tool**, when it needs today's date.

## The only places you need

| Place | What you do there |
|---|---|
| `run.py` | Run it to ask the agent a question |
| `agent/agent.py` | Switch tools on |
| `tools/` | Finish one tool, then build your own |

Everything else supports these. You can ignore it during the session.

<details>
<summary>What the other files do</summary>

```text
agent/
  .env               your key and server address (never share this file)
  .env.example       template for agent/.env
  chat_model.py      connects the agent to the LLM through LiteLLM
  rag.py             reads the menu PDF and searches it
data/
  menu.pdf           menu of "Warung Nirmala", 16 dishes
  members.json       15 members and their purchases in November, for the mini challenge
  members.xlsx       the same member data as a spreadsheet, to look at
  menu_index.json    search index, created automatically
scripts/             helpers used by the setup
requirements.txt     packages the setup installs
setup.cmd            setup for Windows
setup.sh             setup for macOS and Linux
```

</details>

---

## Quick Start

### 1. Run the setup

**Windows**

1. Got a ZIP? Right-click it, choose **Extract All**, change the location to `C:\studyjam`, then extract. The suggested location in Downloads is often too long for Windows.
2. Open the project folder, the one that contains `setup.cmd`.
3. Click the address bar of that window, type `cmd`, and press Enter.
4. In the black window, run:

```bat
.\setup.cmd
```

Do not double-click `setup.cmd`: Windows may block a double-clicked file that came from a ZIP, while the steps above work.

**macOS and Linux** (also WSL and Codespaces): open a terminal in the project folder and run:

```bash
bash setup.sh
```

No `unzip` on Linux? Extract the ZIP with `python3 -m zipfile -e aws-sbg-studyjam-strands-beginner.zip .`

The setup installs everything the project needs, including Python, without touching the Python you already have. It then tests the project, asks for the server address and key from the organisers, and asks the agent one question.

**No server address or key yet?** Press Enter to skip; the setup still finishes and `run.py --check` works without them. Once you have them, add them in one of two ways:

- Run `.venv/bin/python scripts/setup_env.py` (Windows: `.venv\Scripts\python.exe scripts\setup_env.py`). It asks for both values and tests them, without installing anything again.
- Or open `agent/.env` in any text editor, fill in `LLM_BASE_URL=` and `LLM_API_KEY=`, and save.

The first run downloads roughly 100 MB and needs 1 GB of free disk space, so do it before the event if you can. **If anything fails, run the same command again.** It continues where it stopped and keeps your key.

<details>
<summary>Manual setup, if you prefer to type the commands yourself</summary>

Install [`uv`](https://docs.astral.sh/uv/), then run:

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
cp agent/.env.example agent/.env
```

</details>

### 2. Run the offline check

On Windows, replace `.venv/bin/python` with `.venv\Scripts\python.exe` in every command below (in Git Bash, `.venv/Scripts/python.exe`).

Verify that imports, tools, and the menu RAG index work without needing an API key or network access:

```bash
.venv/bin/python run.py --check
```

Expected output looks like:

```text
OK date=2026-12-17 weekday=Thursday menu=16 items vocab=... words top(spicy fried rice)=Nasi Goreng Spesial
```

### 3. Check your LLM credentials

The setup saves them in `agent/.env`. To add or change them later, edit the file:

```ini
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://your-openai-compatible-endpoint/v1
# Optional: leave unset to use DEFAULT_MODEL from agent/agent.py.
# LLM_MODEL=netra-deepseek
```

`run.py` loads `agent/.env` first and falls back to a root `.env` if present. Empty values (`KEY=`) are ignored so they won't override shell environment variables.

### 4. Run the agent

Ask the default question (`"what is today's date?"`) or pass your own prompt:

```bash
.venv/bin/python run.py
.venv/bin/python run.py "what day is it?"
.venv/bin/python run.py --json "what is today's date?"
```

---

## Practice: Give the Agent More Tools

Ask `"what food do you have?"` first. The agent does not know, because its menu tools are switched off.

**Step 1. Switch on `list_food`**

1. Open [`agent/agent.py`](agent/agent.py) and find `tools=[`.
2. Remove the `#` in front of `list_food,` and save.
3. Ask `"what food do you have?"` again. You should see `Tool call: list_food({})`.

**Step 2. Finish `search_menu`**

1. Open [`tools/search_menu.py`](tools/search_menu.py).
2. Replace the `TODO 1` line with `@tool`.
3. Replace the `TODO 2` text with your own words: what the tool does, and when to use it.
4. Switch it on in `agent/agent.py`, the same way as step 1.
5. Ask `"I want something spicy"`. You should see `Tool call: search_menu(...)`.

**Asking in Indonesian?** The menu is written in English. Add "The query must be in English." to your description, so the agent searches for `spicy` instead of `pedas`.

**See `unrecognized tool specification`?** `@tool` is missing above the function, or it still has a `#` in front of it.

---

## Mini Challenge

<details>
<summary>Wait for the presenter before you open this</summary>

**The task.** Warung Nirmala has a membership program called Nirmala Member. In a team of 2 or 3, build **one new tool** that uses the member data to solve a real problem for a member or the owner.

**The rules**

- Your tool must use the member data in `data/members.json`. You can use the menu too. Open `data/members.xlsx` to see what is inside.
- No extra packages and no other APIs.
- AI help is allowed, but every member must be able to explain your code.

**How to start**

1. Open [`tools/my_tool.py`](tools/my_tool.py). Rename the function, write what it does and when to use it, then write your code.
2. Switch on `my_tool,` in `agent/agent.py`. Keep that line as it is, even after you rename your function.
3. Ask the agent a question that needs your tool.

**Ideas:** how many points an order will earn, the busiest day of the week, or the most popular time of day.

**Scoring**

| What the judges look at | Points |
|---|---|
| It works live: the output shows your tool and a correct answer | 30 |
| The agent uses your tool for the right questions, and only those | 25 |
| Your team can explain how it works | 25 |
| The idea is useful or fun | 20 |

</details>

---

## How It Works

1. `run.py` sends your question, the instructions and the tool descriptions to the model.
2. The model decides whether it needs a tool, and asks for it by name.
3. Strands runs that Python function and sends the result back.
4. The model writes the final answer.

Open [`tools/get_current_date.py`](tools/get_current_date.py) to see a complete tool. Two things make it work:

- **`@tool`** above the function. Without it, Strands skips the function.
- **The docstring.** The model reads it to decide when to use the tool.

The agent can only use tools that are switched on in `tools=[...]` in [`agent/agent.py`](agent/agent.py).

---

## Smart App Control (Windows 11)

<details>
<summary>Only needed if you see "Windows blocked a package file"</summary>

Smart App Control blocks unsigned program files that Windows does not recognise. LiteLLM 1.92 and newer include such a file, so on some laptops the agent stops with:

```text
ImportError: DLL load failed while importing _rust: An Application Control policy has blocked this file.
```

**How this project avoids it.** It pins `litellm==1.91.5`, the last release written only in Python, so there is no LiteLLM file to block. That release needs Python 3.13 or older. Do not upgrade `litellm` or recreate `.venv` with Python 3.14.

**Already blocked?** Leave Smart App Control on and rebuild the environment:

1. Close every terminal and editor that uses this project.
2. Run `setup.cmd` again. It replaces a `.venv` made with another Python version, installs the pinned packages, and keeps `agent/.env`.

**Still blocked on another file?** Windows decides this online and the answer can change, so first try again later; the same file can be blocked now and allowed an hour from now. If you cannot wait, run the project on Linux instead, in [WSL](https://learn.microsoft.com/windows/wsl/install) or [GitHub Codespaces](https://github.com/features/codespaces), where Smart App Control does not apply (`bash setup.sh`).

Turning Smart App Control off is not needed. It lowers the protection of the whole laptop, and some Windows versions cannot turn it back on without a reset.

**Already turned it off?** The project works either way. To turn it back on, install the latest Windows updates, then open Windows Security > App & browser control > Smart App Control. If the switch is greyed out, that Windows version still needs a reset to enable it.

</details>
