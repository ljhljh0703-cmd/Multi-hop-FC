## 🔄 Comparison with Original Project
원본 프로젝트([songhahyun/multi-hop-rag-hover](https://github.com/songhahyun/multi-hop-rag-hover))와의 주요 차이점입니다.

| 기능 | 원본 (Original) | 고도화 (New) |
| :--- | :--- | :--- |
| **추론 방식** | 선형 파이프라인 (Retrieval -> QA) | **Program-Guided (Python Logic)** |
| **지식 확장** | 고정된 정적 데이터셋 (HoVer) | **Dynamic Indexing (위키 실시간 수집)** |
| **오류 방지** | 유사도 기반 단순 매칭 | **Title-Match Guard & Top-3 Search** |
| **모델 지원** | 주로 API 기반 | **Ollama 로컬 모델 최적화 (Llama3)** |
| **복합 질문** | 2-Hop 한계 | **4-Hop+ (논리 체인 생성 가능)** |

---

## 📂 Key New & Modified Files

### [New] 신규 추가된 핵심 모듈
- **`src/executor.py`**: 생성된 파이썬 프로그램을 파싱하고, `Question`, `Verify` 등 각 단계를 순차적으로 실행하는 **코어 엔진**입니다.
- **`src/llm_handler.py`**: Ollama와 연동하여 **Planner(프래그래머)** 및 **QA 모델** 역할을 수행합니다. 추론 태그(<think>) 처리 및 지리적/기관명 구분 로직이 포함되어 있습니다.
- **`src/dynamic_indexer.py`**: 검색 실패 시 실시간으로 위키피디아에서 문서를 가져와 **ChromaDB에 즉석 인덱싱**하는 동적 확장 모듈입니다.
- **`test_retriever.py`**: 인터랙티브 터미널 모드로, 실시간 추론 과정을 시각화하여 테스트할 수 있는 진입점입니다.
- **`compare_models.py`**: Llama3와 DeepSeek-R1 등 서로 다른 로컬 모델의 추론 능력을 비교하고 실험하는 연구용 도구입니다.

### [Modified] 주요 수정 사항
- **`src/wiki_matcher.py`**: 단일 결과가 아닌 **상위 3개(Top-K)** 결과를 수집하도록 검색 로직을 확장하여 엔티티 누락 문제를 해결했습니다.
- **`src/config.py`**: 로컬 모델의 긴 추론 시간을 고려한 타임아웃 설정 및 동적 인덱싱 관련 환경 변수를 추가했습니다.
- **`src/retriever.py`**: 메인 리트리버 함수를 정적 방식에서 `ProgramExecutor`를 호출하는 동적 논리 방식으로 전면 개편했습니다.

---

## 🌟 핵심 성과 및 혁신성

### 1. 지능형 추론 설계 (Program-Guided Reasoning)
단순 검색 방식이 아닌, **LLM이 질문을 해결하기 위한 '실행 프로그램(Python)'을 먼저 수립**합니다.
- **Planner-Executor**: 질문을 `Question()`, `Verify()` 등의 함수 단위로 쪼개어 단계별로 실행.
- **상세 논리 사슬**: "A의 고향" -> "그 고향이 속한 국가" -> "그 국가의 국경" 순으로 치밀한 추론 경로 생성.

### 2. 동적 지식 확장 (Dynamic Indexing & Top-K Search)
DB에 없는 정보는 스스로 위키피디아를 뒤져 지식 베이스를 실시간으로 구축합니다.
- **Top-3 Multi-Search**: "라듐 발견자" 검색 시 '라듐 걸스' 같은 함정 문서를 피하기 위해 상위 3개 문서를 일괄 분석.
- **Title-Match Guard**: 유사도 점수만 높고 제목이 다른 문서를 필터링하여 검색 정확도 극대화.

### 3. 의미론적 검증 (Semantic Verification)
- **Geographical Awareness**: "Westminster, London"과 "London"을 같은 장소로 인식하도록 검증 로직 최적화.
- **Institution vs Location**: "마리 퀴리 대학교"와 실제 지명인 "바르샤바"를 구분하는 QA 필터 적용.

## 🛠️ 주요 구현 모듈 (Implementation)

```python
# [Planner] 시나리오별 파이썬 코드 생성
def program():
    answer_1 = Question("Who discovered radium?")
    answer_2 = Question(f"Where was {answer_1} born?")
    answer_3 = Question(f"In which country is {answer_2} located?")
    fact_1 = Verify(f"{answer_3} shares a land border with Germany.")
    label = Predict(fact_1)
```

## 📊 검증 결과 (Verification Results)

| 테스트 케이스 | 추론 단계 (Hops) | 주요 해결 난제 | 최종 결과 |
| :--- | :---: | :--- | :---: |
| **인셉션 감독 & 본드 창시자** | 4-Hop | 지리적 별칭(`Westminster`) 인식 | **True** |
| **라듐 발견자 & 독일 국경** | 4-Hop | `Radium Girls` 검색 노이즈 제거 | **Fact-Found** |

> [!TIP]
> **성능 최적화**: 로컬 MacBook Air 환경에서도 **Llama3-8B** 모델만으로 180초 이내에 4단계 복합 추론을 완수할 수 있도록 프롬프트와 타임아웃을 최적화했습니다.

## 🚀 향후 로드맵 (Future Work)

1.  **모델 스케일링**: 현재 8B 급의 지식 처리 한계(역사적/지리적 혼동)를 극복하기 위해 **70B 급 이상의 모델** 또는 **API 기반 모델(GPT-4o)** 연동 시도.
2.  **병렬 실행(Parallelization)**: 현재 순차적으로 진행되는 `Question` 단계들을 비동기로 처리하여 전체 추론 속도를 2배 이상 개선.
3.  **멀티미디어 추론**: 위키피디아 텍스트뿐만 아니라 이미지 및 도표 정보를 함께 활용하는 Multimodal RAG로 확장.

---
**최첨단 ProgramFC 아키텍처를 성공적으로 구축하신 것을 축하드립니다!** 
본 프로젝트의 전체 결과물은 `src/` 폴더의 코드와 `README.md`에 상세히 박제되어 있습니다.
