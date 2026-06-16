# AGENTS.md

## Cursor Cloud specific instructions

LocalWinClip is a **Windows-targeted** Python desktop app: a system-tray utility that
captures selected text via a global hotkey and transforms it with an in-process local
GGUF LLM (SmolLM3). There is no client/server, no database, and no network ports.

### Environment
- Dependencies are managed with `uv` into a project venv at `.venv` (the startup update
  script handles install). `uv` lives at `$HOME/.local/bin/uv`.
- Run things with `uv run python ...` or `.venv/bin/python ...`.
- Python 3.12. No lint tooling is configured in this repo.

### What runs on the Linux cloud VM vs. what does not
- **Tests run on Linux**: `uv run python -m pytest -v` (24 tests; they mock the GUI and
  model, so no model download is needed).
- **The core LLM pipeline runs on Linux.** `localwinclip.llm.invoke_model` and the skills
  in `localwinclip.skills.*` work headlessly. To exercise core functionality without the
  GUI, import `localwinclip.registry` / `localwinclip.skills.{grammar,summary,translation}`
  and call `execute("...")`, or call `llm._ensure_model_loaded(on_progress=print)` first.
- **The full GUI flow does NOT run on this Linux VM.** `localwinclip.app.main`
  (`uv run python -m localwinclip`) wires up `keyboard.add_hotkey` (global hooks need root
  on Linux), a `pystray` system-tray icon, and Tkinter popups — this is Windows-only and
  should not be expected to start here. Validate behavior via pytest and the headless skill
  pipeline instead.
- **Building (`scripts/build.ps1`, PyInstaller, Inno Setup) is Windows-only** (PowerShell)
  and is not runnable on this VM.

### Model file (non-obvious)
- On first inference the app downloads `SmolLM3-Q4_K_M.gguf` (~1.8 GB) from
  `huggingface.co` to `localwinclip/models/` (gitignored). This requires outbound network
  once; afterward inference is fully offline. The downloaded file persists in the VM
  snapshot, so subsequent sessions skip the download.
