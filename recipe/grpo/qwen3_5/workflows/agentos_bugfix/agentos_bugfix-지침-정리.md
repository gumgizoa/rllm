# agentos_bugfix 지침 정리

Agentic Intelligence Lab  
1 12월, 2026

- 대상: `recipe/grpo/qwen3_5/workflows/agentos_bugfix/` 의 지침 문서 (커밋 45115a5d)
- 출처 표기: `문서:줄`. 문서 약어는 IN instruction.md, SP system-prompt.j2, CW overview.md, SS shape-spec.md, WS write-spec.md, CT create-tasks.md, IT implement-tasks.md
- 문서 원문은 영어임. 여기서는 내용만 옮김

## 1 문서 구성

| 약어 | 파일 | 줄 수 | 역할 | 에이전트가 받는 방식 |
| --- | --- | --- | --- | --- |
| SP | `system-prompt.j2` | 184 | openhands-sdk의 system prompt. 절차 구역(60~76행)만 이 wf의 안내로 바꿈 | system prompt |
| IN | `instruction.md` | 7 | 네 명령을 순서대로 하라, 먼저 overview.md를 열라 | 과제 문장에 붙음 |
| CW | `docs/overview.md` | 94 | 진입 문서. 네 명령의 경로, spec 폴더, 전 단계 공통 규칙, 끝내는 시점 | `/agent-os/overview.md` |
| SS | `docs/commands/shape-spec/shape-spec.md` | 203 | stage 1 | `/agent-os/commands/…` |
| WS | `docs/commands/write-spec/write-spec.md` | 88 | stage 2 | 〃 |
| CT | `docs/commands/create-tasks/create-tasks.md` | 134 | stage 3 | 〃 |
| IT | `docs/commands/implement-tasks/implement-tasks.md` | 202 | stage 4. 코딩 규칙 6개가 안에 적혀 있음 | 〃 |

## 2 전체 흐름

overview.md → shape-spec(initialization.md, requirements.md 작성) → write-spec(spec.md 작성) → create-tasks(tasks.md 작성) → implement-tasks(코드 수정 → 검증 → 보고서) → `finish`

- 각 명령은 한 번씩, 이 순서로 함. 명령 문서는 그 명령에 이르렀을 때 열고, 기억이 아니라 문서를 보고 수행함 (CW:14, CW:27)
- 각 문서의 끝이 다음 문서를 가리킴. 반복은 없음. 예외는 하나: implement-tasks PHASE 3에서 수정 때문에 테스트가 실패하면 PHASE 2로 한 번 돌아감 (CW:27)

### 2.1 산출물

경로: `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`. shape-spec이 한 번 만들고 뒤의 명령이 모두 여기서 작업함 (CW:44). 아래에서 `S` 로 표기.

| 경로 | 쓰는 단계 | 내용 |
| --- | --- | --- |
| `S/planning/initialization.md` | shape-spec PHASE 1 | 과제 문장 그대로 |
| `S/planning/requirements.md` | shape-spec PHASE 2 | 질문과 스스로 답한 내용, 재사용할 코드 |
| `S/spec.md` | write-spec | 명세 |
| `S/tasks.md` | create-tasks | task 목록. implement-tasks가 체크하고 task를 더할 수 있음 |
| `S/verify/` | implement-tasks | 스크립트로 쓴 테스트, 임시 파일. 필요할 때 직접 만듦 |
| `S/verifications/final-verification.md` | implement-tasks PHASE 3 | 최종 검증 보고서 |

## 3 단계별 지침

### 3.1 shape-spec

**PHASE 1: 폴더 만들기** (SS:7)

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | kebab-case 이름을 정해 `/tmp/agent-os/specs/<오늘 날짜>-<이름>/planning` 생성 | SS:29 |
| 2 | `verifications/` 폴더 생성 | SS:52 |
| 3 | 과제 문장을 `planning/initialization.md` 에 고치지 않고 그대로 씀 | SS:58 |

**PHASE 2: 요구사항 조사** (SS:66)

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | initialization.md를 읽음 | SS:85 |
| 2 | 번호 붙은 질문 4~8개를 만듦. "X라고 가정하는데 맞는가" 형태. | SS:89 |
| 2 | 질문 끝에 "비슷한 기존 기능이 있는가"라는 재사용 질문을 반드시 넣음 | SS:91 |
| 2 | 각 질문에 대해 스스로 답함. 과제 문장과 저장소에서 가장 그럴듯한 답을 고르고 근거를 적음 | SS:120 |
| 3 | 재사용 질문은 저장소를 직접 찾아서 답함. `(assumed) <경로> — <근거>` 로 적고, 없으면 "No similar existing features identified for reference." | SS:128 |
| 4 | 모은 것을 `planning/requirements.md` 한 파일에 작성. | SS:134, SS:136 |

requirements.md 양식 (SS:138~192)

| 절 | 내용 |
| --- | --- |
| `# Spec Requirements: [이름]` | 제목 |
| `## Initial Description` | initialization.md의 글 |
| `## Requirements Discussion` / `### First Round Questions` | `**Q1:**` … 과 `**Answer:** (assumed) 답 — 근거` |
| `### Existing Code to Reference` | 찾은 기능의 경로와 근거, 또는 "없음" 문장 |
| `## Requirements Summary` / `### Functional Requirements` | 핵심 기능 |
| `### Reusability Opportunities` | `(assumed) 경로 — …` |
| `### Scope Boundaries` | `**In Scope:**`, `**Out of Scope:**` |
| `### Technical Considerations` | 연동 지점, 제약, 따를 패턴 |

제약 (SS:194~199)

- 기술 명세를 쓰지 않음. 조사한 것만 requirements.md에 기록
- 가정한 답마다 근거를 적음
- 비슷한 기능의 경로를 write-spec이 참조할 수 있게 적음

### 3.2 write-spec

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | requirements.md를 읽고 분석함 | WS:15, WS:18 |
| 2 | 명세를 쓰기 전에 저장소에서 재사용할 코드와 패턴을 검색함 | WS:28 |
| 3 | `S/spec.md` 를 씀 | WS:47 |

spec.md 양식 (WS:55~77)

| 절 | 내용 | 제한 |
| --- | --- | --- |
| `# Specification: [이름]` | 제목 | |
| `## Goal` | 핵심 목표 | 1~2문장 |
| `## Specific Requirements` | 굵은 이름의 요구사항과 그 아래 글머리 | 요구사항 10개까지, 각 글머리 8개까지 |
| `## Existing Code to Leverage` | 굵은 이름의 기존 코드와 어떻게 재사용할지 | 5개까지, 각 글머리 5개까지 |
| `## Out of Scope` | 이 spec에서 만들지 않을 것 | 10개까지 |

제약 (WS:79~84)

- 새 구성 요소를 명세하기 전에 항상 재사용할 코드를 찾음
- spec.md에 실제 코드를 쓰지 않음 (WS:49)
- 절마다 짧게 씀
- 양식을 벗어나지 않고 절을 더하지 않음

### 3.3 create-tasks

**PHASE 1: 입력 확인** (CT:7)

- spec.md와 requirements.md 중 하나 이상이 있어야 함. 없으면 spec 폴더에서 찾아 읽고, 그래도 없으면 shape-spec과 write-spec을 먼저 함 (CT:13)

**PHASE 2: task 목록 작성** (CT:15)

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | spec.md, requirements.md를 읽고 분석함 | CT:32 |
| 2 | `S/tasks.md` 를 씀. 예시 양식의 내용을 이 변경에 맞게 바꿈 | CT:40, CT:42 |

tasks.md 양식 (CT:44~109)

| 부분 | 내용 |
| --- | --- |
| `# Task Breakdown: [이름]` | 제목 |
| `## Overview` | `Total Tasks: [수]` |
| `## Task List` | 영역 제목(`###`) 아래 `#### Task Group N: [이름]` |
| Task Group | `**Dependencies:**`, 체크박스 task(`- [ ] N.0 …`)와 하위 task(`- [ ] N.M …`), `**Acceptance Criteria:**` |
| 구현 그룹의 하위 task | x.1 테스트 2~8개 작성 → 수정(`[바꿀 것] in [파일 경로]`) → 마지막에 그 테스트와 바뀐 코드의 기존 테스트 실행 |
| 테스트 검토 그룹 | 앞 그룹의 테스트 검토 → 빈 곳 분석 → 테스트 10개까지 추가 → 이 변경의 테스트만 실행 |
| `## Execution Order` | 그룹을 구현할 순서 |

- 그룹 구성, 순서, 하위 task 수는 바꿀 수 있음. 세 절(`## Overview` 와 `Total Tasks:` 줄, `## Task List`, `## Execution Order`)은 반드시 둠 (CT:111, CT:116)

제약 (CT:118~130)

| 제약 | 출처 |
| --- | --- |
| task는 구체적이고 확인할 수 있게 씀 | CT:120 |
| 코드를 고치는 하위 task는 task 줄에 고칠 파일의 저장소 경로를 적음. 구현 중에 더하는 task도 같고, 그 파일을 고치기 전에 더함 | CT:121 |
| 관련된 task끼리 묶음 | CT:122 |
| 구현 그룹은 테스트를 2~8개만 씀. 핵심 동작만 다룸 | CT:124, CT:125 |
| 테스트 확인은 새로 쓴 테스트와 바뀐 코드의 기존 테스트만 돌림. 전체 테스트는 아님 | CT:126 |
| 테스트 검토 그룹은 필요할 때만 10개까지 더함 | CT:127 |
| 그룹은 테스트 작성(x.1)으로 시작해 테스트 실행으로 끝남 | CT:128 |
| 테스트는 `S/verify/` 아래의 스크립트이거나, 바뀐 코드를 다루는 기존 테스트 모듈에 더한 함수임. 기존 테스트 줄은 고치거나 지우지 않음 | CT:129 |
| 그룹마다 Acceptance Criteria를 넣음 | CT:130 |

### 3.4 implement-tasks

**PHASE 1: 구현할 그룹 정하기** (IT:11)

- 지시가 따로 없으면 tasks.md의 모든 그룹을 순서대로 구현함. 첫 그룹부터 PHASE 2를 함 (IT:19)

**PHASE 2: 구현** (IT:21). 그룹 하나에 한 번씩 반복함

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | 현 group의 task만 구현. task에 없는 필요한 작업을 찾으면 tasks.md에 먼저 더한 뒤 구현함. 줄 추가만 하고, 있던 task는 고치거나 지우지 않음| IT:25 |
| 2 | spec.md, requirements.md와 저장소의 패턴을 분석하고 그룹을 구현함 | IT:29~31 |
| 3 | 구현한 task를 tasks.md에서 `- [x]` 로 체크함 | IT:32 |
| 4 | 자기가 쓴 테스트와 바뀐 코드의 기존 테스트를 돌려 통과시킴 | IT:39 |
| 5 | 테스트가 코드 수정 또는 자기 테스트가 오류로 실패하면 수정이나 그 테스트를 고치고 다시 돌린 뒤에 그룹의 마지막 하위 task를 체크함 | IT:42 |
| 6 | 시도는 다섯 번까지. 그래도 통과하지 못하면 체크 대신 `- [!]` 로 표시하고 넘어감. 여섯 번째 시도는 하지 않음 | IT:43 |
| 7 | 모든 task가 `- [x]` 또는 `- [!]` 이면 PHASE 3으로. `- [ ]` 가 남았으면 다음 그룹으로 PHASE 2를 반복 | IT:48, IT:50 |

코딩 기준 (IT:52~111). 문서 안에 적혀 있고 따로 열 파일은 없음 (CW:31)

| 기준 | 항목 수 | 내용 |
| --- | --- | --- |
| coding-style | 5 | 이름 규칙, 포매팅, 뜻이 드러나는 이름, 작은 함수, 들여쓰기 |
| commenting | 3 | 스스로 설명되는 코드, 최소한의 주석, 변경·수정에 대한 주석 금지 |
| conventions | 2 | 프로젝트 구조, 환경 설정 |
| error-handling | 7 | 명확한 오류 메시지, 빨리 실패, 구체적 예외 타입, 자원 정리 등 |
| validation | 9 | 서버 쪽 검증, 빨리 실패, 타입·형식 검증, 입력 정리 등 |
| test-writing | 4 | 동작을 테스트, 명확한 이름, 외부 의존성 mock, 빠른 실행 |

**PHASE 3: 검증** (IT:116)

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | tasks.md의 모든 task가 `- [x]` 인지 확인함 | IT:124 |
| 2 | 체크 안 된 task는 코드에서 구현 증거를 찾아봄. 됐으면 체크하고, 안 됐으면 `- [!]` 로 표시하고 보고서에 적음 | IT:126~131 |
| 3 | 바뀐 코드의 테스트를 한 번 더 돌림: 고친 파일을 다루는 테스트 모듈과 자기가 쓴 테스트. 전체 테스트는 몇 분 안에 끝날 때만 추가로 | IT:135 |
| 4 | 통과, 실패, 오류 수를 세어 실패 목록과 함께 보고서에 넣음. | IT:135, IT:137 |
| 5-1 | 실패하면 수정 때문인지 확인함. 자기가 쓴 테스트면 수정 때문임. 기존 테스트면 수정 없이 한 번 돌려 봄 (`git stash -q && <테스트 명령>; git stash pop -q`) | IT:139 |
| 5-2 | 수정 때문이고 과제가 바꾸라는 동작을 기대하는 테스트가 아니면: PHASE 2로 한 번 돌아가 고치고 PHASE 3을 Step 1부터 다시 함. 한 번만. 남은 실패는 보고서에 적음 | IT:141 |
| 5-3 | 그 밖의 실패는 고치지 않고 보고서에 적기만 함 | IT:142 |
| 6 | `S/verifications/final-verification.md` 에 보고서를 씀 | IT:146 |

보고서 양식 (IT:150~197)

| 부분 | 내용 |
| --- | --- |
| `# Verification Report: [제목]` | 제목 |
| 머리 네 줄 | `**Spec:**` spec 이름, `**Date:**`, `**Verifier:** implementation-verifier`, `**Status:**` |
| `## Executive Summary` | 2~3문장 |
| `## 1. Tasks Verification` | `**Status:**` All Complete 또는 Issues Found. `### Completed Tasks`, `### Incomplete or Issues` (없으면 "None") |
| `## 2. Test Suite Results` | `**Status:**` All Passing, Some Failures, Critical Failures 중 하나 |
| `### Test Summary` | `**Total Tests:**`, `**Passing:**`, `**Failing:**`, `**Errors:**` |
| `### Failed Tests` | 실패한 테스트 목록, 없으면 "None - all tests passing" |
| `### Notes` | 알려진 문제 등 |

머리의 Status를 정하는 기준 (IT:199~202)

| 머리의 Status | 조건 |
| --- | --- |
| `Passed` | Tasks Verification이 `All Complete` 이고 Test Suite Results가 `All Passing` |
| `Passed with Issues` | `- [!]` 로 표시한 task가 있음(`Issues Found`), 또는 이 변경을 위해 쓴 것이 아닌 테스트가 실패함(`Some Failures`) |
| `Failed` | 이 변경을 위해 쓴 테스트가 실패함(`Critical Failures`) |

## 4 전 단계 공통 규칙

### 4.1 답해 줄 사람이 없음

| 규칙 | 출처 |
| --- | --- |
| 메시지를 읽거나 질문에 답하거나 다음 명령을 시작해 주는 사람이 없음. 도구 호출이 없는 답은 세션을 바로 끝냄 | CW:67 |
| 문서가 질문을 하라고 하면 질문을 적고 스스로 답함. 답과 근거를 문서가 말한 자리에 적음. 답을 기다리지 않음 | CW:70 |
| 명령이 끝나면 요약하지 않고 바로 다음 명령 문서를 엶. `finish` 전에는 일반 텍스트 메시지를 보내지 않음 | CW:73 |
| 진행 상황은 파일에 남김. 구현한 것의 기록은 tasks.md의 체크박스임. TaskTracker 도구는 개인 메모로만 쓸 수 있고 tasks.md 체크를 대신하지 않음 | CW:75 |
| 매 턴에 도구 호출을 넣음 | SP:73 |

### 4.2 저장소와 파일

| 규칙 | 출처 |
| --- | --- |
| 저장소를 고치는 것은 implement-tasks PHASE 2뿐임. shape-spec, write-spec, create-tasks는 저장소를 읽고 명령을 돌릴 수 있지만 아무것도 고치지 않음 | CW:81 |
| implement-tasks PHASE 3은 테스트를 돌리고 보고서를 쓸 뿐 코드를 고치지 않음. PHASE 2로 한 번 돌아가는 것이 PHASE 3 시작 뒤의 유일한 코드 수정임 | CW:82 |
| 기존 테스트 줄은 고치거나 지우지 않음 | CW:86 |
| wf에 속한 것은 저장소에 넣지 않음. spec 파일, 메모, 요약, 임시 스크립트는 `S/` 에, 임시 파일은 `S/verify/` 에 둠 | CW:88 |
| 각 파일은 문서가 준 양식대로 쓰고, 명령이 끝난 파일은 손대지 않음. 예외는 tasks.md 하나: implement-tasks가 체크하고 task를 더함 | CW:61 |

### 4.3 시작과 끝

| 규칙 | 출처 |
| --- | --- |
| 저장소를 보기 전에 `/agent-os/overview.md` 를 엶. 그것이 첫 행동임 | IN:4, SP:68 |
| 문서의 "기능", "사용자의 설명"은 과제 문장을 뜻함. 밖에서 받는 입력은 과제 문장뿐이고 나머지는 저장소에서 알아냄 | CW:37 |
| `S/verifications/final-verification.md` 를 쓰면 바로 `finish` 를 부름 | CW:93, SP:74 |

## 5 테스트에 관한 규칙 모음

여러 문서에 흩어져 있는 것을 시점순으로 모음.

| 시점 | 규칙 | 출처 |
| --- | --- | --- |
| 계획 (create-tasks) | 구현 그룹은 테스트 작성(x.1)으로 시작해 테스트 실행으로 끝나게 짬 | CT:128 |
| 계획 | 구현 그룹은 테스트 2~8개. 테스트 검토 그룹은 10개까지 추가 | CT:124, CT:127 |
| 작성 | 테스트는 `S/verify/` 의 스크립트이거나 기존 테스트 모듈에 더한 함수 | CT:129, CW:85 |
| 작성 | 기존 테스트 줄은 고치거나 지우지 않음 | CT:129, CW:86 |
| 구현 중 (PHASE 2) | 자기 테스트와 바뀐 코드의 기존 테스트를 돌림. 전체 테스트는 돌리지 않음 | IT:39, CT:126 |
| 구현 중 | 과제가 바꾸라는 동작을 기대하는 기존 테스트의 실패는 맞는 실패임. 보고서에 예상된 실패로 적음 | IT:40 |
| 구현 중 | 출력을 줄일 때 요약 줄이 보이게 `\| tail` 을 씀 | IT:41 |
| 실패했을 때 (PHASE 2) | 수정이나 자기 테스트를 고치고 다시 돌린 뒤에 체크함. 다섯 번까지. 안 되면 `- [!]` | IT:42, IT:43 |
| 실패했을 때 | 검사를 느슨하게 하거나 지워서 통과시키지 않음 | IT:44 |
| 검증 (PHASE 3) | 바뀐 코드의 테스트와 자기 테스트를 한 번 더 돌림. 전체 테스트는 몇 분 안에 끝날 때만 | IT:135 |
| 검증에서 실패했을 때 | 기존 테스트는 수정 없이 돌려 원인을 확인함. 수정 때문이면 PHASE 2로 한 번만 돌아감 | IT:139, IT:141 |
| 보고 | 통과·실패·오류 수와 실패 목록을 보고서에 적음. 머리의 Status는 두 절의 Status에서 정해짐 | IT:137, IT:199 |

## 6 숫자로 정해진 것

| 대상 | 값 | 출처 |
| --- | --- | --- |
| shape-spec의 질문 | 4~8개 | SS:89 |
| spec.md의 Goal | 1~2문장 | WS:59 |
| spec.md의 요구사항 | 10개까지, 각 글머리 8개까지 | WS:66, WS:64 |
| spec.md의 기존 코드 | 5개까지, 각 글머리 5개까지 | WS:73, WS:71 |
| spec.md의 Out of Scope | 10개까지 | WS:76 |
| 구현 그룹의 테스트 | 2~8개 | CT:124 |
| 테스트 검토 그룹이 더하는 테스트 | 10개까지 | CT:127 |
| 실패한 테스트를 고치는 시도 | 5번까지 | IT:43 |
| PHASE 3에서 PHASE 2로 돌아가기 | 1번 | IT:141 |
| 보고서의 Executive Summary | 2~3문장 | IT:162 |
