# 다음 단계

- 작성일: 2026-11-18. 최종 실행(`results.md`) 뒤에 정한 작업과 지금까지의 분석을 적는다. 경로는 `aidlc/` 기준이다.
- 공통 제약: 모델 강화학습(RL)에 쓸 수 있도록 **모델 출력이나 대화 기록을 고치는 방법은 쓰지 않는다**(예: 지난 문서 작성 인자를 접어 넣기, condenser 요약). 규칙, prompt, gate 검사만 바꾼다.

## 1. hidden atom 재구성 (atoms-v3)

**상태(2026-11-19): 완료.** `build_atoms_v3.py`, 결과는 `out/atoms-v3/`. 방식과 결과는 `results.md` 2.8절. 아래는 시작할 때의 배경과 계획이다(5번 C3 probe는 atom마다 probe하는 방식으로 대신했고, 6번은 하지 않기로 했다).

배경(`results.md` 2.6절): context 안에서 끝나 해결된 C6-L2 rollout의 hidden atom 364개 중 저장소와 보이는 spec만으로 알아낼 수 없는 것은 68개(19%)뿐이다. 98개 rollout 중 51개는 그런 atom이 없어 사실상 C2와 같은 조건이었다.

원인(`build_atoms.py`):

1. infer 단계가 저장소를 보지 않는다(prompt: "without looking at the repository").
2. 흔한 기본값과 그럴듯한 추측을 "추론 불가"로 둔다(prompt: "a common default is false").
3. atom 하나에 알아낼 수 있는 부분과 없는 부분이 섞여 있다("일부" 54%).
4. 식별자를 공유하는 atom을 따로 감춰, 한 답이 다른 atom의 이름을 흘린다.
5. 감춘 효과를 실행으로 확인하지 않았다(설계는 C3를 두지 않고 추론 가능 라벨로 대신했다).

방안:

1. **저장소를 보는 추론 판정**: 보이는 atom, base commit 저장소의 관련 내용(gold patch가 건드리는 파일, atom 식별자의 grep 결과, 같은 디렉터리의 형제 파일)을 주고 "숙련된 엔지니어가 질문 없이 정확히 알아낼 수 있나"를 판정한다. 관례, 기본값, 언어 기본 동작, 기존 동작 유지도 "알아낼 수 있음"이다. "아니오"만 hidden 후보다. 저장소는 `.cache/repos/`의 clone을 쓴다.
2. **atom 분할**: 추출 단계에서 하나의 결정을 기존 정보와 새 정보로 나눈다(예: "기존 `settings.js`에" / "`advanced` 함수를 추가").
3. **식별자 그룹**: 소유 식별자가 다른 atom 텍스트에 들어 있으면 같은 그룹으로 묶어 함께 감추거나 함께 보인다.
4. **감출 비율**: 후보가 태스크당 평균 0.7개뿐이라 50% 규칙으로는 대부분 남지 않는다. 후보를 모두 감추고, 후보가 없는 태스크는 C6에서 빼고 보고한다(98개 기준 약 47개 남을 것으로 예상).
5. **C3 probe**: hidden spec, workflow와 질문 없음(C1과 같은 harness). C3에서도 풀리는 태스크는 감춘 효과가 없으므로 빼거나 atom을 다시 고른다. 설계의 "C3는 돌리지 않음"을 바꾸는 것이라 설계 문서와 `experiment.md` 4장에 적는다.
6. (선택) **테스트 필요성 실행 검증**: atom을 어기도록 gold patch를 최소로 바꿔 UAT runner로 돌리고 실패하는지 본다. judge 기준으로 테스트 결합 라벨은 대체로 맞아(364개 중 344개 required) 우선순위는 낮다.

## 2. context 초과 줄이기 (workflow 간소화)

**상태(2026-11-20): 규칙 변경 완료, 실행 검증 전.** RE는 `codebase-analysis.md` 하나(고정 절 10개, Package Diagram 포함), Workflow Planning은 AD/FD 깊이와 패키지 변경 순서만, Application Design은 `application-design.md` 하나로 바꿨고 Functional Design은 앞 산출물을 반복하지 않는다(`aidlc-swe-rules/CHANGES-FROM-V1.md`). 시작 때 읽는 common 규칙 4개는 그대로다. 아래는 시작할 때의 분석과 방안이다.

배경: AI-DLC 실패 64건 중 59건이 context 초과다(`results.md` 2.3절). 마지막 prompt 중앙값은 약 207K 토큰으로 C1(82K)의 2.5배다.

지금까지의 분석(2026-11-18, 최종 실행의 대화 기록. 분석 스크립트는 세션 임시 공간에 있다가 지워져, 실행 전에 저장소에 다시 만든다):

- 초과는 늦은 단계(Code Generation, Build and Test, UAT 피드백 반영)에서 일어나지만, 원인은 앞 단계에서 쌓인 context다.
- 단계별 context 증가는 Reverse Engineering(RE)이 가장 크다. RE 안에는 시작 때 읽는 규칙(core-workflow가 지정한 common 규칙 4개)과 저장소 탐색, RE 문서 7개 작성이 들어 있다.
- 초과한 rollout을 끝내는 데 필요한 여유를 추정하면, 30-40K 토큰을 확보하면 초과 rollout의 약 80-85%가 끝까지 갈 수 있다. RE와 Workflow Planning(WP) 규칙을 줄여 얻을 수 있는 양은 약 16K로 추정되므로, Application Design과 Functional Design에서도 줄여야 한다.
- 시작 때 읽는 common 규칙의 이용(rollout 270개, rollout당 읽은 횟수 / RE 뒤에 다시 읽은 횟수):

  | 파일 | rollout당 | RE 뒤 |
  | --- | --- | --- |
  | `process-overview.md` | 1.01 | 0 |
  | `session-continuity.md` | 0.98 | 0 |
  | `content-validation.md` | 1.43 | 116 |
  | `question-format-guide.md` | 1.05 | 45 |
  | `depth-levels.md`(필요할 때) | 0.74 | 150 |

방안(규칙 변경만):

1. **RE를 한 파일로**: 요청이 닿는 범위만 적는 고정 heading 문서 하나로 바꾼다. 항목은 기존 템플릿에서 가져온다: 요청이 닿는 패키지의 기존 파일과 역할(code-structure의 "Existing Files Inventory", "수정 후보"라는 원래 뜻을 유지하고 변경 예측으로 바꾸지 않는다), 관련 인터페이스와 데이터 모델(api-documentation의 Internal APIs, Data Models), 빌드와 테스트 명령(technology-stack, code-structure의 Build System, 실제 실행 명령), 저장소 관례(새 항목: 오류 타입, validation, 설정 binding 방식. `aidlc-swe-rules/CHANGES-FROM-V1.md`에 새 항목으로 적는다).
2. **WP 줄이기**: 이 실험에 해당하지 않는 항목(CDK와 인프라, Mermaid 시각화)을 빼고 execution plan 템플릿을 단계별 깊이와 건너뛸 단계만 남긴다.
3. **common 규칙 로딩 정리**: `process-overview.md`, `session-continuity.md`를 시작 목록에서 뺀다(RE 뒤에 쓰이지 않음). 다이어그램 요구를 없애고 `content-validation.md`는 다이어그램을 쓸 때만 읽게 한다(지금은 "Before creating ANY file" 지시로 반복해서 읽는다).
4. Application Design과 Functional Design의 문서 수와 템플릿도 같은 기준으로 줄인다(검토 예정).
5. 바꾼 뒤 단계별 context를 다시 재서 목표 여유(30-40K)를 확인한다.

## 3. gate의 정적 형식 검사

**상태(2026-11-20): G1 완료.** `router.check_reverse_engineering`이 `codebase-analysis.md`의 절이 모두 있는지, 필수 5개 절이 비었거나 템플릿 그대로인지 본다. 경로 존재와 테스트 명령은 오탐 위험 때문에 보지 않는다. WP의 깊이 값 검사(아래 2번)는 하지 않았다.

배경: G1(RE)은 필수 파일 7개가 있고 40자 이상인지만 본다(`router.check_reverse_engineering`). 설계(`design/experiment-design-v0.md` 7장)는 "required files and sections"였다. 최종 실행에서 G1 반려는 270개 중 1건뿐이다.

방안:

1. RE 문서(1번 방안의 고정 heading)에 대해: 정해진 `## ` heading이 모두 있고 비어 있지 않은가, 파일 목록 절의 경로가 저장소에 실제로 있는가(지어낸 경로를 잡는다), 테스트 명령 절이 비어 있지 않은가.
2. WP의 `execution-plan.md`: 단계별 깊이 값이 정해진 값(minimal / standard / comprehensive) 중 하나인가. G4의 simulator 검토 앞에 두는 형식 검사다.
3. 반려 문구는 지금처럼 고정 문구로 둔다(예: "missing section `## Build and test`", "path not found: `x/y.go`"). question file 형식 검사가 선례다(형식 오류는 대부분 다음 turn에 고쳐졌다).
4. 반려도 turn과 context를 쓰므로, 확인할 수 있는 것만 검사한다.

## 4. 그 밖의 상태

- flipt-cd2f3 태스크 결함: upstream에 issue #131, PR #132를 올렸다(`results.md` 4.2절).
- agent 모델 proxy(`aidlc_exp/lb_proxy.py`, :18000)와 Claude용 LiteLLM proxy(`config/litellm-claude.yaml`, :18100)가 떠 있다. 다음 실행 전에 상태(`/lb/stats`, `/health/liveliness`)를 확인한다.
- atoms-v3로 C6-L2를 10-20개 태스크에서 먼저 돌려, 질문과 리뷰로 회수하는 비율, 중립 표현이 지켜지는지, 의존 관계 145건의 이름 누출을 본다(`config/aidlc-c6.yaml`, `run_full.sh`가 세 조건 모두 `out/atoms-v3/c6-task-indices.txt`의 106개로 돌린다).
