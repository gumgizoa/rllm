# SWE-bench Pro V2 Feature 개발 subset (AI-DLC 실험용)

- SWE-bench Pro V2(642개) 중에서 "Feature 개발" 태스크만 골라 subset을 만든다. AI-DLC workflow(요구사항 분석 -> 설계 -> 코드 생성)는 버그 수정보다 기능 개발에 맞는다는 가정에서 출발한다.
- 기준은 swe-feat의 Feature 개발 PR 필터(`swe-feat/data_collection/collect/feature_filter.py`, `intent_prompt.py`)와 같다. V2에 맞게 바꾼 점만 아래에 적는다.
- 결과 목록은 `subset-ids-feat.txt`다. `prepare_swebenchpro_v2.py --ids`로 그대로 등록한다(3장).

## 0. 준비

```bash
export RLLM_HOME=/data/MMI/eungizoa/rllm-home   # swebenchpro_v2_full이 준비된 곳 (../README.md 1장)
# Claude API key: aidlc/.env의 ANTHROPIC_API_KEY (git에 올라가지 않는다)
```

- 스크립트는 PEP 723 헤더로 의존성을 선언한다. `uv run --script`가 격리된 환경에 설치하므로 rllm 환경을 건드리지 않는다.
- 문제 설명, gold patch, test patch는 `$RLLM_HOME/datasets/swebenchpro_v2_full/`의 V2판을 쓴다. 태스크 폴더에 없는 `repo`, `base_commit`, Scale의 `issue_specificity`는 HF `ScaleAI/SWE-bench_Pro`(config `default`)에서 받아 `.cache/hf_meta.jsonl`에 둔다.

## 1. 사전필터: 새 컴포넌트 비율 (`feature_prefilter.py`)

```bash
uv run --script recipe/eval/swebench-pro-v2/aidlc/feature_prefilter.py
```

- swe-feat와 같은 FEA-Bench 규칙이다. gold patch를 `base_commit`에 적용하기 전과 후의 소스를 파싱해, 패치 후에만 있는 함수/클래스/타입을 새 컴포넌트로 본다.
  - 새 컴포넌트가 1개 이상이고
  - 새 컴포넌트 안에 추가된 줄 / 패치에서 수정된 줄(추가 + 삭제)이 `--min-ratio`(0.25)보다 크면 남긴다.
- swe-feat는 Python `ast` 전용이다. V2는 Go, Python, JS, TS가 섞여 있어 tree-sitter로 옮겼다. 언어별 컴포넌트 정의는 스크립트 docstring에 있다.
- swe-feat와 다른 점: 생성 코드(`Code generated ... DO NOT EDIT`, `@generated`)와 lock 파일(go.sum, package-lock.json 등)은 분자와 분모에서 모두 뺀다. protobuf stub이 새 컴포넌트로 잡히거나 의존성 갱신이 비율을 낮추는 것을 막기 위해서다. swe-feat 정의 그대로의 비율은 `new_component_ratio_raw`에 남긴다.
- 저장소는 `.cache/repos/`에 blobless로 clone하고 재사용한다.
- 출력: `out/prefilter_report.jsonl`(태스크마다 결정, 통계, 새 컴포넌트 이름).

## 2. LLM judge: 의도 분류 (`feature_judge.py`)

```bash
J="uv run --script recipe/eval/swebench-pro-v2/aidlc/feature_judge.py"
$J judge --scope all   # Claude Sonnet 5.5로 분류
$J rejudge             # 불확실한 건만 Claude Opus 5.5로 다시 분류
$J finalize            # subset-ids-feat.txt, out/final_report.jsonl
```

- 프롬프트(`judge_prompt.py`)는 swe-feat `intent_prompt.py` v2의 라벨 5개(new_feature / enhancement / bug_fix / refactor / other), 정의, 판정 순서를 그대로 쓴다. 바꾼 점:
  - V2 태스크에는 PR 제목, 본문, 라벨, 연결된 이슈가 없다. 대신 Scale이 다시 쓴 문제 설명(Title, Description, Requirements, New Interfaces), gold patch, test patch를 넣는다.
  - V2 설명은 버그 수정도 모두 "X must ..." 형태의 명세로 다시 쓰였다. 이 문체나 New Interfaces 목록을 새 기능의 근거로 삼지 말고, Title과 Description에 적힌 기존 동작(잘못됐는지, 없는지)으로 결함 여부를 판단하라고 적었다.
  - AI-DLC 적합도(`aidlc_fit`: high / medium / low)를 함께 기록한다. 필터에는 쓰지 않는다. 분포를 본 뒤 추가 필터로 쓸지 정한다.
- judge: `--scope all`이면 642개 모두, `--scope prefilter`(기본)면 사전필터를 통과한 태스크만 분류한다. all로 돌리면 사전필터가 버린 태스크 중 new_feature가 얼마나 되는지 볼 수 있다.
- rejudge: 아래 두 경우를 Opus로 다시 분류하고, 최종 라벨은 Opus 답을 쓴다.
  - 구제 후보(아래 "최종 규칙") 전부.
  - 사전필터를 통과한 태스크 중 Sonnet 답이 다음 중 하나인 것.
    - new_feature 경계에서 Scale 라벨과 어긋난다(Sonnet은 new_feature인데 Scale 라벨에 `*_feat`이 없음, 또는 Scale은 feat만인데 Sonnet은 new_feature가 아님).
    - confidence가 `--min-confidence`(0.8) 미만이다.
    - 다른 모델이 응답했다(refusal fallback).
- API 설정:
  - 시스템 프롬프트에 cache breakpoint를 둔다(prompt caching). 첫 요청 하나를 먼저 보내 캐시를 쓰고 나머지는 캐시를 읽는다. `out/judge_cache.jsonl`의 `cache_read_input_tokens`로 확인한다.
  - 응답은 structured outputs(JSON schema)로 받는다.
  - refusal fallback(`fallbacks: "default"`)을 켰다. 응답한 모델은 `served_model`에 남고, 요청한 모델과 다르면 rejudge 대상이 된다.
  - 답은 도착하는 대로 `out/judge_cache.jsonl`에 (instance id, model, prompt version) 단위로 쌓인다. 중단되면 같은 명령으로 이어서 돈다. 프롬프트를 고치면 `PROMPT_VERSION`을 올린다.
- 최종 규칙: 최종 라벨이 new_feature이고, 다음 중 하나다.
  - 사전필터를 통과했다.
  - 구제 후보다: 사전필터에서 비율 미달(`low_ratio`)로만 빠졌고(새 컴포넌트는 있음), Sonnet이 new_feature로 봤고, 문제 설명의 New Interfaces에 항목이 있다. 기존 코드도 많이 고치지만 인터페이스가 미리 명세된 기능이다. 이 경우 Sonnet만으로는 넣지 않고 Opus도 new_feature여야 한다.
- 새 컴포넌트가 없어 빠진 태스크(`no_new_components`)는 구제하지 않는다. 96%가 New Interfaces가 비어 있고 대부분 기존 함수에 옵션을 더하는 수준이라, 설계 단계를 거치는 AI-DLC 실험에 덜 맞는다.
- 결과(2026-11-12, prompt `pro-v2.1`): 사전필터 통과 108 + 구제 27 = 135개. `out/final_report.jsonl`의 `selection`에 어느 경로로 들어왔는지 남는다.

## 3. subset 등록

```bash
python recipe/eval/swebench-pro-v2/prepare_swebenchpro_v2.py --agent-timeout 3600 --verifier-timeout 1000 \
    --ids recipe/eval/swebench-pro-v2/aidlc/subset-ids-feat.txt --name swebenchpro_v2_feat
```

## 파일

| 파일 | 내용 |
| --- | --- |
| `common.py` | 태스크 로딩(V2 사본 + HF 메타데이터) |
| `feature_prefilter.py` | 1단계: 새 컴포넌트 비율 |
| `judge_prompt.py` | 2단계 프롬프트와 응답 schema |
| `feature_judge.py` | 2단계: judge / rejudge / finalize |
| `subset-ids-feat.txt` | 결과 id 목록 (생성물) |
| `REPORT.md` | 선정 과정 요약, subset과 나머지 비교 통계 |
| `out/` | `prefilter_report.jsonl`, `judge_cache.jsonl`, `final_report.jsonl` |
| `.cache/` | HF 메타데이터, 저장소 clone (git 제외) |
