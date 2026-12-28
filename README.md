# Coding Agent
> English README: [README.en.md](README.en.md)

Streamlit 기반 코딩 워크벤치 | **에이전트 엔진: [deepagents-code](https://pypi.org/project/deepagents-code/)** | 모델: Ollama `gemma4:31b`

```mermaid
flowchart TB
    App["<b>1. 사용자 화면</b><br/>Streamlit UI · app.py"] <--> ChatData[("ThreadStore<br/>data/threads.json<br/>data/messages/*.json")]
    App --> Bridge["<b>2. 브리지</b><br/>DeepAgentsBridge<br/>coding_agent/bridge.py"]
    Bridge --> Agent["<b>3. 에이전트</b><br/>deepagents-code<br/>LangGraph · create_cli_agent()"]
    Agent <--> Checkpoints[("SqliteSaver<br/>data/checkpoints.sqlite")]
    Agent <--> Ollama["<b>4. 모델</b><br/>Ollama<br/>gemma4:31b"]
    Agent --> Tools["에이전트 도구"]
    Tools --> Workspace["<b>workspace/</b><br/>uploads/<br/>outputs/excel_agent/"]
    Tools --> ExcelTools["<b>5. Excel 분석</b><br/>analyze_excel<br/>transform_excel"]
    ExcelTools --> Analyzer["excel_ai_analyzer<br/>별도 Python 서브프로세스"]
    Analyzer -->|"결과 저장"| Workspace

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


## 실행

### 팀 서버 (Docker)

브라우저만 접속하면 됩니다.

- 주소: [http://bigsoft.iptime.org:51101/](http://bigsoft.iptime.org:51101/)

```bash
cd ~/coding-agent
sudo docker compose up -d --build
```

Excel 기능을 쓰려면 `excel_ai_analyzer`가 `coding-agent`와 같은 상위 폴더에 있어야 합니다. 다른 위치라면 `.env`에 `EXCEL_ANALYZER_DIR`을 지정합니다. 첫 시작 때는 Excel 환경을 설치하느라 몇 분 걸립니다. 그동안 사이드바에 "Excel tools are unavailable"이 뜨는 건 정상입니다.

### 로컬

```bash
# uv가 없으면 설치
curl -LsSf https://astral.sh/uv/install.sh | sh

git clone https://github.com/eunbijoel/coding_agent.git
cd coding_agent
chmod +x run_app.sh
./run_app.sh
```

또는 수동으로:

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
streamlit run app.py
```

Excel 기능을 쓰려면 `excel_ai_analyzer`와 그 `.venv`가 필요합니다. 기본 위치는 `coding_agent`와 같은 상위 폴더(`../excel_ai_analyzer`)이고, 다른 위치라면 `CODING_AGENT_EXCEL_ROOT`와 `CODING_AGENT_EXCEL_PYTHON`을 지정합니다.

### 파일 위치

| 경로 | 설명 |
| --- | --- |
| `uploads/` | 채팅에 첨부한 파일. 새 채팅을 열어도 남습니다 |
| `outputs/excel_agent/` | Excel 분석·변환 결과. Files에서 볼 수 있습니다 |
| `workspace/`의 나머지 | 에이전트가 만들거나 고친 파일 |

Excel 분석 중 나온 경고는 채팅의 도구 실행 줄 아래 노란 칸으로 보입니다.

### Workbench

사이드바 Files에서 파일을 선택하면 오른쪽에 열립니다.


| 영역           | 설명                                                                                           |
| ------------ | -------------------------------------------------------------------------------------------- |
| **Header**   | 파일명 · `Modified`(저장 안 된 변경) · 상대경로. 버튼: **Changes**, **Preview**, **▶ Run**, **Save**, **⋯** |
| **Editor**   | 일반 파일은 `text_area`. `.md`는 **Preview / Source** 탭                                            |
| **Changes**  | 에이전트가 수정한 diff가 있을 때 Header **Changes** → 하단 expander                                        |
| **Terminal** | 하단 접이식 — 명령 입력, Run/Stop, History (에이전트 shell과 별도)                                           |


## 실행 환경 및 테스트 예시

상세 실행 방법, 시스템 규격, 테스트 프롬프트와 측정 결과는
[실행·검증 가이드](EXECUTION_GUIDE.md)를 참고하세요.

<img width="1280" height="595" alt="photo_2026-10-05 22 20 12" src="https://github.com/user-attachments/assets/cf31fe3b-2609-491d-aa15-a8a99f6695a5" />


### Limitations:

- **Terminal**은 PTY가 아닙니다. `input()` 같은 대화형 입력은 지원하지 않습니다.
- Header **▶ Run**은 `python3 '<file>'`을 Terminal에서 실행합니다. 소스에 `input()`이 있으면 경고만 표시하고 자동 실행하지 않습니다.
- **Preview**는 파일 종류에 따라 동작이 다릅니다. `.md`는 Editor 탭, HTML/웹앱은 별도 프리뷰 모드입니다.
- 바이너리 파일은 편집할 수 없습니다.

## 참고

- [https://pypi.org/project/deepagents-code/](https://pypi.org/project/deepagents-code/)
- [https://github.com/FeynmanZhou/tasking-agent](https://github.com/FeynmanZhou/tasking-agent) (DeepAgentsBridge / 이벤트 정규화 UX)
- Excel Analyzer subprocess integration: [Jihei-Boun](https://github.com/Jihei-Boun) (`excel_ai_analyzer` / I2 integrate)
