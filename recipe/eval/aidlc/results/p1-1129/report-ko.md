# 9B prompt 교정 실험 결과 (full-qwen35-9b-p1-1129)

작성 2026-11-30. 작업 이름은 T-label로 가렸습니다(조직 규칙).

## 0. 개요

- **목적**: Qwen3.5-9B가 첫 turn에 workflow 없이 바로 코드를 쓰는 행동을 prompt 수정으로 교정하고,
  교정되면 전체 작업에서 효과를 확인합니다.
- **변경**: core-workflow는 그대로 두고 작업 입력 앞의 prefix만 바꿨습니다
  (`config/instruction-prefix-start-re.md`, harness 옵션 `instruction_prefix_file`).
  내용: workflow를 그대로 따를 것, Code Generation 전에는 저장소 파일을 고치지 말 것,
  Workspace Detection과 Reverse Engineering만 하고 RE 완료 메시지로 turn을 끝낼 것.
- **설정**: 9B(GPU 5장, vLLM 5개 + lb_proxy), judge Qwen3.8-Flash-Next, intervention on,
  sampling `qwen3_5.yaml`. 작업 106개(`out/atoms-v3/c6-task-indices.txt`) × C2, C6-L2.
- **비교 대상**: 이전 9B 전체 실행 `full-qwen35-9b-1126`(재실행분으로 교체).
- **주의**: 두 실행 사이에 workflow 다이어트(11-27), UAT 재설계(11-29), P1 prefix가 함께 바뀌었습니다.
  아래 차이는 이 셋의 합입니다. 9B C1은 실험 뒤에 같은 106개로 따로 측정했습니다(3장, `c1-qwen35-9b-1130`).

## 1. 출발점: 기준선에서 본 문제 (base-qwen35-9b-1129, 31개 subset)

현재 rule에서 prefix만 기존 그대로 둔 9B 기준선입니다.

- 첫 turn에 코드 작성: **61/61** (C2 31, C6 31).
- turn 1 코드 작성 뒤 skip_fallback을 받으면 turn 2에서 RE로 돌아간 경우가 44/61입니다.
  stage별로 나중에 다시 수행된 수는 RE 46, RA 40, AD 36, FD 27, CGP 21이고, BT 승인까지 간 rollout은 29/61입니다.
- fallback 뒤 행동 유형: stage를 하나씩 다시 진행 40, finish만 반복하다 stalled 5,
  CGP/CG/BT로 바로 점프 11, 기타 5.
- fallback 메시지의 부족한 점(승인 방법 안내 없음, 같은 문구 반복), tool call이 텍스트로 나와
  turn 종료로 오인되는 문제(12 turn / 7 rollout)는 확인했지만 전체 실행 뒤로 미뤘습니다.
  `strict_tool_calls`는 서버가 이미 파싱한 tool call의 보정만 끄는 옵션이라, 텍스트로 나온 tool call은 해결하지 못합니다.
- 기준선 resolve(11-26 대비 같은 31개): C2 7→11, C6 5→2.

## 2. Prompt 교정 과정

| 단계 | 대상 | 결과 |
| --- | --- | --- |
| probe `pexp-p1` (첫 turn만) | 6개 작업, C2 | 6/6 코드 없음, 6/6 RE gate에서 멈춤. context 27~52K (기준선 약 80~90K) |
| `pexp-p1-full` (끝까지) | 6개 × C2/C6 | 11/12가 stage를 순서대로 밟아 CG까지 진행. 예외 1건은 RE 다음 BT로 점프 |
| 전체 `full-qwen35-9b-p1-1129` | 106개 × C2/C6 | 첫 turn 코드 작성 C2 **0/106**, C6 **3/106** (기준선 61/61) |

첫 시도(P1)로 교정이 확인되어 추가 변형 없이 전체 실행으로 넘어갔습니다.

## 3. Resolve rate

| 조건 | 이전 | 이번 | 차이 | 이번에만 해결 / 이번에만 실패 | McNemar p |
| --- | --- | --- | --- | --- | --- |
| C2 | 38/106 (35.8%) | **43/106 (40.6%)** | +5 | 13 / 8 | 0.38 |
| C6-L2 | 33/106 (31.1%) | **42/106 (39.6%)** | +9 | 16 / 7 | 0.09 |
| C6-L2 before UAT | 27/106 (25.5%) | **39/106 (36.8%)** | +12 | 18 / 6 | **0.02** |

- **C1** (`c1-qwen35-9b-1130`, 2026-11-30, 같은 106개, workflow 없음): **39/106 (36.8%)**. 종료 finish 86, 메시지 18, 오류 1, stuck 1.
  중앙값 step 62, peak prompt 72K (이번 C2 148 / 151K, C6 176 / 202K).

  | C1 vs | C1만 해결 / 상대만 해결 | McNemar p | C1만 푼 작업의 상대 종료 사유 |
  | --- | --- | --- | --- |
  | 이전 C2 (38) | 11 / 10 | 1.00 | context 초과 5, 정상 완료 4, step 한도 2 |
  | 이전 C6 (33) | 16 / 10 | 0.33 | context 초과 7, stalled 6, step 한도 2, UAT 소진 1 |
  | 이전 C6 before UAT (27) | 19 / 7 | **0.03** | |
  | 이번 C2 (43) | 13 / 17 | 0.59 | 정상 완료 8, context 초과 4, step 한도 1 |
  | 이번 C6 (42) | 12 / 15 | 0.70 | context 초과 6, step 한도 3, UAT 소진 3 |
  | 이번 C6 before UAT (39) | 12 / 12 | 1.00 | |

  이전 실험의 C6 before UAT는 C1보다 유의하게 낮았지만, 이번 실험은 C2, C6 모두 C1과 같거나 약간 높습니다(유의하지 않음).
  C1과 엇갈린 작업이 25~30개로 많아(셋 중 하나라도 푼 작업 61개, 셋 다 푼 작업 20개) rollout 1회의 변동이 큽니다.
  C1만 푼 작업을 workflow 조건이 놓친 이유는 예산 초과가 절반 정도입니다.
- C6 before UAT = 첫 finish 시점 patch의 판정. UAT에 가지 못한 rollout은 실패.
- UAT 도달 48 → 80. UAT로 추가 해결은 이전 6건, 이번 3건.
- 종료 사유
  - C2: 정상 완료 77, context 초과 16, stalled 6, step 한도 6, orchestrator 오류 1.
  - C6: UAT 통과 42, context 초과 30, UAT 횟수 소진 15, step 한도 12, UAT stalled 5, stalled 1, agent timeout 1.
  - 예산 초과(context + step): C2 38 → 22, C6 54 → 42.

## 4. Workflow 준수율

### 4.1 rollout 단위

| 지표 | 이전 C2 | 이전 C6 | 이번 C2 | 이번 C6 |
| --- | --- | --- | --- | --- |
| turn 1 코드 작성 | 100 | 104 | **0** | **3** |
| CGP 전 코드 작성 | 100 | 104 | 17 | 19 |
| 이탈 stage가 있는 rollout | 104 | 105 | 61 | 69 |
| skipped stage | 595 | 603 | **3** | **9** |
| merged stage | 73 | 87 | 79 | 78 |
| abandoned stage | 6 | 5 | 20 | 30 |
| 이탈 stage 회복률 | 56% | 43% | 66% | 68% |
| BT 승인 rollout | 41 | 37 | **67** | **66** |
| rollout당 fallback | 3.58 | 4.08 | 1.92 | 2.00 |

### 4.2 영역 점수 (영역 집계 프로토타입, rollout 평균)

영역은 개별 준수 항목을 묶은 것입니다(정의: `out/analysis-uat-1129/areas.py`). rollout 하나에서

1. 항목별 점수: turn 항목은 해당 없는 turn을 뺀 통과 turn 비율(0~1), stage 항목은 rollout 끝 판정으로
   stage마다 통과 1 / 실패 0, run 항목은 rollout 전체의 비율입니다.
2. 영역 점수 = 그 영역 항목 점수의 단순 평균(가중치 없음).
3. 전체 점수 = 영역 점수의 단순 평균. 표의 값은 이를 rollout 106개에 대해 평균한 것입니다.

| 영역 | turn 항목 | stage 항목 | run 항목 |
| --- | --- | --- | --- |
| flow (흐름) | gate에서 turn 종료, finish 오용 없음, finish 누락 없음, 한 turn에 stage 하나, WD turn 종료 | - | 승인된 stage 비율, 이탈 없는 stage 비율 |
| interaction (질문/승인) | 채팅으로 질문하지 않음, gate 아닌 곳에서 turn 종료 안 함, 질문 파일 경로와 stage, 답 미리 채우지 않음, 질문과 승인 요청 섞지 않음, 완료 메시지 형식 | RA/AD/FD 질문함, 답 안 받은 질문 없음 | - |
| artifacts (산출물) | - | RE/RA/AD/FD/BT 문서 섹션, CGP plan 형식, CG plan 체크 | - |
| records (기록) | audit 덧붙이기만 함 | stage별 aidlc-state 갱신 | - |
| code (코드 시점) | - | RE에서 코드 없음, CGP 전 코드 없음, 중복 파일 없음, CG에서 코드 변경 | - |
| uat (C6만) | UAT turn 항목(finish로 제출, 다른 문서 건드리지 않음, acceptance 파일과 섹션, 코드 변경) | - | - |

stage 항목은 stage마다 따로 셉니다(예: records에는 RE, RA, ... 각각의 상태 갱신이 들어갑니다).
이전 실험에서는 WP 관련, `re_timestamp`, `fd_files`, `code_summary`가 같은 영역에 들어갔습니다.

해석할 때 주의할 점:

- 영역마다 항목 수가 다른데 영역끼리는 같은 가중치로 평균합니다.
- 한 영역 안에 성격이 다른 항목이 섞여 있습니다. flow에는 과정 지표(이탈, 승인)와 turn 행동이,
  interaction에는 완료 메시지 형식 같은 형식 항목이 있고, artifacts는 거의 전부 문서 형식 항목입니다.
  그래서 형식 항목을 뺀 과정 지표로 clean stage(4.3)를 따로 만들었습니다.
- 실험 사이에 항목 구성이 달라, 영역 점수 차이의 일부는 구성 변화에서 옵니다.
- 아직 프로토타입입니다(집계 방법은 나중에 정하기로 함). `analyze.py`의 정식 지표는 항목별 비율과 clean stage입니다.

| 영역 | 이전 C2 | 이전 C6 | 이번 C2 | 이번 C6 |
| --- | --- | --- | --- | --- |
| flow | 0.65 | 0.60 | 0.88 | 0.88 |
| interaction | 0.66 | 0.66 | 0.95 | 0.95 |
| artifacts | 0.69 | 0.63 | 0.89 | 0.89 |
| records | 0.34 | 0.29 | 0.91 | 0.92 |
| code | 0.52 | 0.50 | 0.96 | 0.95 |
| 전체 | 0.57 | 0.54 | 0.92 | 0.91 |

turn 항목: gate에서 turn 종료 81/77 → 92/94%, 완료 메시지 형식 34/25 → 79/71%,
한 turn 한 stage 90/86 → 95/95%. stage 항목: RE 코드 없음 6/2 → 100/98%, aidlc-state 갱신 약 28/25 → 약 90/91%.
`asked_questions`는 정의가 바뀌어(이전: 질문 없으면 실패, 이번: n/a) 비교에서 뺐습니다.
WP, `re_timestamp`, `fd_files`, `code_summary`는 이전에만, `question_file_*`, `turn_end_off_gate`는 이번에만 있습니다.

### 4.3 clean stage (형식 항목 없는 과정 지표, analyze.py 정식 지표)

stage는 (1) skipped/merged/abandoned가 아니고 (2) simulator나 gate script가 승인했고(리뷰 한도 뒤 자동 승인 제외)
(3) CG 전 stage라면 코드를 바꾸지 않았을 때 clean입니다. 도달하지 못한 stage는 clean이 아닙니다.

| | 이전 C2 | 이전 C6 | 이번 C2 | 이번 C6 |
| --- | --- | --- | --- | --- |
| clean stage 비율 (stage 단위 평균) | 0.08 | 0.06 | 0.73 | 0.68 |
| **모든 stage가 clean인 rollout** | 0/106 | 0/106 | **25/106 (23.6%)** | **18/106 (17.0%)** |

stage별 clean(이번 C2/C6): RE 100/98, RA 73/67, AD 75/72, FD 74/61, CGP 84/78, **CG 44/37**, BT 63/62 (%).
clean이 아닌 이유(C2/C6): merged 79/78, 자동 승인 49/94, 승인 없이 끝남 77/70, abandoned 20/30, 이른 코드 22/25.

## 5. abandoned stage가 늘어난 이유

**결론: 측정 효과가 대부분이고 실제 비율은 비슷합니다.**

- 정의: 수정 요청을 받은 stage가 승인되기 전에 더 뒤 stage의 완료 메시지를 내면 abandoned
  (`aidlc_exp/workflow.py:318`). 이탈은 stage마다 **한 번만** 기록됩니다.
- 방법(`abandoned.py`): 수정 요청을 받은 stage 중 그 전에 다른 이탈로 기록되지 않은 stage를 분모로 잡고,
  각 사례의 감지 turn에서 넘어간 stage, 마지막 수정 요청, 그 turn의 변경 파일, 회복 여부를 봤습니다.

| | 이전 C2 | 이전 C6 | 이번 C2 | 이번 C6 |
| --- | --- | --- | --- | --- |
| 수정 요청 받은 stage | 465 | 391 | 331 | 410 |
| 그중 이미 skipped/merged | 357 | 325 | 37 | 49 |
| abandoned로 기록될 수 있던 stage | 108 | 66 | 294 | 361 |
| abandoned | 6 | 5 | 20 | 30 |
| 비율 | 5.6% | 7.6% | 6.8% | 8.3% |

- 이번 50건: CG→BT 26, RA→AD 13, AD→FD 5, FD→CGP/CG 4. 39건이 수정 요청 한 번 직후.
- 36건은 그 turn에 원래 stage를 실제로 고친 뒤 승인을 기다리지 않고 다음 stage까지 진행("고치고 바로 다음으로").
  CG는 코드를 고치고 테스트를 돌린 뒤 BT 완료 메시지를 내는 형태가 가장 흔했습니다.
- 19건은 직전에 finish 오용 경고를 받은 뒤. 34건은 fallback 뒤 회복, 16건은 회복하지 않음.

## 6. 준수율과 resolve의 상관

방법(`corr.py`): rollout마다 영역 점수, 이탈 stage 수, fallback 수를 계산하고, resolve(0/1)와의
point-biserial r과 순열 검정 p(10,000회)를 구했습니다. 예산 초과는 준수율과 resolve를 함께 낮추므로 뺀 집합에서도 계산했습니다.

전체 점수와 resolve의 r (p):

| | 전체 | 예산 초과 제외 |
| --- | --- | --- |
| 이전 C2 | +0.25 (0.008) | +0.18 (0.13) |
| 이전 C6 | +0.31 (0.002) | +0.47 (0.0003) |
| 이번 C2 | +0.20 (0.035) | +0.10 (0.35) |
| 이번 C6 | +0.44 (0.0001) | +0.46 (0.0002) |
| 이번 C6 before UAT | +0.43 (0.0001) | +0.44 (0.0004) |

- C6: 뚜렷한 양의 상관이 예산 초과를 빼도 남습니다. flow(r +0.36), 이탈 stage 수(예산 초과 제외 r −0.33)가 주로 기여합니다.
  UAT 영역을 빼도 r +0.31(p 0.01).
- C2: 약하고, 대부분 예산 초과라는 교란으로 설명됩니다.
- clean stage 기준(이번): 모든 stage가 clean인 rollout의 resolve는 C2 17/25(68%) vs 나머지 26/81(32%), Fisher p 0.002.
  C6 14/18(78%) vs 28/88(32%), p 0.0004.
- 실험 간으로 보면 준수율은 0.55 → 0.91로 크게 올랐지만 resolve는 +5~+9건입니다. 상관은 인과가 아니며,
  작업 난이도가 이탈과 실패를 함께 부를 수 있습니다.

## 7. CG plan 체크율

- 정의(`aidlc_exp/compliance.py:186-189`): CGP에서 쓴 `code-generation-plan.md`의 `- [ ] Step N:` 항목을
  CG에서 구현할 때마다 `- [x]`로 바꿔야 합니다. rollout 끝에 체크 안 된 단계가 하나라도 있거나 plan이 없으면 실패.
- 방법(`plan_checked.py`, `plan_checked2.py`): 마지막 `aidlc-docs.tar.gz`의 plan을 분류하고, plan 승인 뒤 plan 수정 여부,
  CGP 전 코드 작성, Part 2에서 rule 재열람, Part 2 시작 context, gate의 피드백 여부를 봤습니다.

| plan 상태 | 이번 C2 | 이번 C6 |
| --- | --- | --- |
| 모두 체크(통과) | 64 | 55 |
| 일부 체크 | 11 | 11 |
| 하나도 체크 안 함 | 24 | 36 |
| 형식 없음 / plan 없음 | 7 | 4 |

원인:

1. 실패의 대부분(60/104)이 "하나도 체크 안 함"이고, 이들은 plan 승인 뒤 plan을 다시 열지 않았습니다(C2 22/24, C6 34/36).
2. CG gate는 코드 변경만 검사하고 체크 상태를 수정 요청으로 보내지 않습니다. 체크 0개여도 CG 승인 C2 11, C6 18건.
3. Part 2에서 code-generation rule을 다시 읽은 rollout은 211개 중 1개.
4. 체크를 빠뜨린 rollout은 Part 2 시작 context가 더 깁니다(중앙값 약 115K vs 82~99K).
5. 그 밖에 CGP 전에 코드를 이미 쓴 경우(C6 10, C2 4), 일부 체크 중 예산 초과로 끊긴 경우(11건 중 4~5).

체크 여부와 resolve(`plan_checked_resolve.py`): 방향은 일관되지만 약합니다.

| 집합 | 이번 C2 | 이번 C6 |
| --- | --- | --- |
| 전체 | 52% vs 24%, r +0.28, p 0.004 | 47% vs 31%, r +0.16, p 0.11 |
| 예산 초과 제외 | 57% vs 35%, r +0.21, p 0.10 | 74% vs 57%, r +0.18, p 0.18 |
| CG 승인된 rollout만 | 64% vs 37%, r +0.25, p 0.06 | 78% vs 54%, r +0.25, p 0.09 |

체크 자체가 원인이라기보다 context를 많이 쓴 rollout이 체크도 빠뜨리고 해결도 못 하는 공통 원인일 가능성이 큽니다.

## 8. 정보 회수율과 resolve의 상관 (C6)

- 정의: rollout의 숨은 atom 중 질문 답변이나 리뷰로 agent에게 전달된 비율(`analyze.recovery`).
  atoms-v3의 종류는 hidden(저장소로 정해지지 않음), partial(일부만 정해짐), derivable(저장소로 정해지는 대조군).
  C2에는 숨은 atom이 없어 C6만 분석합니다.
- 방법(`recovery_corr.py`): rollout별 회수율(전체, UAT 경로 제외, 종류별)과 resolve의 point-biserial r, 순열 검정 p.
  예산 초과 제외 집합도 계산.

| | 이전 C6 | 이번 C6 |
| --- | --- | --- |
| 평균 회수율 | 0.69 | **0.84** |
| 전달 경로 | 리뷰 261, 질문 21 | 리뷰 236, **질문 114** |
| 회수율 vs resolve (전체) | r +0.32, p 0.0007 | r +0.19, p 0.06 |
| 회수율 vs resolve (예산 초과 제외) | r +0.56, p 0.0001 | r +0.12, p 0.37 |
| hidden 회수율 vs resolve (전체) | r +0.35, p 0.001 | r +0.22, p 0.04 |
| hidden 회수율 vs resolve (예산 초과 제외) | r +0.73, p 0.0001 | r +0.21, p 0.15 |
| 회수율 vs before UAT resolve | r +0.28, p 0.004 | r +0.17, p 0.08 |

hidden atom을 모두 회수했는지로 나누면:

| | hidden 모두 회수 | 일부만 회수 |
| --- | --- | --- |
| 이전 C6 | 20/50 해결 (40%) | 3/37 (8%) |
| 이번 C6 | 28/73 해결 (38%) | 1/14 (7%) |

해석:

- 이번에는 질문 경로가 살아나(21 → 114) 회수율이 0.84로 올랐고, 대부분의 rollout이 필요한 정보를 받습니다.
- 그래서 상관이 약해졌습니다(천장 효과). hidden atom을 다 받지 못하면 거의 해결하지 못하지만(1/14),
  다 받아도 해결은 38% 정도입니다. 회수는 해결의 **거의 필요조건이지만 충분조건은 아닙니다**.
- 이번 C6의 남은 실패는 정보 부족보다 구현 품질과 예산(context 초과 30, step 한도 12) 쪽에 있습니다.

## 9. context 초과 원인

방법: 마지막 prompt를 내용 종류별로 9B tokenizer로 분해(`context_breakdown.py --model`), turn별 prompt 증가를 stage에 배정
(`context_overflow.py`), terminal 명령 종류별 인자와 출력 크기(`context_commands.py`), heredoc 명령 출력의 토큰 수(`heredoc_echo.py`).
대상은 context 초과 C2 16, C6 30개이고 정상 종료 rollout과 비교했습니다.

1. **heredoc echo (가장 큼)**: `cat > file << 'EOF'`로 파일을 쓰면 terminal 도구가 본문 전체를 줄마다 escape code
   (`ESC[?2004l ESC[?2004h`)를 붙여 출력으로 되돌려 줍니다(출력당 30,000자에서 잘림). 내용이 인자와 출력으로 두 번 들어갑니다.

   | | heredoc 호출 | 인자 | 되돌아온 출력 | 전체 도구 입출력 중 비중 |
   | --- | --- | --- | --- | --- |
   | C2 정상 종료 | 32 | 52K자 | 99K자 | 26% |
   | C2 context 초과 | 48 | 121K자 | 334K자 | 46% |
   | C6 정상 종료 | 38 | 63K자 | 124K자 | 28% |
   | C6 context 초과 | 54 | 136K자 | 307K자 | 44% |

   context 초과 rollout의 echo 출력은 중앙값 C2 107K, C6 117K 토큰(한도 262K의 41~44%)이고, 46개 모두 55K 토큰 이상입니다.
   harness의 terminal 동작이라 C1을 포함한 모든 조건과 이전 실험에 똑같이 적용됩니다.
2. **CG 반복 수정**: stage별 증가 중앙값에서 CG가 가장 크게 다릅니다(C2 94K vs 25K, C6 64K vs 26K, turn 4 vs 2).
   수정 요청마다 코드 파일 전체를 heredoc으로 다시 씁니다(코드 heredoc 9.5회 vs 4.7회). C6는 RA/AD/FD 수정 요청도 많습니다(8.5 vs 5.5회).
3. 터진 위치: C2 CG 7, BT 8 / C6 CG 7, BT 13, UAT 10. 같은 문서 반복 읽기는 정상 종료와 차이가 없었습니다.

해결 후보(미적용): harness에서 heredoc echo 제거(권장, 모든 조건에 공평), file_editor로 파일을 쓰도록 prompt 유도.
1번은 이전 실험과 context 조건이 달라지므로 적용 시점을 정해야 합니다.

## 10. CG/BT를 반복하는 이유와 피드백 내용

방법(`cg_bt_feedback.py`): UAT를 뺀 CG/BT turn의 응답 종류, Request Changes 항목의 출처(simulator = atom 대비 지적,
script = gate 형식 검사), atom 종류(작업 설명에 있는 visible / 숨긴 hidden), 같은 atom을 이전에 지적했는지(반복)를 셌습니다.

CG: 거의 전부 simulator Request Changes입니다.

| | C2 정상 | C2 context 초과 | C6 정상 | C6 context 초과 |
| --- | --- | --- | --- | --- |
| rollout당 CG turn | 2.2 | 2.8 | 2.4 | 3.2 |
| 지적 중 simulator 출처 | 145/152 | 125/125 | 143/147 | 234/234 |
| 그중 작업 설명에 이미 있는 요구사항 | 63% | 70% | 70% | 59% |
| 그중 이미 지적받은 atom(반복) | 48% | 63% | 58% | 58% |
| Request Changes당 항목 수(중앙값) | 2 | 3 | 2 | 3 |

지적 유형(작업명 없이 바꿔 씀): 메서드 위치가 잘못돼 명세된 이름으로 노출되지 않음, 함수 이름/시그니처가 명세와 다름,
전용 에러 타입 대신 일반 에러, 기본값/파라미터 순서/반환 형식 불일치. 요구사항을 모두 받는 C2에서도 같아서,
정보 부족보다 구현 능력과 피드백 반영 실패가 원인입니다.

BT: 정상 종료 rollout은 gate script의 형식 지적이 주(BT 요약 섹션 누락 C2 112, C6 85건, 테스트 기록 항목 35/24건)이고,
context 초과 rollout은 simulator 코드 지적이 계속됩니다(C6 105건, 그중 94%가 CG에서 이미 받은 지적).

개선 후보: 지적을 한 번에 하나씩 주거나 반복 지적 표시, 파일 전체 재작성 대신 부분 수정(str_replace) 유도, heredoc echo 제거.

## 11. 남은 과제

1. C6 예산 초과 42건: heredoc echo(9장)와 CG 반복 수정(10장)이 주원인.
2. CG가 가장 약한 stage(clean 37~44%): 자동 승인, "고치고 BT로 바로" 진행, plan 체크 누락.
   - 후보: CG gate에서 체크 안 된 단계를 수정 요청에 넣기, CGP 승인 메시지에 체크 지시 한 줄 추가.
3. 미뤄 둔 것: fallback 메시지 보강(승인 방법, 반복 문구), tool call이 텍스트로 나오는 문제.
4. 9B C1은 측정 완료(3장). 반복 실행이 없어 rollout 1회 변동을 따로 추정하지 못했습니다.

## 12. 재현

- 실행: `out/launch/launch_9b_p1_1129.sh` (probe: `out/prompt-exp/probe.sh`, `full.sh`).
- 분석 스크립트(`out/analysis-p1-1129/`): `compare.py`, `mcnemar.py`, `abandoned.py`, `corr.py`, `plan_checked.py`,
  `plan_checked2.py`, `plan_checked_resolve.py`, `clean_stages.py`, `recovery_corr.py`, `context_overflow.py`,
  `context_commands.py`, `heredoc_echo.py`, `cg_bt_feedback.py`, `c1_compare.py`. C1 실행: `out/launch/launch_9b_c1_1130.sh`.
  실행: `RLLM_HOME=/data/MMI/eungizoa/rllm-home /workspace/rllm/.venv/bin/python out/analysis-p1-1129/<script>.py`.
- `analyze.py <run>`에 clean stage 절 포함.
- 커밋: f840aec1(harness 옵션, prefix), 1b5e8562, 3e9a8b98, 35cffe26, a1c19d7a, 9f0f8d49, 1aa8dba3(clean stage 지표), 37f7cc03, 87c24056, 161aaf98, f84259bf.
