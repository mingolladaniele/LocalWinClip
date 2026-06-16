<div align="center">

# LocalWinClip

<img src="assets/localwinclip-icon.png" alt="LocalWinClip" width="256">

**Local AI on your clipboard. Nothing leaves your PC.**

LocalWinClip runs a small language model on your Windows machine to transform selected text with a single hotkey. Your text is never uploaded, logged, or sent to a cloud API.

</div>

## Demo

Select text, press `Ctrl+Alt`, pick a skill, and copy the result - all without leaving your app.

https://github.com/user-attachments/assets/7bb86880-bbf9-4a4c-86fe-2f118e6d4bbc

## Why LocalWinClip

- **100% local processing** - Selected text is handled on your machine by a local GGUF model (SmolLM3). No OpenAI, no SaaS backend, no account.
- **No telemetry** - No analytics, crash reporters, or usage tracking. The app does not phone home.
- **Offline after setup** - Once the model is cached, skills work without an internet connection.
- **Minimal network use** - The only network call is a one-time Hugging Face download of the model file (~1.9 GB). User text is never transmitted.
- **Clipboard-safe** - Auto-copy restores your previous clipboard contents after capture.
- **Easy model swap** - Edit `config.json` under `%LOCALAPPDATA%\LocalWinClip\` to point at a different GGUF; restart the app.

## Features

Built-in skills:

- **Translate** - Translate selected text into the language set in `config.json` (default: English).
- **Fix grammar** - Correct spelling, grammar, and punctuation while keeping the original language.
- **Summarize** - Condense the selection into a short summary.

**Custom skills without code** - Add, edit, or remove skills from a simple in-app menu. Press `Ctrl+Alt`, choose **+ New skill**, or open **Manage custom skills...** from the system tray. Your selected text is injected automatically into each skill prompt.

Custom skills are stored in `%LOCALAPPDATA%\LocalWinClip\custom_skills.json` and appear in the menu immediately.

## How it works

1. Select text in any application.
2. Press `Ctrl+Alt` (selection is copied automatically).
3. Choose a skill with `Up` / `Down`, then press `Enter`.
4. Review the result and press `Enter` again to copy it to the clipboard.

Press `N` in the skill menu to create a new custom skill.

**Important:** LocalWinClip has no main window. It runs in the **system tray** near the clock (click `^` if hidden). On first launch you will see a short welcome dialog.

The model downloads once to `%LOCALAPPDATA%\LocalWinClip\models\` (~1.9 GB). After that, skills work offline.

## Configuration

User-editable settings live in `%LOCALAPPDATA%\LocalWinClip\config.json`. The file is created automatically on first run with built-in defaults. Restart the app after changing model settings.

Example:

```json
{
  "target_lang": "French",
  "model_file": "SmolLM3-Q4_K_M.gguf",
  "model_url": "https://huggingface.co/ggml-org/SmolLM3-3B-GGUF/resolve/main/SmolLM3-Q4_K_M.gguf",
  "context_size": 2048,
  "temperature": 0
}
```

| Field | Description |
| --- | --- |
| `target_lang` | Target language for the Translate skill |
| `model_file` | GGUF filename stored under `models\` |
| `model_url` | HTTPS download URL used when the model file is missing |
| `context_size` | Model context window (tokens) |
| `temperature` | Sampling temperature (`0` = deterministic) |

Invalid or missing fields fall back to built-in defaults so the app still starts.

Power users can override any field with environment variables, for example `LOCALWINCLIP_TARGET_LANG=German`.

## Change the target language

Open `%LOCALAPPDATA%\LocalWinClip\config.json` and set `target_lang`:

```json
{
  "target_lang": "French"
}
```

Restart the app. The Translate skill will use the new language in its prompt and menu description.

## Add a custom skill (menu)

1. Press `Ctrl+Alt` with text selected.
2. Choose **+ New skill** (or press `N`).
3. Enter a title, optional description, and instructions. Your selected text is added automatically.
4. Click **Add skill**. The skill appears in the menu immediately.

To edit or delete custom skills: right-click the tray icon, then **Manage custom skills...**

## Add a built-in skill (Python)

For developers who want skills in code: plain Python modules under `localwinclip/skills/` plus one entry in `localwinclip/registry.py`.

**1. Create `localwinclip/skills/my_skill.py`**

```python
from .. import llm


def execute(source_text):
    user_prompt = (
        "Rewrite the following text in a more formal tone. "
        "Output only the rewritten text:\n\n"
        f"{source_text}"
    )
    return llm.invoke_model(user_prompt)
```

**2. Register it in `localwinclip/registry.py`**

```python
from .skills import grammar, my_skill, summary, translation

_BUILTIN_CATALOG: tuple[SkillEntry, ...] = (
    # ... existing skills ...
    SkillEntry(
        id="formal",
        title="Make formal",
        description="Rewrite the selection in a more formal tone.",
        execute=my_skill.execute,
    ),
)
```

**3. Restart the app.**

## Run from source (developers)

```powershell
uv venv .venv
uv pip install -r requirements.txt -r requirements-dev.txt
uv run python -m localwinclip
```

Or use the root shim: `uv run python main.py`

Requires Python 3.12+ and Visual Studio 2022 C++ build tools for `llama-cpp-python`.

## Build from source

```powershell
.\scripts\build.ps1
```

This runs tests, builds `dist\LocalWinClip\LocalWinClip.exe` with PyInstaller, and creates `dist\LocalWinClip-Setup.exe` if [Inno Setup 6](https://jrsoftware.org/isinfo.php) is installed.

## Tests

```powershell
uv run python -m pytest -v
```

## Install (Windows)

Download the latest release from [GitHub Releases](https://github.com/mingolladaniele/LocalWinClip/releases).

### Option A: Installer (recommended)

1. Download `LocalWinClip-Setup.exe`.
2. Run the installer (no admin rights required).
3. Leave **Start LocalWinClip when Windows starts** checked if you want it always available.
4. Look for the **LocalWinClip icon in the system tray** near the clock.

### Option B: Portable (no install)

1. Download `LocalWinClip-portable.zip`.
2. Extract the folder anywhere.
3. Run `LocalWinClip.exe`. No terminal window appears; the app stays in the system tray.

Select text anywhere and press **Ctrl+Alt** to open the skill menu.
