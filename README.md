# Multi-hop RAG with HoVer Dataset

이 프로젝트는 **HoVer(Claim-based multi-hop verification)** 데이터셋을 활용하여 복합적인 추론이 필요한 질문에 대해 Wikipedia 데이터를 검색하고 검증하는 RAG(Retrieval-Augmented Generation) 파이프라인의 Retrieval 모듈을 구현합니다.

## 🚀 주요 기능

- **Dataset Ingestion**: HoVer Train/Sample 데이터 로드 및 파싱.
- **Dynamic Wiki Scraper**: Claim에 포함된 문서 제목을 기반으로 Wikipedia API를 호출하여 원문 데이터를 확보합니다.
- **Smart Caching**: API 오버헤드를 줄이기 위해 `wiki_cache` 폴더 내 로컬 JSON 캐싱 로직 구현.
- **Vector Indexing**: ChromaDB를 기반으로 Wikipedia 문서를 청킹(Chunking) 및 임베딩하여 인덱싱.
- **Search & Evaluation**: Single/Multi-hop Retrieval 수행 및 Claim별 Retrieval 성능(Precision, Recall) 측정.

## 📂 Project Structure

```text
.
├── src/
│   ├── pipeline.py                 # Pipeline orchestration (전체 코드 실행)
│   ├── data_loader.py              # Raw HoVer 데이터셋 로드 및 파싱
│   ├── wiki_matcher.py             # Wikipedia API 통신 및 데이터 수집 로직
│   ├── chunker.py                  # 텍스트 정규화 및 Chunking (Sentence Splitting)
│   ├── gold_mapper.py              # 정답 문서 title, sent_id를 Hover train data에 맵핑 (Retrieval 평가용)
│   ├── chroma_builder.py           # ChromaDB Client, Schema 정의 및 Upsert 로직
│   ├── retriever.py                # Similarity Search 및 Multi-hop 검색 알고리즘 (Multi-hop구현 필요)
│   ├── evaluator.py                # Precision, Recall, Hit Rate 등 성능 평가 지표 계산
│   └── config.py                   # Path, Model Name, Hyperparameters 설정
├── data/
│   ├── raw/                 
│   │   ├── hover                   # HoVer train/dev/test 원본 JSON 파일
│   │   └── wiki_cache              # Wikipedia API에서 수집된 원문 캐시 로컬 저장
│   ├── interim/             
│   │   ├── sampled_hover           # HoVer train JSON에서 테스트용으로 샘플링된 데이터
│   │   ├── matched_wiki_docs       # 샘플링된 HoVer 데이터의 wiki 원문이 존재하는지 wiki api로 fetch
│   │   └── sentence_chunks         # HoVer train 데이터의 wiki 원문을 chroma db에 적재하기 전에 청킹한 결과
│   └── processed/
│       ├── hover_with_gold_chunks  # HoVer train JSON 파일에 정답 문서 title, sent_id를 맵핑한 JSON 파일
│       └── eval_results            # claim 단위로 Precision, Recall, Hit Rate 계산한 결과
├── chroma_db/                      # ChromaDB 벡터 인덱스 Persistent Storage
├── .venv                           # 가상 환경 설정
├── requirements.txt                # 의존성 패키지 목록
└── README.md
```

## ⚙️ 시스템 아키텍처 및 흐름

### 1. Data Ingestion & Enrichment
- **HoVer Data**: JSON 포맷의 HoVer 학습 데이터를 로드하여 Claim과 관련 근거(Evidence) 리스트를 추출합니다.
- **Wiki API Fetching**: 
    - 각 Claim이 참조하는 Wikipedia 문서 제목을 추출합니다.
    - 로컬 `wiki_cache/*.json` 존재 여부를 확인하여, 없는 경우에만 API 호출을 수행하는 Idempotent한 수집기(Scraper)를 작동합니다.

### 2. Preprocessing & Embedding
- **Chunking Strategy**: 수집된 Wikipedia 원문을 검색 효율성을 위해 일정 토큰/길이 단위로 분할합니다. (Sentence-Transformers 최적화)
- **Embedding**: `sentence-transformers`를 활용하여 텍스트를 고차원 벡터로 변환합니다.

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
