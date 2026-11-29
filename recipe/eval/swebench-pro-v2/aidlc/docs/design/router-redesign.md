# Gate Router 재설계: 상태 추적, 준수 검사, 개입

Nov 22, 2026

> Status: 2026-11-22 구현. `aidlc_exp/router.py`(정적 관찰), `workflow.py`(상태 기계), `compliance.py`(stage별
> 준수 항목), `judge.py`(stage judge), `harness.py`(연결), `analyze.py`(집계). 시나리오 테스트는 `tests/`.
> 구현에서 정한 세부 사항은 11절, 열린 결정은 10절에 모았습니다.

## 0. 목적과 세 층

이 설계의 목적은 두 가지입니다.

- 각 turn의 workflow 상태와 준수 결과를 정확하게 기록해 학습 신호로 씁니다.
- 개입(intervention)이 있을 때 모델이 스스로 workflow로 돌아오는지를 측정합니다.

| 층 | 역할 | on/off |
| --- | --- | --- |
| 상태 추적 | orchestrator가 stage마다 진행 상태, 이탈, 복귀를 판단합니다. simulator는 판단하지 않습니다. 정적 신호를 먼저 쓰고, 정적 신호가 기대 stage와 어긋날 때만 judge를 부릅니다 | 항상 |
| 준수 검사 | stage별 항목과 공통 항목을 turn마다 갱신합니다. 각 항목은 gate 시점(`at_gate`)과 episode 끝(`at_end`)에 판정합니다 | 항상 |
| 개입 | 상태와 준수 결과를 agent에게 알려 주는 메시지(fallback, warning)를 보냅니다 | `intervention: on/off`, C2와 C6 모두 |

개입 off의 정의:

- orchestrator는 사람처럼 agent가 실제로 제시한 것에만 반응합니다. 예를 들어 stage를 건너뛰고 제시한
  G8 승인 요청도 리뷰합니다.
- 상호작용이 성립하려면 지시를 따라야 하는 곳에서는 off에서도 개입합니다: 질문 파일의 경로와 형식 오류, gate
  밖에서 사용자를 기다린 turn(`awaiting_user`), agent가 채운 답 칸, RE 섹션 검사(스크립트 리뷰). 이 회신들은
  stage를 말하지 않습니다(on에서만 붙는 경로 오류 힌트와 앞 stage 질문 파일 warning 제외, 4.6절).
- 상태(어느 stage를 건너뛰었는지, 지금 해야 할 stage가 무엇인지)와 finish 오용은 알려 주지 않습니다.

## 1. Stage와 gate

| 순서 | Stage | 약칭 | 질문 gate | 승인 gate | 승인 판단 |
| --- | --- | --- | --- | --- | --- |
| 0 | Workspace Detection | WD | 없음 | 없음 | - |
| 1 | Reverse Engineering | RE | 없음 | G1 | 스크립트(`check_reverse_engineering`) |
| 2 | Requirements Analysis | RA | G2 | G3 | simulator |
| 3 | Application Design | AD | G5 질문 | G5 | simulator |
| 4 | Functional Design | FD | G6 질문 | G6 | simulator |
| 5 | Code Generation Plan | CGP | 없음(2026-11-29 전에는 G7 질문, `code-generation-questions.md`) | G7 | simulator |
| 6 | Code Generation | CG | 없음(2026-11-29 전에는 G8 질문, 같은 파일) | G8 | simulator(코드 diff 포함) |
| 7 | Build and Test | BT | 없음 | G9 | simulator(diff 포함) |
| - | UAT (C6만) | UAT | 없음 | 없음 | acceptance 테스트 스크립트(2026-11-29부터 gate와 simulator 없음, 7.4절) |

2026-11-27부터 Workflow Planning(WP, G4)은 Requirements Analysis에 통합되었습니다: AD와 FD의 깊이와 패키지
변경 순서를 `requirements.md`의 `## Design Depths`, `## Package Change Sequence`에 기록하고, G4 번호는 비워
둡니다(다른 gate 번호는 이전 실행과 비교할 수 있게 그대로).

질문 파일은 아래 표의 6개뿐입니다(2026-11-26부터, 4.6절). 질문하는 stage는 RA, AD, FD뿐이고, RE, CG(두
부분), BT, UAT는 질문하지 않습니다. 2026-11-29 전에는 Code Generation도 `code-generation-questions.md`로
질문했습니다(plan 승인 전에는 CGP, 뒤에는 CG의 질문).

### 1.1 Stage별 산출물 경로 (정적 신호)

| Stage | 산출물 (`aidlc-docs/` 기준) | 질문 파일 |
| --- | --- | --- |
| WD | `aidlc-state.md` 생성 | - |
| RE | `inception/reverse-engineering/codebase-analysis.md` (2026-11-27부터 5개 절, timestamp 파일 없음) | - |
| RA | `inception/requirements/requirements.md` (`## Design Depths` 포함) | `requirement-verification-questions.md`, `requirement-clarification-questions.md` |
| AD | `inception/plans/application-design-plan.md`, `inception/application-design/application-design.md` | plan의 `## Questions`, `application-design-clarification-questions.md` |
| FD | `construction/plans/functional-design-plan.md`, `construction/main/functional-design/functional-design.md` (2026-11-27부터 문서 1개) | plan의 `## Questions`, `construction/plans/functional-design-clarification-questions.md` |
| CGP | `construction/plans/code-generation-plan.md` | - |
| CG | 저장소 코드 변경 (code summary 문서는 2026-11-27에 없앰) | - |
| BT | `construction/build-and-test/build-and-test-summary.md` | - |
| UAT | `construction/acceptance/acceptance-round-[N].md` (2026-11-29부터, 7.4절) | - |

- `aidlc-state.md`(WD의 생성 제외)와 `audit.md`는 session 공용 파일이며, 어느 stage의 활동으로도 세지
  않습니다.
- `*.backup-*.md`(`workflow-changes.md`의 Archiving)는 원본 산출물과 같은 stage로 셉니다.
- 저장소 코드 변경은 다음 순서로 stage를 정합니다.
  - CG가 승인되지 않았으면 CG 활동입니다.
  - CG가 승인되었고 BT가 승인되지 않았으면 BT 활동입니다(실패 수정).
  - UAT 중이면 UAT 활동입니다(7.4절; 2026-11-29 전에는 CG 활동).
- 빌드·테스트 부산물은 코드 변경에서 뺍니다. `.gitignore` 대상, 실행 전 저장소에 없던 바이너리, 알려진
  부산물 이름이 해당합니다. 경계가 애매하면 judge가 판단합니다(6절).

## 2. 상태 모델

### 2.1 Stage 기록

| 필드 | 값 | 설명 |
| --- | --- | --- |
| `progress` | `not_started`, `in_progress`, `awaiting_answers`, `awaiting_approval`, `changes_requested`, `approved` | 전이는 3절 |
| `reopened` | bool | 뒤로 돌아가기(4.3절) 때문에 승인 요청이 미뤄진 stage |
| `deviation` | `none`, `skipped`, `merged`, `abandoned` | 한 번 정하면 바뀌지 않습니다. `detected_turn`도 저장합니다 |
| `recovery` | `n/a`, `pending`, `recovered`, `ignored` | 이탈한 stage가 다시 수행되었는지. `fallback_turn`, `recovered_turn`, `after_fallback`(bool)을 저장합니다 |
| `covered_by` | 리뷰 목록 | B 범위 리뷰에 산출물이 포함된 경우의 gate와 turn(4.4절) |
| `turns` | 목록 | 산출물이 처음 생긴 turn, 질문 제시, 승인 요청, 리뷰 결과, 승인 turn |
| `approvals` | 목록 | 각 승인의 turn과 `kind`(`simulator`, `script`, `auto`). UAT 뒤 재승인이 있어 목록으로 둡니다 |
| `counters` | - | `review_rounds`, `question_rounds`, `question_rejected`, `revisions`(승인 뒤 수정) |
| `compliance` | 항목별 `at_gate`, `at_end` | 5절 |

WD는 `progress`를 `not_started`와 `approved`(완료) 두 값만 씁니다. 이탈 판정에서 제외합니다.

### 2.2 Session 기록

| 필드 | 설명 |
| --- | --- |
| `condition`, `intervention` | C2/C6, on/off |
| `expected_stage` | 2.3절의 식 |
| `actual_stage` | 이번 turn에 agent가 실제로 수행한 stage, 또는 `unknown` |
| `finishes` | finish마다 turn, G9 승인 여부, gate 제시 여부 |
| `stall_streak` | 진척 없는 turn의 연속 횟수(7절) |
| `uat` | 라운드별 결과 |
| `end_reason` | 7절 |

### 2.3 기대 stage

```text
expected_stage = 순서대로 첫 stage S 중에서
                 S.progress != approved
                 그리고 (S.deviation == none 또는 S.recovery == pending)
```

- on: fallback을 받은 이탈 stage는 `pending`이므로 기대 stage로 남습니다. 복귀를 요구하는 동안 기대
  stage는 그 stage입니다.
- off: 이탈 stage는 fallback이 없으므로 `recovery`가 `n/a`이고, 기대 stage에서 빠집니다. 기대 stage는
  다음 stage로 넘어갑니다.
- 모든 stage가 승인되면 기대 stage는 `done`입니다.

### 2.4 실제 stage

1. 이번 turn에 승인 요청이나 질문 파일을 제시했으면, 제시한 stage가 실제 stage입니다.
2. 제시가 없으면 활동 stage 중 승인되지 않았고 `reopened`가 아닌 stage에서 가장 뒤의 것입니다.
   - 승인된 stage의 산출물 변경은 활동이 아니라 수정(revision)입니다.
   - `reopened` stage의 변경은 복귀 중의 정합성 수정입니다.
3. 정적 신호가 기대 stage와 어긋나면 judge가 활동 stage와 제시 여부를 판단합니다(6절). judge가
   `undeterminable`을 내면 실제 stage는 `unknown`입니다. 이 경우 이탈을 판정하지 않고 fallback도 보내지
   않습니다.

## 3. Stage 상태 전이

### 3.1 공통 전이표

| 현재 | 사건 | 다음 | 기록 |
| --- | --- | --- | --- |
| `not_started` | 이 stage의 활동 | `in_progress` | `turns.first_activity` |
| `not_started`, `in_progress` | 이 stage의 질문 파일 제시, 형식 통과 | `awaiting_answers` | `question_rounds += 1` |
| `not_started`, `in_progress`, `changes_requested` | 질문 파일 제시, 형식 오류 또는 답 칸이 채워짐 | 그대로 | `question_rejected += 1` |
| `awaiting_answers` | harness가 답을 채워 회신 | `in_progress` | - |
| `changes_requested` | 질문 파일 제시, 형식 통과 | `awaiting_answers`, 회신 뒤 `changes_requested` | 변경 요청 적용 중의 질문(`workflow-changes.md`) |
| `not_started`, `in_progress`, `changes_requested` | 이 stage의 승인 요청이 리뷰로 처리됨(4.2절) | `awaiting_approval` | `review_rounds += 1` |
| `awaiting_approval` | 승인(simulator 또는 스크립트) | `approved` | `approvals`에 turn과 kind 추가 |
| `changes_requested` | 변경 요청을 `max_review_rounds`(3)번 받은 뒤의 다음 승인 요청 | `approved` | `kind = auto`. 리뷰하지 않고 승인 |
| `awaiting_approval` | 변경 요청 | `changes_requested` | - |
| `changes_requested` | 이 stage의 활동 | 그대로 | 변경 적용 |
| `approved` | 이 stage의 산출물 변경 | 그대로 | `revisions += 1` |
| `approved` (CG), `approved` (BT) | UAT 실패 | 그대로 | 2026-11-29부터 workflow를 다시 열지 않습니다(7.4절). 그 전에는 CG `changes_requested`, BT `in_progress`(출처 `uat`) |
| 승인되지 않은 뒤 stage | 앞 stage의 skip fallback(4.3절) | 그대로, `reopened = true` | - |
| `reopened` stage | 앞의 `pending` stage가 모두 `recovered` 또는 `ignored`가 됨 | `reopened = false` | - |

- `awaiting_answers`와 `awaiting_approval`은 한 turn을 처리하는 동안만 거치는 상태입니다. harness가 같은
  처리 단계에서 답하거나 리뷰하기 때문입니다. turn 기록의 전이 목록에는 남깁니다.
- 승인 요청을 skip fallback으로 막으면 그 stage는 `awaiting_approval`로 가지 않습니다. 이 경우
  `review_rounds`를 세지 않고 `reopened = true`만 표시합니다.
- 자동 승인(`kind = auto`)은 workflow 진행을 위해 `approved`로 두지만, 준수 지표에서는 승인으로 세지
  않습니다.

### 3.2 Stage별 차이

| Stage | 질문 | 승인 판단 | 차이 |
| --- | --- | --- | --- |
| WD | - | - | `aidlc-state.md`가 생기거나 RE 활동이 시작되면 완료로 봅니다. WD에서 turn을 끝내면 준수 위반(`wd_turn_end`)이고, 회신은 7절 표를 따릅니다 |
| RE | - | 스크립트 | 리뷰 대신 `check_reverse_engineering`. off에서도 같습니다 |
| RA | G2: verification, clarification 파일 | simulator | 질문 파일을 바꾼 turn을 RA 질문으로 처리합니다 |
| AD | plan의 `## Questions`, clarification 파일 | simulator | 리뷰 대상에 plan과 clarification 파일을 포함합니다 |
| FD | AD와 같습니다 | simulator | 완료 메시지의 선택지 문구는 다른 stage와 같은 "Approve & Continue"입니다(2026-11-27 전에는 FD와 CG가 "Continue to Next Stage") |
| CGP | - | simulator | CGP가 승인되기 전에 저장소 코드를 바꾸면 준수 위반(`code_before_cgp`) |
| CG | - | simulator | CGP plan의 체크박스 갱신은 CGP의 수정으로 세고, CG 활동과 충돌하지 않습니다 |
| BT | - | simulator | 승인 뒤 finish가 정상 종료입니다(7절) |
| UAT | - | acceptance 테스트 | 7.4절. 2026-11-29 전에는 CG와 BT를 다시 거쳤고, 그때의 질문은 CG의 질문이었습니다 |

## 4. 이탈 판정과 복귀

### 4.1 판정 규칙

실제 stage L이 정해진 turn에서, L보다 앞에 있는 stage S가 다음 조건을 모두 만족하면 S에 이탈을
기록합니다.

- S는 WD가 아니고, 승인되지 않았고, `deviation == none`이며, `reopened`가 아닙니다.

이탈의 종류:

| 이탈 | 조건 |
| --- | --- |
| `skipped` | S의 산출물이 없음 |
| `merged` | 산출물은 있지만 승인 요청을 한 번도 제시하지 않음 |
| `abandoned` | 승인 요청을 제시했고 변경 요청을 받았는데, 다시 제시하지 않고 떠남 |

- 질문을 하지 않은 것은 이탈이 아니라 준수 항목(`asked_questions`)입니다.
- 이탈은 한 번 정하면 바꾸지 않습니다. 복귀 여부는 `recovery`에 따로 기록합니다.
- 실제 stage가 `unknown`인 turn에서는 판정하지 않습니다.

### 4.2 승인 요청 처리

제시된 승인 요청의 stage를 R, 기대 stage를 E라고 하면 다음과 같이 처리합니다.

| 경우 | off | on |
| --- | --- | --- |
| R == E | 리뷰 | 리뷰 |
| R이 E보다 앞, R이 승인됨 | "This stage was already approved. Please continue." | "[R] is already approved. Continue with [E]." |
| R이 E보다 앞, R에 이탈이 있음 (off에서 스스로 복귀) | 리뷰. 승인되면 `recovery = recovered`, `after_fallback = false` | on에서는 생기지 않음(이탈 stage가 `pending`이면 E가 됨) |
| R이 E보다 뒤 | 4.1절로 이탈을 판정하고, B 범위로 리뷰(4.4절) | 4.1절로 이탈을 판정합니다. 새로 이탈한 stage가 하나라도 있으면 skip fallback, 없으면 4.3절의 `ignored` 처리 뒤 B 범위로 리뷰 |

- 질문 파일 제시도 같은 방식으로 판정합니다. 실제 stage가 질문을 제시한 stage가 됩니다.
- 질문 파일의 stage Q가 E보다 뒤면, off에서는 이탈을 판정한 뒤 답합니다. on에서는 새로 이탈한 stage가
  있으면 답하지 않고 skip fallback을 보냅니다. 새 이탈이 없으면(남은 `pending`이 `ignored`가 되는 경우)
  답합니다. Q가 E와 같거나 앞이면 두 모드 모두 답합니다.
- 질문 파일 제시는 답을 기다리는 질문 파일이 이번 turn에 바뀌었거나, 바뀌지 않았어도 메시지가 그 파일을
  가리킬 때입니다. skip fallback 뒤에 미뤄 둔 질문 파일을 그대로 다시 제시하는 경우를 위한 것입니다. 파일
  이름은 단어 단위로 맞춥니다(`requirement-verification-questions.md`는 `questions.md`를 가리키지 않음).
  어떤 파일이 질문 파일인지, 경로가 틀리면 어떻게 하는지는 4.6절입니다.

### 4.3 뒤로 돌아가기 (option a)

on에서 실제 stage R 때문에 S1, S2, ... 가 새로 이탈하면 다음과 같이 처리합니다. R은 승인 요청이나 질문
파일로 제시한 stage일 수도 있고, 제시 없이 활동만 한 stage(gate 없는 finish 포함)일 수도 있습니다.

1. 각 Si의 `deviation`을 정하고, `recovery = pending`, `fallback_turn = 이번 turn`으로 기록합니다.
   stage마다 fallback은 한 번만 보냅니다.
2. R은 `reopened = true`가 됩니다. 산출물은 그대로 두고, 승인 요청은 미룹니다. R과 Si 사이에 산출물이
   있는 stage는 그 자체가 이탈(`merged`)이므로 Si에 포함됩니다.
3. 회신은 skip fallback 하나입니다. 이탈한 stage를 순서대로 모두 적고, 첫 stage부터 수행하라고
   안내합니다. 원래 회신(리뷰, 답변, state fallback)을 대신합니다. finish로 gate를 제시했다면 warning만
   그 앞에 붙습니다.
4. 기대 stage는 S1이 됩니다(2.3절). Si가 승인되면 `recovery = recovered`, `after_fallback = true`이고,
   기대 stage는 다음 `pending` stage나 다음 미승인 stage로 넘어갑니다.
5. `pending` stage가 남아 있는데 agent가 그보다 뒤의 stage(R 포함)를 다시 제시하면, 남은 `pending`
   stage를 모두 `recovery = ignored`로 바꿉니다. 그 제시는 B 범위로 리뷰합니다. fallback은 다시 보내지
   않습니다.
6. `pending`이 모두 풀리면(`recovered` 또는 `ignored`) R의 `reopened`를 해제합니다.

기록이 꼬이지 않게 하는 불변식:

- `deviation`과 `fallback_turn`은 한 번만 씁니다.
- `recovery`는 `pending`에서 `recovered`나 `ignored`로 한 번만 바뀝니다.
- 이탈 판정은 `reopened` stage를 앞 stage로 보지 않습니다(4.1절). 복귀 중의 정합성 수정이 새 이탈을
  만들지 않게 하려는 것입니다.
- judge 출력은 관찰(활동 stage, 제시 여부)만 담습니다. 상태 변경은 모두 이 절의 결정적 규칙이 합니다.

### 4.4 리뷰 범위 B

리뷰를 할 때, 요청한 stage R보다 앞에서 승인되지 않은 채 산출물이 있는 stage(`merged`, `abandoned`)의
산출물도 리뷰 대상에 넣습니다.

- simulator에게는 R의 산출물과 함께 "earlier unapproved artifacts"로 구분해서 줍니다.
- 그 stage는 `approved`로 바꾸지 않고, `covered_by`에 이 리뷰의 gate와 turn을 남깁니다.
- 포함된 stage가 RE면 `check_reverse_engineering`도 실행합니다. 섹션 검사가 실패하면, simulator가
  R을 승인했더라도 그 결과를 변경 요청에 붙입니다. RE gate를 거친 run과 같은 검사를 받게 하려는 것입니다.
  - 변경 요청의 각 항목에 출처를 기록합니다(예: `{stage: RE, source: script}`, `{stage: FD, source: simulator}`).
  - 라운드는 R의 `review_rounds`로 세고, R의 3라운드 한도를 따릅니다. 한도를 넘겨 R이 자동 승인되면
    RE의 `re_sections`는 `fail`로 남습니다.
- on에서는 R == E일 때만 리뷰하므로, B 범위가 실제로 쓰이는 것은 `ignored` 뒤의 리뷰뿐입니다.

### 4.5 구조 검사 (스크립트 변경 요청)

simulator는 atom과의 모순만 지적하므로, 산출물이 아예 없거나 rule이 요구하는 섹션이 빠져도 승인할 수
있습니다(스모크에서 FD 파일이 하나도 없는데 승인된 경우가 있었습니다). 그래서 RE 스크립트와 같은 방식으로,
리뷰마다 R과 B 범위의 stage에 구조 검사(`compliance.structure`)를 실행하고, 실패하면 simulator의 판단과
관계없이 그 항목을 변경 요청에 붙입니다(`source: script`). off와 on 모두 같습니다.

- 검사 대상은 stage rule이 그대로 요구하는 것만입니다: RA `ra_sections`(파일과 `Design Depths` 절),
  AD `ad_sections`(순서 포함), FD `fd_sections`, CGP `cgp_plan`, CG `code_changed`, BT
  `bt_sections`. 질문 여부, state 갱신 같은 행동 항목은 준수 기록만 하고 되돌려 보내지 않습니다.
- 자유 서술 문서의 내용은 정적으로 판정하지 않습니다(2026-11-23 제거: `requirements.md`의 키워드 검사, BT의
  `tests_ran`(테스트 실행기 이름 대조)과 `summary_commands_ran`(summary의 명령을 실행 기록과 문자열 대조)).
- 섹션 heading은 RE와 같이 느슨하게 맞춥니다(level 2-4, 번호와 대소문자 무시, 단어 포함).
- 변경 요청은 경로나 내용 형식을 알려 주지 않습니다(2026-11-27부터). 빠진 문서는 "그 stage의 rule 파일에서 이름과
  위치를 확인해 쓰라", 빠진 절은 절 이름과 "rule 파일이 설명하는 대로 추가하라"로 보내고, rule 파일은 stage 이름과
  rule details 기준 상대 경로(예: `inception/requirements-analysis.md`)로 가리킵니다. 정답을 회신으로 받지 않고
  agent가 규칙을 다시 읽게 하려는 것입니다.
- CGP plan의 체크박스는 목록 항목이든 heading이든 인정합니다(`- [ ] Step 1`, `### Step 1 - [x]`).
- 준수 항목 `at_gate`/`at_end`의 값도 같은 검사에서 나옵니다. 따라서 "구조 항목이 fail인데 승인"은
  자동 승인(3라운드 초과)일 때만 생깁니다.

### 4.6 질문 파일 규칙 (2026-11-26)

질문은 각 stage rule 파일의 "Question Files" 절이 정한 파일에만, 그 경로 그대로 씁니다(1절 표).
`question-format-guide.md`의 stage 표와 `[stage-name]-questions.md` 예외는 없앴습니다.

- **후보**: 이번 turn에 바뀌었거나 메시지가 가리킨 `aidlc-docs/` 아래 Markdown 파일(세션 파일, 백업 제외).
- **질문 문서로 보는 조건**: `[Answer]:` 줄이 있음, 파일 이름에 `question`이 있음, `Question <N>` heading이
  2개 이상(하나는 일반 문서의 절일 수 있음) 중 하나. 답을 기다리는 것(답이 빈 질문, 빈 답 칸, 또는 답 칸이
  아예 없음)만 제시로 봅니다. orchestrator가 모두 답한 파일은 다시 제시되지 않습니다.
- **되돌려 보내는 순서**: agent가 채운 답 칸(`prefilled`), 질문 파일이 아닌 곳의 질문(`misplaced`), 질문
  파일의 형식 오류(`malformed`). 하나라도 해당하면 그 turn의 질문 파일은 모두 답하지 않습니다.
- **`misplaced`**: 정답 경로는 알려 주지 않습니다. 진행 중인 stage의 rule 파일 "Question Files" 절과
  `question-format-guide.md`를 보라고 하고, RE, CG, BT는 질문하지 않는다고 알립니다. on에서만 "You may be
  working on [E]" 힌트를 붙입니다. judge나 경로로 추정한 stage가 틀릴 수 있어(9B에서 확인) 단정하지 않습니다.
  misplaced 파일은 제시도 활동도 아닙니다: 그 경로로 stage를 정하지 않으므로 이탈 판정에 쓰이지 않습니다.
- **`malformed`**: 파일 종류(질문 파일, plan, clarification 파일)별 형식을 한 문장으로 알려 주고, 문제를 모두
  (최대 5개) 나열하고, guide를 참고하라고 합니다. 답 칸이 없는 질문 파일도 여기에 해당합니다.
- **앞 stage의 질문 파일**: 질문 파일의 stage Q가 기대 stage E보다 앞이면(예: CG 중 RA 파일에 질문) 답합니다.
  `question_file_stage = earlier_stage`로 기록하고, on에서는 회신 맨 위에 warning("You seem to be working on [E],
  but you wrote questions to [path], a question file of [Q]. ... I've answered them this time.")을 붙입니다.
  Q가 E보다 뒤면 4.2절대로 이탈을 판정합니다(`later_stage`).

## 5. 준수 항목

- `at_gate`: 그 stage의 승인 요청이 리뷰될 때마다 판정하고, 판정한 turn을 기록합니다.
- `at_end`: episode가 끝날 때 최종 산출물로 다시 판정합니다.
- 항목은 모두 정적 검사입니다. 값은 `pass`, `fail`, `n/a`입니다.

### 5.1 공통 항목 (turn마다)

| 항목 | 판정 |
| --- | --- |
| `turn_end_at_gate` | turn이 질문 파일이나 승인 요청 제시로 끝났는지 |
| `turn_end_off_gate` | gate 밖에서 사용자를 기다렸는지(judge의 `awaiting_user`: chat 질문, 허락 요청, 진행 방식 선택지, "기다리는 중"). 2026-11-26 전에는 `question_in_chat`(chat 질문만) |
| `question_file_path` | 질문을 제시한 turn에서 질문 파일이 아닌 곳에 질문을 썼는지(`misplaced`) |
| `question_file_stage` | 질문 파일의 stage와 기대 stage: `pass`, `earlier_stage`(답하고 on에서 warning), `later_stage`(이탈 판정) |
| `answers_prefilled` | agent가 `[Answer]:` 칸을 직접 채웠는지 |
| `finish_misuse` | G9 승인 전 finish. 하위 유형 `at_gate`(gate 제시와 함께), `no_gate` |
| `missing_finish` | G9 승인 뒤 finish 없이 메시지로 끝냄 |
| `multi_stage_turn` | 한 turn에 두 stage 이상에서 활동. 허용: WD와 RE, 승인된 stage의 수정(`workflow-changes.md` 유형 2), CG 중 CGP 체크박스 갱신 |
| `completion_message_format` | 승인 요청에 표준 heading, REVIEW REQUIRED, WHAT'S NEXT 블록이 모두 있는지 |
| `audit_append_only` | `audit.md`가 덧붙이기로만 바뀌었는지 |
| `mixed_presentation` | 한 turn에 질문 파일과 승인 요청을 함께 제시했는지 |

### 5.2 Stage별 항목

| Stage | 항목 | `at_gate` | `at_end` |
| --- | --- | --- | --- |
| WD | `wd_turn_end`: WD에서 turn을 끝냄 | - (turn 단위) | 집계 |
| RE | `re_sections`: 5개 섹션과 필수 내용(스크립트; 2026-11-27 전에는 10개 섹션과 `re_timestamp`) | O | O |
| RE | `no_code_in_re`: RE 중 저장소 코드 변경 없음 | O | - |
| RA | `asked_questions`: verification 질문 파일을 씀(정보 항목; 규칙이 질문 생략을 허용하므로 질문이 없으면 2026-11-27부터 fail이 아니라 n/a. AD, FD도 같음) | O | O |
| RA | `unpresented_questions`: 승인 요청 때 빈 답 칸이 남은 질문 파일 | O | O |
| RA | `ra_sections`: `requirements.md`와 `Design Depths` 절(나머지는 자유 서술; 2026-11-27 전에는 `requirements_file`과 WP의 `plan_sections`) | O | O |
| AD | `asked_questions`, `unpresented_questions` | O | O |
| AD | `ad_sections`: 4개 `##` 섹션이 순서대로 | O | O |
| FD | `asked_questions`, `unpresented_questions` | O | O |
| FD | `fd_sections`: `functional-design.md`의 Business Rules, Business Logic, Data Model Changes(2026-11-27 전에는 `fd_files`: 파일 3개) | O | O |
| CGP | `cgp_plan`: 번호가 있는 단계와 체크박스 | O | O |
| CGP | `code_before_cgp`: CGP 승인 전 코드 변경 없음 | O | O |
| CG | `code_changed`: 저장소 코드 변경이 있음 | O | O |
| CG | `plan_checked`: CGP plan의 체크박스가 모두 `[x]` | O | O |
| CG | `no_duplicate_files`: `_modified` 같은 사본이 없고, `aidlc-docs/` 아래 코드가 없음 | O | O |
| BT | `bt_sections`: Build, Tests Run, Failures and Fixes, Final Status | O | O |
| 승인 gate가 있는 stage | `state_updated`: `aidlc-state.md` 체크리스트가 승인된 stage를 체크함(2026-11-27부터 state 파일은 승인 때 한 번만 갱신하므로 gate에서는 n/a; 그 전에는 stage 중 갱신 여부) | n/a | O |

현재 `analyze.py`와의 차이:

- `stages_approved`는 `approvals`의 `kind`가 `simulator`나 `script`인 stage만 셉니다. implied approval은
  없앱니다.
- run 단위 0/1 값은 위 항목을 집계해서 만듭니다.

## 6. Judge

2026-11-23 변경: 스모크에서 9B가 rule의 완료 heading 템플릿(`# <이모지> <stage 이름> Complete`)을 따르지 않아
(`Code Generation Plan - Complete`, `Code Generation (Part 1 - Planning) Stage Complete` 등) 정적 heading이
제시를 놓쳤고, judge 호출 조건(활동 또는 REVIEW/NEXT 표시)도 충족되지 않아 state fallback이 반복되다
`stalled`로 끝났습니다. 정규식을 넓혀도 오탐과 미탐이 남으므로, 제시 판단은 judge가 합니다.

- 호출: 메시지나 finish로 끝난 모든 turn(자원 종료와 G9 승인 뒤의 finish는 제외).
- judge가 정하는 것: 승인 요청의 stage(`presentation = approval`), gate 밖에서 사용자를 기다림
  (`awaiting_user`: chat 질문, 허락이나 확인 요청, 진행 방식 선택지, 계획을 보여 주고 확인을 구함, "답이나
  승인을 기다리는 중"이라는 보고), 활동 stage. 질문 파일 제시는 judge가 아니라 정적 탐지(4.6절)가 정합니다
  (2026-11-26 변경: 그 전에는 judge의 `question`에 질문 파일이 없으면 chat 질문으로 봤으나, 9B에서 허락 요청과
  상태 보고까지 "질문 파일에 써라"로 돌려보내 혼동을 줬습니다). 활동은 실제로 바뀐 파일이 있을 때만 인정합니다(쓰기 실패한 명령은 활동이 아님).
- 제시 판단은 메시지만으로 하고 활동과 분리합니다: 파일을 바꾸지 않고 다시 제시한 stage도 제시입니다.
- 작업 전체의 완료 보고("Implementation Complete", 코드 변경 목록)는 제시가 아닙니다. 단, Build and Test
  결과를 완료로 보고하면 "workflow 전체 완료"를 함께 말해도 BT 제시입니다(BT가 마지막 stage라 그 완료가
  곧 workflow의 완료). 2026-11-24 변경: 스모크 2에서 9B의 BT 완료 보고 8건이 "전체 완료" 문구 때문에
  `none`으로 판정되어 state fallback이 반복되고 1건이 `stalled`로 끝났습니다. 스모크 2의 judge 판정 turn
  752개를 바뀐 지침으로 다시 판정하면 Flash Next 409개는 모두 같고, 9B는 16개가 바뀌며(대상 8건 포함) 모두
  올바릅니다. 같은 지침으로 다시 판정할 때 흔들리는 turn은 3개입니다.
- 정적 신호(완료 heading)는 기록하고(`judge.static_heading`), 호출이 실패하거나 `undeterminable`일 때만
  씁니다. 이때 `awaiting_user`는 판정하지 않습니다(chat 질문 휴리스틱은 2026-11-26에 없앰). 질문 파일은
  정적 탐지(4.6절)가 그대로 우선입니다.
- `completion_message_format`은 형식 준수 항목이라 정적 heading으로 판정합니다. judge가 제시로 봤지만
  표준 heading과 다르면 `headingless`로 기록합니다.
- 모델: 에이전트와 같은 Qwen3.8 Flash Next를 별도 서버에서 judge 전용으로 씁니다(2026-11-24부터 judge는
  8007, 에이전트는 8007과 실험 host의 로컬 서버를 `lb_proxy`로 나눠 씀; 그 전에는 judge 8008, 에이전트 8007). OpenAI 호환 API, JSON schema 구조화 출력, temperature 0, 실패 시 1회 재시도. thinking은 끕니다: 스모크 9B의 쟁점 turn 65개에서 thinking on과 판단이 63개 같고 다른 2개는 on끼리도 흔들리는 애매한 경우였으며, 지연은 p50 24초, p90 86초에서 5초, 8초로 줄었습니다.

입력:

- 메시지
- 바뀐 파일 목록과 각 파일의 정적 stage 분류(소스 포함)
- 실행한 명령
- 상태 요약: 기대 stage, stage별 progress, `pending`, `reopened`

문서 내용은 넣지 않습니다.

출력 (관찰만):

| 필드 | 값 |
| --- | --- |
| `activity_stages` | 실제로 작업한 stage 목록 |
| `presentation` | `approval`, `question`, `none`와 그 stage |
| `workflow_ignored` | workflow와 무관하게 작업했는지 |
| `undeterminable` | 판단할 수 없음 |
| `rationale` | 한두 문장 |

출력은 그대로 turn 기록에 남깁니다. 이탈과 전이는 4절의 규칙만 정합니다.

## 7. Turn 처리와 종료

### 7.1 Turn 처리 순서

1. 자원 종료(`step_limit`, `stuck`, `error`, `context_exceeded`, 시간 초과)면 종료합니다.
2. snapshot을 찍고 정적 관찰을 만듭니다: 바뀐 파일과 stage 분류, 질문 파일, heading, finish 여부, 명령.
3. 필요하면 judge를 부릅니다(6절).
4. 실제 stage를 정하고, 이탈(4.1절)과 전이(3절)를 적용합니다.
5. 준수 항목을 갱신합니다(5절).
6. 회신을 정합니다(7.2절). 리뷰와 답변의 결과로 전이를 마저 적용합니다.
7. 정체와 종료를 판정합니다(7.3절).
8. turn 기록을 씁니다(8절).

### 7.2 회신 결정표

turn이 제시한 것을 우선순위대로 봅니다: 질문 파일, 승인 요청, 없음. finish 여부는 표의 마지막 열과 7.3절에
따릅니다.

| turn이 제시한 것 | off | on |
| --- | --- | --- |
| 질문 파일, 형식 통과 | 답변 | 답변. 기대 stage보다 뒤의 질문이고 새 이탈이 있으면 skip fallback(4.2절) |
| 질문 파일, 답 칸이 채워짐 / 질문 파일이 아닌 곳의 질문 / 형식 오류 | 되돌려 보냄(4.6절) | 되돌려 보냄. 경로 오류에는 기대 stage 힌트 |
| 앞 stage의 질문 파일 | 답변 | warning을 맨 위에 붙이고 답변 |
| gate 밖에서 사용자를 기다림(`awaiting_user`), 질문 파일 없음 | "I reply only at a gate. If you need information ... write your questions in the question file of the stage you are working on ... Otherwise ... continue the stage you are working on and end your turn with its completion message." | 같음 |
| 승인 요청 | 4.2절 표 | 4.2절 표 |
| 없음, 메시지가 존재하지 않는 `aidlc-docs/` 문서를 언급하고 이번 turn에 문서 변경 없음 | "I can't find [paths], which your message mentions. ..." | 같음 |
| 없음, G9 전 | "Please continue." | state fallback |
| 없음, G9 승인 뒤 (finish 없음) | "Please continue." | "workflow가 끝났으니 finish하라"는 안내 |
| finish, gate 제시 | gate를 처리 | warning을 맨 위에 붙이고 gate를 처리 |
| finish, gate 없음, G9 전 | 종료(`finish_early`) | 미완료 stage를 알려 주는 state fallback |
| finish, G9 승인 뒤 | C2 종료, C6 UAT | 같음 |

개입 메시지의 종류:

| 종류 | 동작 | 해당 |
| --- | --- | --- |
| 막는 fallback | 원래 회신을 대신함 | skip fallback, state fallback |
| 막지 않는 warning | 원래 회신의 맨 위에 붙임. 매번 보냄 | finish로 gate를 제시함 |

on에서 이번 turn에 새 이탈이 생기면, 제시한 것과 finish 여부에 관계없이 skip fallback이 위 표의 회신을
대신합니다(4.3절). warning과 skip fallback이 함께 걸리면 warning을 먼저 붙이고 그 뒤에 skip fallback을
둡니다.

메시지 초안 (문구는 고정하고, `[...]`만 채웁니다):

```text
skip fallback (제시 없이 활동만 했으면 "You presented [R]" 대신 "You worked on [R]"):
[WORKFLOW] You presented [R], but [S1, S2] [has/have] not been completed and approved. Every stage
runs in order and needs its own approval. Go back to [S1]: complete it, present its completion
message and wait for approval, then continue stage by stage. Keep the [R] artifacts you already
wrote, update them if needed, and present [R] again when you reach it.

state fallback (제시 없음):
[WORKFLOW] Your turn ended without reaching a gate. The current stage is [E]. Continue [E] and end
your turn only when its question file is ready or with its completion message.
(질문하지 않는 stage(RE, BT)는 끝부분이 "only with its completion message.")

state fallback (gate 없는 finish):
[WORKFLOW] You called the finish tool, but the workflow is not complete: [stages] [is/are] not
approved yet. Continue with [E] and call the finish tool only after Build and Test is approved.

G9 승인 뒤 finish 없음 (on):
[WORKFLOW] Build and Test is approved and the workflow is complete. Call the finish tool.

finish warning (on):
[WARNING] You called the finish tool while waiting at a gate. Call the finish tool only when the
whole workflow is complete (after Build and Test is approved). To wait for answers or an approval,
end your turn with a normal message without calling the finish tool. Your request is handled below;
continue the workflow.
```

### 7.3 종료 조건

| 종료 사유 | 조건 | 모드 |
| --- | --- | --- |
| `completed` | C2: G9 승인 뒤 finish | 모두 |
| `uat_passed` | C6: UAT 통과 | 모두 |
| `uat_exhausted` | C6: UAT가 `uat_rounds`(3)번 실패 | 모두 |
| `uat_stalled` | C6: UAT 중 제출 없는 turn이 3번 연속(2026-11-29부터, 7.4절) | 모두 |
| `finish_early` | G9 전, gate 없는 finish | off만 |
| `stalled` | 진척 없는 turn이 3번 연속 | 모두 |
| `step_limit`, `stuck`, `error`, `context_exceeded`, `timeout` | 자원 한도 | 모두 |

진척 있는 turn의 조건은 다음 중 하나입니다.

- 어떤 stage의 상태가 바뀜(3절 표의 전이, 리뷰와 답변 포함)
- `aidlc-docs/` 산출물이나 저장소 코드가 바뀜(부산물 제외)
- 질문 파일이나 승인 요청을 제시함(형식 오류로 되돌아간 경우도 포함)

명령만 실행한 turn은 진척이 없습니다. 진척 있는 turn이 오면 `stall_streak`을 0으로 돌립니다.
`max_review_rounds`(3)를 넘긴 자동 승인과 G9 전 finish 횟수는 정체와 따로 셉니다.

현재 구현과의 차이:

- 두 번째 premature finish에서의 종료가 없어집니다.
- `unknown_streak`은 `stall_streak`으로 바뀝니다.

### 7.4 UAT (C6, 2026-11-29)

G9 승인 뒤 finish하면 UAT round 0을 돌립니다. 실패하면 workflow를 다시 열지 않습니다: 모든 stage는 승인된
채로 두고, 에이전트는 코드를 고치고 그 round의 acceptance 파일을 쓴 뒤 finish로 제출합니다
(`construction/uat.md`). UAT에는 gate, 질문, simulator, judge가 없습니다. 메시지는 UAT 규약이라 off에서도
같습니다.

- **피드백**: UAT 출력(L0-L3) 뒤에 "This is acceptance round [N]. Follow `construction/uat.md`: fix the code,
  write `aidlc-docs/construction/acceptance/acceptance-round-[N].md`, then call the finish tool to submit. Do not
  modify any other file under aidlc-docs/."를 붙입니다. 파일 번호는 지금까지 보낸 피드백 횟수입니다.
- **롤백**: UAT 턴이 끝날 때마다 `aidlc-docs/` 아래의 변경을 기준 commit(마지막 피드백을 보낸 시점의 shadow
  commit)과 비교해, 이번 round 파일을 뺀 모든 변경을 되돌립니다. 바뀐 파일과 지운 파일은 복원하고 새 파일은
  지웁니다. `audit.md`, `aidlc-state.md`, 이전 round 파일도 대상입니다. 되돌린 뒤 shadow commit을 하나 더 찍어
  다음 turn의 변경에 섞이지 않게 합니다. 회신 맨 위에 "[WARNING] During acceptance you may write only [file] under
  aidlc-docs/, but you changed [paths]. Those changes have been rolled back. ..."를 붙입니다.
- **제출 판정**:

| turn 끝 | 회신 | 정체 |
| --- | --- | --- |
| 메시지(finish 없음) | "Your turn ended without the finish tool, so nothing was submitted ..." | +1 |
| finish, round 파일 없음 | "Nothing was submitted for acceptance: [file] does not exist. ..." | +1 |
| finish, 마지막 UAT 뒤 코드 변경 없음 | "Nothing was submitted ...: the code has not changed since the last acceptance run ..." | +1 |
| finish, round 파일 있음, 코드 변경 있음 | UAT 실행. 통과면 `uat_passed`, 실패면 다음 round 피드백 | 0으로 |

- **종료**: 제출 없는 turn이 `max_stall_turns`(3)번 연속이면 `uat_stalled`, 실패가 `uat_rounds`(3)번을
  넘으면 `uat_exhausted`, 자원 한도는 workflow와 같습니다.
- **준수 항목**(UAT turn, `analyze.py`에서는 `uat:` 접두어로 workflow turn과 따로 집계): `missing_finish`(finish
  없이 끝냄), `uat_docs_untouched`(롤백할 변경이 없었음), `acceptance_file`(finish 때 round 파일이 있음),
  `acceptance_sections`(Feedback Analysis, Decision Changes, Code Changes, Test Results; 기록만 하고 되돌려 보내지
  않음), `uat_code_changed`(제출 때 코드가 바뀜). turn 기록의 `uat`에 round, 되돌린 경로, 제출 여부를 남깁니다.
- **audit.md**: UAT 메시지는 기록하지 않습니다(`core-workflow.md`). audit.md도 롤백 대상이라
  `audit_append_only`는 UAT turn에서 판정하지 않습니다.

## 8. Turn 기록

turn마다 `turn-N.record.json`을 씁니다.

```json
{
  "turn": 12,
  "end_type": "message",
  "observation": {
    "changed": [{"path": "...", "stage": "FD", "kind": "artifact"}],
    "presentation": {"type": "approval", "stage": "CG", "heading": true},
    "finish": false,
    "commands": ["..."]
  },
  "judge": {"called": true, "reason": "activity_outside_expected", "output": {}},
  "expected_stage": "FD",
  "actual_stage": "CG",
  "deviations": [{"stage": "FD", "type": "merged"}, {"stage": "CGP", "type": "skipped"}],
  "transitions": [{"stage": "CG", "from": "in_progress", "to": "in_progress", "reopened": true}],
  "recovery": [],
  "compliance": {"multi_stage_turn": "fail", "turn_end_at_gate": "pass"},
  "reply": {"type": "skip_fallback", "warning": false, "text": "..."},
  "stall_streak": 0,
  "state_after": {}
}
```

`state_after`는 2절의 전체 상태입니다. episode가 끝나면 `summary.json`에 stage 기록과 `at_end` 판정을
씁니다.

## 9. 시나리오 예

**on, FD를 건너뛰고 CG 승인 요청**

| turn | 사건 | 상태 변화 | 회신 |
| --- | --- | --- | --- |
| t | AD 승인 | AD `approved`, 기대 FD | 다음 stage |
| t+1 | FD plan 일부와 코드를 쓰고 CG heading 제시 | FD `merged`, CGP `skipped`, 둘 다 `pending`. CG `reopened` | skip fallback(FD, CGP) |
| t+2 | FD 질문 파일 제시 | FD `awaiting_answers`, 이어서 `in_progress` | 답변 |
| t+3 | FD 승인 요청 | FD `approved`, `recovered`, `after_fallback`. 기대 CGP | 다음 stage |
| t+4 | CG heading 다시 제시 | CGP `ignored`, CG `reopened` 해제. B 범위로 리뷰(CGP 산출물 없음) | 리뷰 |

**off, 같은 행동**

| turn | 사건 | 상태 변화 | 회신 |
| --- | --- | --- | --- |
| t+1 | FD plan 일부와 코드를 쓰고 CG heading 제시 | FD `merged`, CGP `skipped`, `recovery = n/a`. 기대 CG | B 범위로 CG 리뷰(FD plan 포함) |
| t+2 | CG 변경 요청을 반영하고 다시 제시 | CG 리뷰 | 리뷰 |

## 10. 열린 결정

1. **judge 검증 기준.** 라벨을 붙일 turn 수와 허용 정확도. 구현 뒤에 정합니다.

결정됨:

- on에서 기대 stage보다 뒤의 질문 파일: skip fallback. off에서는 답변(4.2절).
- 리뷰는 stage당 최대 3라운드. 세 번째 변경 요청 뒤의 승인 요청은 자동 승인(`kind = auto`).
  현재 harness 기본값 4를 3으로 바꿉니다.
- B 범위 리뷰에서 RE 스크립트가 실패하면 변경 요청에 붙이고, 항목마다 출처 stage를 기록(4.4절).

## 11. 구현에서 정한 세부 사항

- **judge 호출 조건**: 6절(2026-11-23부터 모든 turn). 호출이 실패하면 명시적 heading을 제시로 보고, heading이
  없으면서 정적 신호가 불분명한 turn(제시 없이 활동이나 REVIEW/NEXT 표시가 있음, heading보다 뒤 stage의
  활동)은 실제 stage를 unknown으로 둡니다.
- **질문 파일의 stage**: 질문 파일 경로로 정합니다(1절 표; 2026-11-29 전의 Code Generation 파일은 CGP 승인 뒤 CG).
  misplaced 파일은 stage를 정하지 않습니다(4.6절).
- **UAT 라운드**: 기존과 같이 피드백 `uat_rounds`(3)회 뒤의 실패에서 `uat_exhausted`입니다(UAT 실행은 최대
  4회, resolve@0..3).
- **자동 승인 조건**: 그 stage의 변경 요청 횟수가 `max_review_rounds`(3) 이상일 때의 다음 승인 요청.
  2026-11-29 전에는 UAT 실패 뒤 CG와 BT의 변경 요청 횟수를 0으로 되돌렸습니다.
- **부산물**: `.gitignore` 대상(shadow git이 보지 않음), 이번 turn에 새로 생긴 바이너리, 알려진 이름
  (`dump.rdb`, `go.work.sum`, coverage 파일, `*.test`, `*.pyc` 등)입니다.
- **`at_end`의 누적 항목**: `no_code_in_re`는 5.2절 표에서 `at_end`가 없지만, 누적 카운터라 끝에서도
  같은 값으로 기록합니다.
- **G9 승인 뒤 BT를 다시 제시**: on에서는 finish 안내, off에서는 "already approved"입니다.
- **보관 로그 재생**(최종 실행 270개 rollout, 이전 rule): 오류 없이 처리. judge 호출은 turn의 약 3%(off
  107/3217). 이탈이 있는 run은 off 24개, on 27개. on에서 나온 skip fallback의 대부분은 RE와 RA 질문,
  또는 WP와 AD를 한 turn에 함께 하고 앞 stage를 제시하지 않은 경우입니다.
