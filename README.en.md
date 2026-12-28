# Coding Agent
> Korean README: [README.md](README.md)

Streamlit coding workbench | **Agent engine: [deepagents-code](https://pypi.org/project/deepagents-code/)** | Model: Ollama `gemma4:31b`

```mermaid
flowchart TB
    App["<b>1. User Interface</b><br/>Streamlit UI · app.py"] <--> ChatData[("ThreadStore<br/>data/threads.json<br/>data/messages/*.json")]
    App --> Bridge["<b>2. Bridge</b><br/>DeepAgentsBridge<br/>coding_agent/bridge.py"]
    Bridge --> Agent["<b>3. Agent</b><br/>deepagents-code<br/>LangGraph · create_cli_agent()"]
    Agent <--> Checkpoints[("SqliteSaver<br/>data/checkpoints.sqlite")]
    Agent <--> Ollama["<b>4. Model</b><br/>Ollama<br/>gemma4:31b"]
    Agent --> Tools["Agent tools"]
    Tools --> Workspace["<b>workspace/</b><br/>uploads/<br/>outputs/excel_agent/"]
    Tools --> ExcelTools["<b>5. Excel Analysis</b><br/>analyze_excel<br/>transform_excel"]
    ExcelTools --> Analyzer["excel_ai_analyzer<br/>Separate Python subprocess"]
    Analyzer -->|"Save results"| Workspace

    classDef ui fill:#dceaf7,stroke:#315b80,color:#17212b
    classDef bridge fill:#e2f0d9,stroke:#4f7a3d,color:#17212b
    classDef agent fill:#fff0d5,stroke:#9b7130,color:#17212b
    classDef runtime fill:#fbe2d2,stroke:#a45d38,color:#17212b
    classDef excel fill:#ebe2f5,stroke:#71558f,color:#17212b
    class App,ChatData ui
    class Bridge bridge
    class Agent,Checkpoints,Tools agent
    class Ollama,Workspace runtime
    class ExcelTools,Analyzer excel
```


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
