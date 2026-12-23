# Coding Agent
> Korean README: [README.md](README.md)

Streamlit coding workbench | **Agent engine: [deepagents-code](https://pypi.org/project/deepagents-code/)** | Model: Ollama `gemma4:31b`

<img width="1024" height="572" alt="image" src="https://github.com/user-attachments/assets/6010e194-a4fe-462b-bfa9-c5ed26b05a3d" />


## Run

### Team server (Docker)

Open the browser only.

- URL: [http://bigsoft.iptime.org:51101/](http://bigsoft.iptime.org:51101/)

```bash
cd ~/coding-agent
sudo docker compose up -d --build
```

Excel features need `excel_ai_analyzer` in the same parent folder as `coding-agent`. If it lives elsewhere, set `EXCEL_ANALYZER_DIR` in `.env`. The first start takes a few minutes to install the Excel environment. While that runs, the sidebar showing "Excel tools are unavailable" is expected.

### Local

```bash
# Install uv if needed
curl -LsSf https://astral.sh/uv/install.sh | sh

git clone https://github.com/eunbijoel/coding_agent.git
cd coding_agent
chmod +x run_app.sh
./run_app.sh
```

Or manually:

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
streamlit run app.py
```

Excel features need `excel_ai_analyzer` and its `.venv`. The default location is the same parent folder (`../excel_ai_analyzer`). For another location, set `CODING_AGENT_EXCEL_ROOT` and `CODING_AGENT_EXCEL_PYTHON`.

### File locations

| Path | Description |
| --- | --- |
| `uploads/` | Files attached in chat. They stay after a new chat |
| `outputs/excel_agent/` | Excel analysis and transform results, visible in Files |
| Rest of `workspace/` | Files the agent creates or edits |

Warnings from an Excel analysis show in a yellow box under the tool line in chat.

### Workbench

Select a file in the sidebar Files Explorer to open it on the right.


| Area | Description |
| --- | --- |
| **Header** | Filename · `Modified` (unsaved changes) · relative path. Buttons: **Changes**, **Preview**, **▶ Run**, **Save**, **⋯** |
| **Editor** | Plain files use `text_area`. `.md` uses **Preview / Source** tabs |
| **Changes** | When the agent edited files: Header **Changes** → bottom expander |
| **Terminal** | Collapsible bottom panel — command input, Run/Stop, History (separate from the agent shell) |


## Runtime environment and test examples

For detailed run instructions, hardware notes, prompts, and measured results, see the
[execution / verification guide](EXECUTION_GUIDE.md).

<img width="1280" height="595" alt="photo_2026-10-05 22 20 12" src="https://github.com/user-attachments/assets/cf31fe3b-2609-491d-aa15-a8a99f6695a5" />


### Limitations:

- **Terminal** is not a PTY. Interactive `input()` is not supported.
- Header **▶ Run** runs `python3 '<file>'` in Terminal. If the source uses `input()`, it only warns and does not auto-run.
- **Preview** depends on file type: `.md` in Editor tabs; HTML/web apps use a separate preview mode.
- Binary files are not editable.

## References

- [https://pypi.org/project/deepagents-code/](https://pypi.org/project/deepagents-code/)
- [https://github.com/FeynmanZhou/tasking-agent](https://github.com/FeynmanZhou/tasking-agent) (DeepAgentsBridge / event-normalization UX)
- Excel Analyzer subprocess integration: [Jihei-Boun](https://github.com/Jihei-Boun) (`excel_ai_analyzer` / I2 integrate)
