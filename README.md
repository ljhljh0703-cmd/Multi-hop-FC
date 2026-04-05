# Multi-hop RAG with HoVer (Program-Guided Reasoning)

이 프로젝트는 **ProgramFC(Fact-checking with Program-guided Reasoning)** 아키텍처를 도입하여, 복합적인 추론이 필요한 질문(Claim)에 대해 지능적으로 Wikipedia 데이터를 검색하고 검증하는 고도화된 RAG 시스템입니다.

## 🌟 주요 업데이트 및 기능

### 1. 프로그램 기반 추론 (Program-Guided Reasoning)
단순한 키워드 검색을 넘어, LLM(**Llama3, DeepSeek-R1**)이 질문을 분석하여 논리적 실행 계획(파이썬 코드)을 수립합니다.
- **Planner**: 질문을 `Question()`, `Verify()`, `Predict()` 함수 단위로 분해.
- **Executor**: 생성된 프로그램을 실행하며 각 단계에 필요한 최적의 정보를 수집.

### 2. 동적 위키피디아 인덱싱 (Dynamic Indexing)
로컬 DB에 답변에 필요한 정보가 없을 경우, 시스템이 스스로 Wikipedia API를 호출하여 실시간으로 문서를 수집하고 벡터 인덱스에 추가합니다.
- **Self-Correction**: 지식의 부재를 스스로 감지하고 실시간으로 지식 베이스를 확장.

### 3. 멀티 모델 비교 시스템
- **Llama3 (latest)**: 로컬 환경(MacBook Air 등)에서 가장 빠르고 안정적인 논리 설계 및 검색 성능을 제공하는 실전형 모델.
- **DeepSeek-R1 (8b)**: 심층 사고(`think`) 과정을 통해 복잡한 추론을 수행하는 연구형 모델 지원.

### 4. 데이터 정제 및 안정화 (Sanitization)
- **Unknown Guard**: 정보 부재 시 무의미한 추론 전파를 차단하여 환각(Hallucination) 방지.
- **String Cleaner**: LLM 답변에서 불필요한 수식어를 제거하여 검색어 순도를 극대화.

## 📂 Project Structure (Updated)

```text
.
├── src/
│   ├── planner.py                 # (LLM) 추론 계획 수립 로직
│   ├── executor.py                # (Engine) 파이썬 추론 프로그램 실행기
│   ├── retriever.py               # (Search) Multi-hop 및 ProgramFC 통합 리트리버
│   ├── llm_handler.py             # (LLM) Ollama 연동 및 프롬프트 관리
│   ├── dynamic_indexer.py         # (Index) 실시간 위키피디아 수집 및 인덱싱
│   ├── wiki_matcher.py            # (API) Wikipedia API 통신 로직
│   ├── chroma_builder.py          # (Vector DB) ChromaDB 관리
│   └── config.py                  # (Config) 추론 모드 및 모델 설정
├── test_retriever.py              # 대화형 멀티 홉 테스트 GUI
├── compare_models.py              # 모델별(Llama3 vs DeepSeek) 성능 비교 스크립트
└── README.md
```

## ⚙️ 시스템 아키텍처: ProgramFC Flow

1.  **Claim Input**: 검증할 주장이 입력됨.
2.  **Planning**: LLM이 주장을 검증하기 위한 단계별 파이썬 함수(`program()`) 생성.
3.  **Sub-task Execution**: 
    - `Question()`: 하위 질문에 대해 최적의 문서를 검색 (필요 시 Dynamic Indexing 트리거).
    - `Verify()`: 수집된 증거를 바탕으로 사실 여부 판단.
4.  **Final Prediction**: 모집된 모든 증거를 종합하여 주장의 참/거짓 최종 판정.

## 🛠 설치 및 실행 방법

### 1. 의존성 설치
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Ollama 실행 (Local LLM)
시스템 작동을 위해 다음 모델들이 Ollama에 설치되어 있어야 합니다.
```bash
ollama pull llama3:latest
ollama pull deepseek-r1:8b
```

### 3. 멀티 홉 리트리버 실행
```bash
HF_TOKEN=hf_dummy PYTHONPATH=. python3 test_retriever.py
```

### 4. 모델 성능 비교 테스트
```bash
HF_TOKEN=hf_dummy PYTHONPATH=. python3 compare_models.py
```

---
**Note**: 본 시스템은 소비자용 하드웨어(MacBook Air 등)에서 최적의 성능을 낼 수 있도록 **Llama3 Planner**를 기본으로 사용하도록 튜닝되었습니다.
차원 벡터로 변환합니다.

### 3. Vector Database Management
- **ChromaDB Upsert**: 
    - 이미 인덱싱된 문서(ID 기준)는 스킵하고 신규 문서만 반영하여 리소스를 최적화합니다.
    - Persistent 모드를 사용하여 DB 서버 종료 후에도 인덱스를 유지합니다.

### 4. Retrieval Pipeline
- **Single/Initial Retrieval**: Query(Claim)와 가장 유사한 K개의 문서를 ChromaDB에서 검색합니다.
- **Multi-hop Strategy**: (향후 확장 예정) 첫 번째 검색 결과를 바탕으로 다음 단계의 증거를 찾는 반복적 검색 로직을 지원합니다.

### 5. Metrics & Evaluation
- **Precision (Avg Hit)**: 검색된 결과 중 실제 정답(Gold Evidence)이 포함된 비율을 계산합니다.
- **Recall**: 전체 정답 문서 중 검색 엔진이 찾아낸 문서의 커버리지를 측정합니다.
- Claim별 개별 점수 산출 및 전체 데이터셋에 대한 평균 성능 리포트를 생성합니다.

## 🛠 설치 방법

```bash
# 가상환경 생성 및 활성화
python -m venv .venv
source .venv/Scripts/activate  # Windows
# source .venv/bin/activate    # Linux/Mac

# 의존성 설치
pip install -r requirements.txt
```

## 🖥 실행 방법

`src/main.py`를 실행하여 데이터 로드부터 평가까지의 전체 파이프라인을 구동할 수 있습니다.

```bash
python src/main.py
```

## 📊 의존성 구성 (requirements.txt)

- `datasets`: HuggingFace 데이터셋 핸들링
- `chromadb`: 벡터 데이터베이스
- `sentence-transformers`: 고성능 임베딩 모델 활용
- `torch`: 딥러닝 백엔드

---
**Note**: 이 프로젝트는 연구 목적으로 작성되었으며, Wikipedia API 호출 시 Rate Limit을 준수하기 위해 캐싱 사용을 권장합니다.
