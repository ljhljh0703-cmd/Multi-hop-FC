# 🤝 시스템 통합 및 코드 리뷰 가이드 (Merge & Review Guide)

본 문서는 **Program-Guided Multi-hop RAG** 모듈을 기존 프로젝트 또는 팀 프로젝트에 통합할 때 필요한 기술적 지침과 리뷰 포인트를 담고 있습니다.

---

## 🏗️ 1. 시스템 아키텍처 개요
본 모듈은 단순 검색기(`Retriever`)가 아닌, **에이전트형 추론기**로 작동합니다. 타 모듈과 합칠 때 이 계층 구조를 이해하는 것이 중요합니다.
1. **Planner (`OllamaHandler`)**: 질문을 분석하여 Python 코드로 된 추론 계획을 수립합니다.
2. **Executor (`ProgramExecutor`)**: 생성된 코드를 안전하게 인터프리팅하여 단계별 태스크를 수행합니다.
3. **Dynamic Indexer**: 지식이 부족할 때 실시간으로 위키피디아를 인덱싱하여 DB를 확장합니다.

---

## 🔗 2. 핵심 통합 인터페이스
통합 시 메인 파이프라인에서 호출해야 하는 단일 진입점입니다.

### `src/retriever.py`
- `multi_hop_retrieve_for_claim(claim, config, hops)`
  - **역할**: 전체 추론 프로세스의 Entry Point.
  - **입력**: 검증할 Claim(문장).
  - **출력**: `(reasoning_program, final_result, evidence_list)`

---

## 🛠️ 3. 통합 시 필수 환경 설정
병합 시 아래 인프라 설정이 일치하지 않으면 성능이 급격히 저하될 수 있습니다.

> [!WARNING]
> **Ollama 사양**: 최소 **Llama3-8B** 이상의 모델 권장. 7B 미만의 소형 모델은 Python 논리 구조 생성 시 문법 오류를 일으킬 확률이 높습니다.

> [!IMPORTANT]
> **API Timeout**: 동적 인덱싱과 다단계 추론이 결합되어 있어, 기존 모델보다 훨씬 긴 타임아웃(최소 90~180초)이 확보되어야 합니다. `src/config.py`의 `ollama_timeout` 설정을 확인하세요.

---

## 🧐 4. 코드 리뷰 체크리스트 (Reviewer's Guide)
리뷰어가 이 코드를 검토할 때 반드시 확인해야 할 **'논리적 급소'** 4가지입니다.

### ① 보안 (Security)
- **점검**: `executor.py`에서 `eval()`을 직접 사용하지 않고, 정규식 기반의 **Pseudo-interpreter**를 사용하여 위험 코드를 차단하고 있는가?

### ② 견고함 (Defensive Logic)
- **점검**: 추론 과정 중 특정 질문이 **`Unknown`**을 반환할 때, 다음 단계의 변수 치환이 무너지지 않고 `Unknown` 가드 로직을 거쳐 안전하게 에러를 전파하는가?

### ③ 검색 정밀도 (Retrieval Guard)
- **점검**: `wiki_matcher.py`에서 **제목 일치 검사(Title-Match)**를 통해 엉뚱한 문서가 인덱싱되는 것을 막고, 필요시 **상위 3개(Top-K)** 문서를 모두 수집하는가?

### ④ 엔티티 구분 (Entity Disambiguation)
- **점검**: `llm_handler.py`의 프롬프트가 **'대학교/기관명'**과 **'실제 지명'**을 명확히 구분하도록 작성되어, "마리 퀴리 대학교"를 출생지로 오판하지 않는가?

---

## 🚀 5. 향후 확장 가이드
- **새로운 도구 추가**: `executor.py`에 새로운 함수(예: `CheckDate`, `Calculate`)를 추가하여 추론 능력을 확장할 수 있습니다.
- **모델 교체**: `OllamaHandler`의 모델명만 변경하면 즉시 DeepSeek-R1, Gemma2 등으로 교체 실험이 가능합니다.

---
**문의**: 본 시스템은 논문의 ProgramFC 아키텍처를 기반으로 설계되었습니다. 설계 의도에 대한 상세 설명은 `WALKTHROUGH.md`를 참조하세요.
