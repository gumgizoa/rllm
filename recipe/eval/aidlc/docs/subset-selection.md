# SWE-bench Pro V2 Feature subset 선정

- SWE-bench Pro V2(642개) 중에서 "Feature 개발" 태스크만 골라 subset을 만든다. AI-DLC workflow(요구사항 분석 -> 설계 -> 코드 생성)는 버그 수정보다 기능 개발에 맞는다는 가정에서 출발한다.
- 결과(2026-11-12, prompt `pro-v2.1`): **135개(21%)**. 목록은 `subset-ids-feat.txt`, 태스크별 판정 근거는 `final_report.jsonl`의 `selection`과 라벨에 있다.
- 기준은 swe-feat의 Feature 개발 PR 필터(`swe-feat/data_collection/collect/feature_filter.py`, `intent_prompt.py`)와 같다. **new_feature만** 남기고 enhancement는 뺀다. V2에 맞게 바꾼 점만 아래에 적는다.

## 1. 준비

```bash
export RLLM_HOME=/data/MMI/eungizoa/rllm-home   # swebenchpro_v2_full이 준비된 곳 (`recipe/eval/swebench-pro-v2/README.md` 1장)
# Claude API key: aidlc/.env의 ANTHROPIC_API_KEY (git에 올라가지 않는다)
```

- 스크립트는 rllm 환경에 editable로 설치한 `aidlc_exp` 패키지를 쓴다. 1단계의 tree-sitter 의존성은 `selection` extra다(`uv pip install -e "recipe/eval/aidlc[selection]"`).
- 문제 설명, gold patch, test patch는 `$RLLM_HOME/datasets/swebenchpro_v2_full/`의 V2판을 쓴다. 태스크 폴더에 없는 `repo`, `base_commit`, Scale의 `issue_specificity`는 HF `ScaleAI/SWE-bench_Pro`(config `default`)에서 받아 `.cache/hf_meta.jsonl`에 둔다.

## 2. 1단계 사전필터: 새 컴포넌트 비율 (`feature_prefilter.py`)

```bash
python recipe/eval/aidlc/datasets/swebench_pro_feat/feature_prefilter.py
```

- swe-feat와 같은 FEA-Bench 규칙이다. gold patch를 `base_commit`에 적용하기 전과 후의 소스를 파싱해, 패치 후에만 있는 함수/클래스/타입을 새 컴포넌트로 본다.
  - 새 컴포넌트가 1개 이상이고
  - 새 컴포넌트 안에 추가된 줄 / 패치에서 수정된 줄(추가 + 삭제)이 `--min-ratio`(0.25)보다 크면 남긴다.
- swe-feat는 Python `ast` 전용이다. V2는 Go, Python, JS, TS가 섞여 있어 tree-sitter로 옮겼다. 언어별 컴포넌트 정의는 스크립트 docstring에 있다.
- swe-feat와 다른 점: 생성 코드(`Code generated ... DO NOT EDIT`, `@generated`)와 lock 파일(go.sum, package-lock.json 등)은 분자와 분모에서 모두 뺀다. protobuf stub이 새 컴포넌트로 잡히거나 의존성 갱신이 비율을 낮추는 것을 막기 위해서다. swe-feat 정의 그대로의 비율은 `new_component_ratio_raw`에 남긴다.
- 저장소는 `.cache/repos/`에 blobless로 clone하고 재사용한다.
- 출력: `out/prefilter_report.jsonl`(태스크마다 결정, 통계, 새 컴포넌트 이름).
- Python에서 swe-feat와 결과가 같은지 확인했다(580/580 파일 일치). 생성 코드와 lock 파일 제외로 판정이 바뀐 태스크는 3개다.
- 결과: **288 통과**, 354 탈락(비율 미달 `low_ratio` 192, 새 컴포넌트 없음 `no_new_components` 162).
- Scale 라벨 그룹별 통과율은 feat 48%, bug 40%, enh 43%, enh+feat 62%였다. 구조 규칙만으로는 버그 수정과 기능 개발이 잘 갈리지 않아 2단계가 필요하다.

## 3. 2단계 LLM judge: 의도 분류 (`feature_judge.py`)

```bash
J="python recipe/eval/aidlc/datasets/swebench_pro_feat/feature_judge.py"
$J judge --scope all   # Claude Sonnet 5.5로 분류
$J rejudge             # 불확실한 건만 Claude Opus 5.5로 다시 분류
$J finalize            # subset-ids-feat.txt, final_report.jsonl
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

실행 결과:

- **Sonnet 5.5:** 642개 전체를 판정했다. 오류 0건, refusal fallback 0건이다.
- **Opus 5.5:** 155개를 재판정했다.
  - 불확실 120개: 사전필터 통과분 중 new_feature 여부에서 Scale 라벨과 어긋나거나, confidence가 0.8 미만이거나, 다른 모델이 응답한 것.
  - 구제 후보 35개(4장).
- Sonnet이 new_feature라고 한 87개 중 Opus가 동의한 것은 56개(64%)뿐이었다. Opus가 더 보수적이라 재판정에서 걸러지는 효과가 컸다.
- prompt caching, structured outputs, 결과 캐시(`out/judge_cache.jsonl`)를 썼다. 총비용은 약 $20~30이다.

## 4. 최종 규칙의 결과와 단계별 흐름

| 경로 | 조건 | 개수 |
| --- | --- | --- |
| 사전필터 통과 | 1단계 통과 | **108** |
| 구제 | 비율 미달로만 빠졌고(새 컴포넌트는 있음), Sonnet이 new_feature로 봤고, 문제 설명에 New Interfaces가 있고, Opus도 new_feature로 봄 | **27** (후보 35 중) |

- 구제 후보 35개에 대한 Opus 판정: new_feature 27, bug_fix 4, enhancement 3, refactor 1.
- 새 컴포넌트가 아예 없는 태스크 중 Sonnet이 new_feature로 본 것이 48개 있지만 구제하지 않았다(3장의 이유).

```text
642
 ├─ 사전필터 통과 288 ── 최종 new_feature ──────────────────▶ 108
 │                      (탈락: bug_fix 114 / refactor 38 / enhancement 28)
 ├─ low_ratio 192 ─── 구제 후보 35 ── Opus new_feature ─────▶  27
 │                    (탈락 157: bug_fix 74 / refactor 44 /
 │                     new_feature 26 / enhancement 18 / other 3)
 └─ no_new_components 162 (구제 안 함)
    (bug_fix 82 / new_feature 48 / refactor 18 / enhancement 9 / other 5)
                                                         합계 135
```

low_ratio 탈락분 중 new_feature 26개는 New Interfaces가 없어 구제 후보가 되지 못한 태스크다.

## 5. subset 등록

```bash
python recipe/eval/swebench-pro-v2/prepare_swebenchpro_v2.py --agent-timeout 3600 --verifier-timeout 1000 \
    --ids recipe/eval/aidlc/subset-ids-feat.txt --name swebenchpro_v2_feat
```

## 6. subset 135개와 나머지 507개 비교

### 6.1 구성

| 항목 | subset 135 | 나머지 507 |
| --- | --- | --- |
| 언어 | Go 61 (45%), Python 46 (34%), JS/TS 28 (21%) | Go 195 (38%), Python 191 (38%), JS/TS 121 (24%) |
| Scale 라벨 | feat 85, enh+feat 26, enh 13, bug 10, bug+enh 1 | bug 179, enh 130, feat 113, bug+enh 36, enh+feat 29, bug+feat 19, bug+enh+feat 1 |
| 최종 의도 | new_feature 135 | bug_fix 270, refactor 100, new_feature 74, enhancement 55, other 8 |
| aidlc_fit | high 29 / medium 88 / low 18 | high 14 / medium 191 / low 302 |

- Scale 라벨이 feat만인 198개 중 85개(43%)가 subset에 들어갔다.
- 나머지에 남은 new_feature 74개는 모두 사전필터 탈락분이다(새 컴포넌트 없음 48, 비율 미달 26).
- 전체 high 43개 중 29개(67%)가 subset에 있다.
- 언어 라벨은 HF `repo_language` 기준이라 JS에 TS 저장소가 들어 있다.

### 6.2 저장소별 편입률

| 저장소 | subset / 전체 | 편입률 |
| --- | --- | --- |
| flipt | 25 / 78 | 32% |
| NodeBB | 11 / 38 | 29% |
| openlibrary | 20 / 82 | 24% |
| teleport | 15 / 68 | 22% |
| navidrome | 11 / 52 | 21% |
| ansible | 16 / 82 | 20% |
| element-web | 10 / 52 | 19% |
| vuls | 10 / 58 | 17% |
| qutebrowser | 10 / 73 | 14% |
| webclients | 7 / 55 | 13% |
| tutanota | 0 / 4 | 0% |

flipt(Go)가 가장 많이 들어가 subset의 Go 비중이 올라갔다.

### 6.3 gold patch 규모 (중앙값, 괄호는 25~75%)

| 항목 | subset 135 | 나머지 507 | 나머지 중 bug_fix 270 |
| --- | --- | --- | --- |
| 수정 줄 (추가 + 삭제) | **139** (76~276) | 78 (46~163) | 63 (41~132) |
| 추가 / 삭제 | 122 / 12 | 51 / 22 | 46 / 16 |
| 소스 파일만 수정 줄 | 132 | 69 | 61 |
| 파일 / 소스 파일 / 새 파일 | 4 / 3 / 1 | 4 / 3 / 0 | 3 / - / 0 |
| 새 컴포넌트 | 4 | 1 | 1 |
| 새 컴포넌트 비율 | 0.41 | 0.15 | - |

- subset은 약 1.8배 크고, 삭제보다 추가가 10배 많은 "새 코드 작성형"이다. 상위 10%는 495줄, 평균은 213줄이다.
- 파일 수는 같다. 같은 범위 안에서 새로 쓰는 양이 많다는 뜻이다.
- 경로별로는 사전필터 경로 155줄(87~328), 구제 경로 90줄(56~148)이다.
- 전체 642개의 중앙값은 89줄(49~191)이다.

subset의 수정 줄 분포:

| 수정 줄 | 50 미만 | 50~99 | 100~199 | 200~399 | 400~799 | 800 이상 |
| --- | --- | --- | --- | --- | --- | --- |
| 태스크 수 | 16 | 34 | 34 | 31 | 16 | 4 |

### 6.4 명세와 테스트 (중앙값)

| 항목 | subset | 나머지 |
| --- | --- | --- |
| 문제 설명 길이 | 3,518자 | 2,778자 |
| 요구사항 항목 | 9 (2,003자) | 6 (1,439자) |
| New Interfaces 항목 | 2 | 0 |
| test patch 줄 | 99 | 63 |
| F2P 테스트 | 5 | 4 |

- F2P는 패치 전에 실패하고 패치 후에 통과해야 하는 테스트다.
- subset의 명세는 약 40% 길고, 공개 인터페이스가 미리 적혀 있는 경우가 많다. 요구사항을 분석하고 설계하는 AI-DLC 입력에 더 맞는 형태다.

### 6.5 난이도 (Qwen3.5-9B base, openhands-sdk, 태스크당 2회, 오류 0건)

| 그룹 | pass@1 | pass@2 |
| --- | --- | --- |
| subset | **44.8%** | 56.3% |
| 나머지 | 52.4% | 64.9% |
| 전체 | 50.8% | 63.1% |

subset 안의 세부:

| 구분 | n | 수정 줄 중앙값 | 소스 파일 중앙값 | pass@1 |
| --- | --- | --- | --- | --- |
| Go | 61 | 150 | - | 42.6% |
| Python | 46 | 133.5 | - | 53.3% |
| JS/TS | 28 | 106.5 | - | 35.7% |
| fit high | 29 | 346 | 6 | 22.4% |
| fit medium | 88 | 121.5 | 3 | 47.2% |
| fit low | 18 | 51 | 2 | 69.4% |

- 출처: `$RLLM_HOME/eval_results/swebenchpro_v2_full_base_20261101_170230`.

### 6.6 AI-DLC 적합도(`aidlc_fit`)의 기준과 한계

의도 분류와 같은 LLM 호출에서 받은 3단계 평가다. 따로 정한 정량 규칙은 없고, 기준은 `judge_prompt.py`의 "AI-DLC fit" 절에 적은 정의뿐이다. AI-DLC를 "코드를 쓰기 전에 요구사항을 분석하고 설계(컴포넌트, 인터페이스, 데이터 모델, 오류 처리)부터 하는 workflow"로 설명하고, 사전 설계로 얼마나 이득을 보는지를 라벨과 상관없이 매기게 했다.

| 등급 | 정의 |
| --- | --- |
| high | 여러 컴포넌트나 계층에 걸친 하나의 기능(예: 새 모듈 + 설정 + API + UI/CLI 연결). 인터페이스, 데이터, 동작에 대한 실제 설계 결정이 필요함 |
| medium | 한 컴포넌트 안에 국한된 기능이나 변경. 설계 결정이 몇 가지 있음 |
| low | 작고 국소적이거나 기계적인 변경. 사전 설계의 이득이 적음 |

한계:

- 재판정한 태스크는 Opus 값, 나머지는 Sonnet 값이다. subset 안에서 두 모델의 판단이 섞여 있다.
- judge가 gold patch를 보고 매기므로 패치 크기와의 상관은 어느 정도 순환적이다. high의 낮은 pass@1도 대부분 패치 크기 효과일 수 있다.
- 사람 라벨과 대조하지 않았고, 모델 간 일치도나 반복 일관성도 재지 않았다.

## 7. 남은 불확실성과 결정

- Scale 라벨이 bug뿐인 태스크가 subset에 10개 있다(사전필터 경로 8, 구제 경로 2).
- 사전필터 경로 108개 중 27개는 최종 confidence가 0.8 미만이다.
- 사전필터 경로 108개 중 6개는 테스트가 문제 설명에 없는 새 이름을 호출한다. 절반쯤은 오탐이고, 실제 후보는 ansible 모듈 메서드, flipt `WithManifestVersion`, `RegisterSpanProcessor`, `Store.Copy` 정도다.
- 사전필터 경로 108개 중 25개는 New Interfaces가 비어 있다. 기능이 설정, CLI, 환경변수, UI로 노출되고 새 함수는 내부 helper뿐인 경우다.
- 결정: `aidlc_fit` low 18개와 Scale 라벨이 bug뿐인 10개도 빼지 않고 135개를 모두 실험에 썼다. 수동 검토는 하지 않았다.
