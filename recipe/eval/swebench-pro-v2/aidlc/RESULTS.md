# AI-DLC SWE 실험 결과

- 작성일: 2026-11-17
- 실험: SWE-bench Pro V2 Feature subset 135개에 세 조건을 돌렸다. agent는 Qwen3.8-Flash-Next(openhands-sdk), user-simulator는 Claude Sonnet 5.5다.
  - **C1**: 원래 spec, 일반 OpenHands.
  - **C2**: 원래 spec, AI-DLC workflow와 simulator.
  - **C6-L2**: 일부 정보를 감춘 spec(hidden atom), AI-DLC workflow와 simulator, UAT L2 피드백.
- 설정: 250 step, FinishTool만, condenser 끔, context 초과(262K)는 실패, agent 시간 budget 14400초. 반복(iteration 1-10c)으로 설정을 다듬어 동결한 뒤 전체 135개를 한 번 돌렸다(최종 실행).
- 구현과 실행 방법은 `EXPERIMENT.md`, 반복 과정은 `ITERATIONS.md`, 최종 실행의 자동 집계는 `out/runs/final/report.md`에 있다.

## 1. 요약

- resolve rate: **C1 94.8%, C2 80.0%, C6-L2 72.6%**. C1이 C2와 C6-L2보다 유의하게 높다(McNemar p = 3.6e-05, 6.9e-08). C2와 C6-L2의 차이는 유의하지 않다(p = 0.11).
- **차이는 거의 모두 context 초과에서 나온다.** context를 넘지 않은 rollout만 보면 C2 108/112(96.4%), C6-L2 98/99(99.0%)로, 같은 태스크에서 C1(108, 97)과 같다. AI-DLC 실패 64건 중 59건(C2 23/27, C6-L2 36/37)이 context 초과다. 초과 직전 patch를 따로 채점하면 C2 16/23, C6-L2 18/36이 통과해, 초과가 없었을 때의 상한은 C2 91.9%, C6-L2 85.9%다.
- context 초과의 원인은 workflow 오버헤드다. AI-DLC 조건의 마지막 prompt 중앙값은 약 207K 토큰으로 C1(82K)의 2.5배다. agent가 쓴 코드와 문서(약 27%), 지난 turn의 reasoning(약 19%, 초과한 rollout은 26%), AI-DLC 규칙 파일 읽기(약 10%)가 많다.
- C6-L2는 감춘 정보의 78.3%를 질문과 리뷰로 되찾았고, UAT를 받은 rollout의 90.7%가 첫 UAT(round 0)에서 통과했다. 정보를 감춰도 context 안에서 끝난 rollout은 거의 모두 풀렸다.
- 설정 결함: 최종 실행의 discordant 실패 55건 중 54건이 `budget`(41)이나 `natural_model_failure`(13)이고, `simulator_defect` 1건은 태스크 spec과 테스트의 용어 불일치가 원인이다(4.2절). simulator 감사는 judge 60개 모두 정답, 리뷰 정정에서 부분적인 hidden 정보 누출 2건(1.4%)이 있었다(4.3절).

## 2. 최종 실행 결과

### 2.1 resolve rate

| 조건 | n | 해결 | 비율 | context 초과 | 초과 제외 해결 |
| --- | --- | --- | --- | --- | --- |
| C1 | 135 | 128 | 94.8% | - | 128/135 |
| C2 | 135 | 108 | 80.0% | 23 | 108/112 (96.4%) |
| C6-L2 | 135 | 98 | 72.6% | 36 | 98/99 (99.0%) |

- C6-L2 resolve@0(UAT round 0에서 통과): 98/108 = 90.7%(UAT를 받은 108개 기준). resolve@1은 73.3%(UAT 피드백 1회로 1개 더).
- 세 조건 모두 푼 태스크 86개.
- workflow가 도운 경우(C1 실패, AI-DLC 해결): 3개(flipt-cd2f3, webclients-3a679, ansible-eea46).
- agent 시간 budget에 걸린 rollout 없음(최대 C2 10238초, C6-L2 7814초, C1 5880초).

### 2.2 짝 비교 (exact McNemar)

| A vs B | A만 해결 | B만 해결 | p |
| --- | --- | --- | --- |
| C1 vs C2 | 22 | 2 | 3.6e-05 |
| C1 vs C6-L2 | 32 | 2 | 6.9e-08 |
| C2 vs C6-L2 | 21 | 11 | 0.11 |

### 2.3 context 초과 사후 채점

context 초과는 공식 판정에서 실패다(사전 결정). 초과 직전의 patch를 UAT runner로 따로 채점해, 초과가 없었다면 풀렸을지를 본다.

| 조건 | context 초과 | 사후 통과 | 사후 실패 | 빈 patch | 사후 통과를 더한 상한 |
| --- | --- | --- | --- | --- | --- |
| C2 | 23 | 16 | 5 | 2 | 124/135 (91.9%) |
| C6-L2 | 36 | 18 | 16 | 2 | 116/135 (85.9%) |

- 초과 시점(마지막으로 승인된 gate)과 사후 판정:

  | 조건 | 마지막 승인 | 사후 통과 | 사후 실패 | 빈 patch |
  | --- | --- | --- | --- | --- |
  | C2 | G5 이하 (설계 중) | 0 | 0 | 1 |
  | C2 | G7 (코드 작성과 G8 리뷰 중) | 7 | 4 | 1 |
  | C2 | G8 (Build and Test 중) | 4 | 1 | 0 |
  | C2 | G9 (Build and Test 승인 뒤) | 5 | 0 | 0 |
  | C6-L2 | G5 이하 | 0 | 0 | 2 |
  | C6-L2 | G7 | 7 | 5 | 0 |
  | C6-L2 | G8 | 5 | 3 | 0 |
  | C6-L2 | G9, UAT 전 | 5 | 0 | 0 |
  | C6-L2 | G9, UAT 실패 피드백 반영 중 | 1 | 8 | 0 |

- C2 초과의 70%(16/23)는 초과 전에 이미 맞는 patch를 만들었다. 대부분 코드 리뷰(G8)와 Build and Test 단계에서 context가 찼다.
- C6-L2 초과는 사후 통과가 절반(18/36)이다. 사후 실패 16개 중 8개는 UAT round 0에서 실패한 뒤 피드백을 반영하다 초과했다.
- 사후 통과를 더해도 C1(94.8%)보다 낮다. 차이(C2 3%p, C6-L2 9%p)는 아직 patch가 완성되지 않은 초과 rollout과, context 안에서 끝났지만 실패한 rollout(C2 4, C6-L2 1)이다.

### 2.4 context 구성 (`context_breakdown.py`, 마지막 prompt 기준)

| 조건 | rollout | 마지막 prompt 중앙값 | 상위 구성 |
| --- | --- | --- | --- |
| C1 | 135 | 82K | terminal 출력(코드) 29%, reasoning 28%, file_editor 출력 13%, system 10% |
| C2 (정상 종료) | 112 | 207K | file_editor 인자 28%, reasoning 19%, terminal 출력 11%, file_editor 출력 10%, 규칙 파일 10% |
| C2 (초과) | 23 | 262K | reasoning 26%, file_editor 인자 26%, terminal 출력 13% |
| C6-L2 (정상 종료) | 99 | 208K | file_editor 인자 27%, reasoning 19%, file_editor 출력 11%, terminal 출력 10%, 규칙 파일 10% |
| C6-L2 (초과) | 36 | 261K | reasoning 26%, file_editor 인자 25%, terminal 출력 11% |

- file_editor 인자는 agent가 쓰는 코드와 aidlc-docs 문서다. AI-DLC는 단계마다 문서를 만들고 고치므로 이 비중이 C1(8%)보다 크다.
- 규칙 파일(`/opt/aidlc-swe`) 읽기는 약 18K 토큰으로 rollout마다 거의 같다.

### 2.5 gate 준수 (규칙으로 검사할 수 있는 항목, rollout 평균)

| 항목 | C2 | C6-L2 |
| --- | --- | --- |
| artifact 존재 | 99.2% | 99.1% |
| audit.md append-only | 89.6% | 95.6% |
| gate 순서 | 88.1% | 92.6% |
| 계획 승인 전 코드 수정 없음 | 91.1% | 93.3% |
| gate에서 finish하지 않음 | 77.8% | 77.8% |
| 조기 finish 없음 | 96.3% | 95.6% |
| 질문을 chat이 아닌 파일로 | 98.5% | 99.3% |
| question file 형식 | 83.0% | 80.7% |
| 단계 승인 | 96.4% | 95.9% |
| 표준 완료 메시지 | 95.9% | 93.5% |
| state 갱신, docs 정리 | 100% | 100% |
| 테스트 실행 | 97.0% | 98.5% |
| **준수 점수** | **93.3%** | **94.0%** |

gate에서 finish하는 경우(22%)는 Gate Router가 gate 제시로 처리하므로 진행에는 문제가 없다. question file 형식 오류는 router가 돌려보내고 대부분 다음 turn에 고쳐진다.

### 2.6 정보 회수 (C6-L2)

- hidden atom 617개 중 483개(78.3%)가 agent에게 전달됐다. 질문으로 421개, 리뷰 정정으로 62개.
- 단계별: requirements 33/51, application design 175/203, functional design 275/363.
- simulator 응답 유형: `not_specified` 1317, `disclose` 564, `already_given` 255, `contradiction` 116.

### 2.7 비용

| 조건 | step 중앙값 | agent 초 중앙값 | wall 초 중앙값 | simulator 호출 | simulator 입력/출력 토큰 | 질문 수 평균 |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | 51 | 817 | 888 | 0 | - | 0 |
| C2 | 149 | 2166 | 2336 | 5680 | 169.5M / 1.23M | 14.0 |
| C6-L2 | 154 | 2229 | 2444 | 5752 | 183.2M / 1.42M | 15.8 |

- AI-DLC는 step 약 3배, 시간 약 2.7배를 쓴다.
- simulator 입력 토큰은 대부분 prompt cache 읽기다.

## 3. overflow 재실행 (`preserve_thinking: false`)

사전 결정(2026-11-14): 반복 실행은 모델 기본 chat template(지난 reasoning 유지, 초과는 실패)으로 하고, 반복 뒤 iteration 2 이후의 C2/C6-L2 초과 rollout을 지난 reasoning을 빼는 template으로 다시 돌린다. 동결 설정, 62개(C2 22, C6-L2 40).

| 조건 | 대상 | 해결 | 다시 초과 | step 상한 | 비고 |
| --- | --- | --- | --- | --- | --- |
| C2 | 22 | 12 (54.5%) | 7 | 2 | |
| C6-L2 | 40 | 25 (62.5%) | 13 | 6 | agent 시간 초과 2건(부하 artifact), resolve@0 18/21 (85.7%) |

- 지난 reasoning을 빼도 32%(20/62)가 다시 초과했다. 초과 당시 context에서 reasoning 비중이 22-26%라 빼도 여유가 크지 않다. context에서 벗어난 일부는 250 step 상한에 걸렸다(8건).
- 원래 rollout의 사후 채점과 비교: C2는 사후 통과 14개 중 8개, 사후 실패/빈 patch 8개 중 4개가 재실행에서 해결. C6-L2는 사후 통과 24개 중 18개, 사후 실패/빈 patch 16개 중 7개가 해결.
- 해석: reasoning을 빼는 것은 초과의 일부만 줄인다. AI-DLC를 262K context 모델에서 쓰려면 문서와 코드 작성으로 커지는 context 자체를 줄이는 장치(condenser, 단계별 context 정리)가 필요하다. 이번 실험은 condenser를 끈 설정이다.

## 4. 설정 결함 점검

### 4.1 반복 과정에서 고친 결함 (iteration 1-10c)

자세한 내용은 `ITERATIONS.md`에 있다. 주요 결함:

| iteration | 결함 | 수정 |
| --- | --- | --- |
| 2 | UAT runner가 대문자 instance id로 이미지 이름을 만들어 docker 실패 | rLLM처럼 소문자로 |
| 2-3 | simulator가 visible atom이 답을 정하는데 `not_specified`로 답함 | simulator prompt 보강, 이후 `not_specified` 2차 확인(10b) |
| 6 | OOM으로 죽은 runner를 zombie로 남겨 살아 있다고 판단, OOM이 runner를 고름 | zombie 판정, `oom_score_adj` 보호 |
| 8 | router가 G7-G9 완료 heading의 "is"/"stage" 변형을 인식 못 해 조기 finish로 처리 | 패턴 통일 |
| 10 | G8 승인 뒤 heading 없는 완료 보고를 조기 finish로 처리 | G9 제시로 처리 |
| 10b | `## Question <N>` heading이 없는 question file을 질문 0개로 조용히 무시 | malformed로 돌려보냄 |

iteration 10c에서 새 결함이 없어 설정을 동결했다.

### 4.2 최종 실행 triage (`triage_failures.py`, Opus judge, 55건)

| 비교 | budget | natural_model_failure | simulator_defect |
| --- | --- | --- | --- |
| C1 해결, C2 실패 | 17 | 5 | 0 |
| C1 해결, C6-L2 round 0 실패 | 24 | 8 | 0 |
| C2 해결, C6-L2 round 0 실패 | 0 | 0 | 1 |

- `simulator_defect`로 분류된 1건(C6-L2 flipt-cd2f3)은 원인이 **태스크 spec 자체의 애매함**이다(simulator는 그것을 키웠다).
  - 벤치마크의 문제 설명(`original_spec.md`, 데이터셋 description 그대로)은 helper의 오류가 "validation error"여야 한다고 쓴다. 숨은 테스트는 `errors.ErrInvalid`를 기대한다.
  - flipt 저장소에는 `ErrInvalid`와 별도로 `ErrValidation` 타입이 있고, 주석이 "ErrValidation is a validation error"다. spec 문구를 그대로 읽으면 테스트가 기대하지 않는 `ErrValidation` 쪽을 고르게 된다.
  - simulator 없이 원래 spec만 받은 C1도 두 번(iteration 3, 최종) 모두 `ErrValidation`/`InvalidFieldError`를 써서 실패했다. C2는 두 번 모두 `ErrInvalid`를 써서 해결했다(workflow가 도운 3건 중 하나). C6-L2는 세 번 모두 실패했다.
  - 최종 C6-L2에서는 agent가 `ErrInvalid`를 써 맞는 방향이었는데, G8 코드 리뷰에서 simulator가 spec 문구대로 "validation error여야 한다"며 정정을 요구해 agent가 새 오류 타입으로 바꿨다. 이 rollout은 context도 초과했다.
  - 판단: 태스크 결함(spec과 테스트의 용어 불일치)이고, simulator가 spec 문구를 저장소 용어보다 우선한 것이 C6-L2에서 이를 키웠다. 설정은 바꾸지 않고 한계로 적는다.
- workflow 결함, Gate Router 결함, hidden spec 결함으로 분류된 실패는 없다.

### 4.3 simulator 감사 (`audit_simulator.py`)

- Opus judge(답 60개): 응답 유형 정답 100%, 묻지 않은 공개 0%, 틀린 내용 0%.
- 규칙 검사: 270 session, 질문 답 4032개, 리뷰 정정 144개. forbidden word 9건(답), 2건(리뷰 메시지). 답 9건을 모두 확인했고, agent가 테스트 작성 방법을 물어 "how tests ... is not specified"라고 답한 경우(8건)와 UI 요소를 숨긴다는 도메인 의미의 "hidden"(1건)이라 누출이 아니다.
- 리뷰 정정이 다른 hidden atom의 식별자를 쓴 경우 19건을 대화 기록으로 하나씩 확인했다.
  - 15건: 그 식별자가 리뷰 전에 이미 대화에 있었다(agent가 읽은 코드, agent가 쓴 문서, brief).
  - 1건: 같은 리뷰에서 그 atom 자체도 정정했다(검사의 순서 문제).
  - **3건(2개 태스크)은 부분 누출이다**: ansible-189fc G8 리뷰가 hidden R2의 예시 값(`fe80::1/10`)을, ansible-949c5 G6 리뷰가 hidden D2의 클래스 이름(`AnsibleRequiredOptionError`)을 썼다. 두 태스크 모두 C6-L2에서 해결됐으므로, C6-L2 해결 98개 중 최대 2개는 누출의 도움을 받았을 수 있다. 리뷰 정정 144개 중 2개(1.4%)다.

## 5. 인프라 메모

- 모델 서버: 같은 host의 vLLM 두 개(8007, 8008), 각 KV cache 약 770K 토큰. `aidlc_exp/lb_proxy.py`로 두 서버에 나눈다.
- **session affinity**(2026-11-16): 요청마다 in-flight가 적은 서버를 고르면 같은 대화의 step이 서버를 오가 prefix cache를 잃는다(hit 5-66%, step 약 4배 느림). 대화 key(첫 두 message의 hash)로 서버를 고정했다.
- **동시성**: 사용자 허용 상한은 24지만, 긴 대화(100-260K 토큰)는 서버당 약 4개만 cache에 들어간다. 동시성 10-11에서도 prefix-cache hit이 8-13%로 떨어져, 최종 실행은 C1 2 + C2 3 + C6-L2 3 = 8로 돌렸다(hit 98%).
- **고정 쏠림 보정**(2026-11-16 10:37 UTC): 고정이 대화 시작 때만 정해져 한 서버에 7개가 몰렸다. 고정된 서버의 in-flight가 다른 서버보다 3개 이상 많으면 대화를 옮긴다. 실행이 끝날 때까지 189번 옮겼고 두 서버가 고르게 쓰였다. 연결 오류 9건(모두 8007)은 proxy 재시도와 SDK 재시도로 처리됐다.
- 처리 속도와 판정 방식만 영향을 받고 모델 출력은 그대로다. agent 시간 budget에 걸린 rollout은 없다.
- 최종 실행은 동시성 20(01:40 UTC)과 10(04:38 UTC)으로 시작했다가 부하 문제로 두 번 멈췄다. 끝난 rollout 15개는 유지하고 진행 중이던 attempt는 지운 뒤 동시성 8로 이어 돌렸다(11-16 07:47 - 11-17 14:08 UTC). 조건별 로그는 이어 썼고 판정은 로그에서 읽는다.

## 6. 해석과 한계

- 이 모델과 설정(262K context, condenser 없음)에서 AI-DLC의 비용은 주로 context다. workflow를 따르는 것 자체는 잘 된다(준수 약 94%). context 안에서 끝나면 원래 spec(C2)이든 정보를 감춘 spec(C6-L2)이든 C1과 같은 수준으로 푼다.
- C6-L2가 C2보다 낮은 이유도 대부분 context다(초과 36 vs 23). 질문, 답, 리뷰 정정, UAT round가 더해져 대화가 길어진다.
- 정보를 감췄을 때 agent는 78%를 질문과 리뷰로 되찾았다. 되찾지 못한 22%가 있어도 context 안에서 끝난 C6-L2 rollout은 99%가 풀렸다. 되찾지 못한 atom이 테스트에 필요 없었는지, agent가 코드에서 알아냈는지는 따로 나누지 않았다.
- 한계:
  - 135개 태스크, 조건마다 1회 시도. 태스크 사이 편차가 크다.
  - spec과 테스트의 용어가 어긋난 태스크 1건(flipt-cd2f3, simulator가 spec 문구를 그대로 적용해 C6-L2에서 키움), 리뷰 정정의 부분 누출 2건.
  - 사후 채점은 초과 직전 patch를 그대로 채점한 것이라, 초과가 없었을 때 agent가 그 patch를 더 고쳤을지는 알 수 없다.
  - agent 시간 budget은 벽시계 시간이라 서버 부하에 따라 달라진다. 최종 실행에서는 budget에 걸린 rollout이 없었다.

## 7. 결과물

- `out/runs/final/`: 조건별 로그(`c1.log`, `c2.log`, `c6-L2.log`, 판정 원본), rollout별 디렉터리(대화, events, aidlc-docs, patch, UAT), `report.md`, `triage.json/md`, `simulator_audit.json`, `context_breakdown.json`, `posthoc.log`.
- `out/runs/overflow-rerun/`: overflow 재실행.
- `out/runs/iter1` - `iter10c`: 반복 실행.
- 다시 만드는 방법: `EXPERIMENT.md` 2절.
