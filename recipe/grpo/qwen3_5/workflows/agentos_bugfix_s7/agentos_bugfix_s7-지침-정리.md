# agentos_bugfix_s7 지침 정리

Agentic Intelligence Lab  
2 12월, 2026

- 대상: `recipe/grpo/qwen3_5/workflows/agentos_bugfix_s7/` 의 지침 문서 (커밋 996fffa8)
- 출처 표기: `문서:줄`. 문서 약어는 IN instruction.md, SP system-prompt.j2, CW overview.md, CT create-tasks.md, IT implement-tasks.md
- 문서 원문은 영어임. 여기서는 내용만 옮김
- agentos_bugfix에서 shape-spec, write-spec을 빼고, tasks.md에 코드 변경을 적지 않게 한 wf임. 문서는 `../agentos_bugfix_variants/build.py` 가 agentos_bugfix의 문서에서 만듦 (변형 이름 `agentos_bugfix_s7noplan`)

## 1 문서 구성

| 약어 | 파일 | 줄 수 | 역할 | 에이전트가 받는 방식 |
| --- | --- | --- | --- | --- |
| SP | `system-prompt.j2` | 199 | openhands-sdk의 system prompt. 절차 구역(60~91행)의 기본 5단계(61~74행)는 그대로 두고 그 아래(76~90행)에 이 wf의 안내를 붙임 | system prompt |
| IN | `instruction.md` | 7 | 두 명령을 순서대로 하라, 먼저 overview.md를 열라 | 과제 문장에 붙음 |
| CW | `docs/overview.md` | 84 | 진입 문서. 두 명령의 경로, spec 폴더, 전 단계 공통 규칙, 끝내는 시점 | `/agent-os/overview.md` |
| CT | `docs/commands/create-tasks/create-tasks.md` | 142 | stage 1 | `/agent-os/commands/…` |
| IT | `docs/commands/implement-tasks/implement-tasks.md` | 198 | stage 2. 코딩 규칙 6개가 안에 적혀 있음 | 〃 |

## 2 전체 흐름

overview.md → create-tasks(spec 폴더 생성, 변경 파악, tasks.md 작성) → implement-tasks(코드 수정 → 검증 → 보고서) → `finish`

- 각 명령은 한 번씩, 이 순서로 함. 명령 문서는 그 명령에 이르렀을 때 열고, 기억이 아니라 문서를 보고 수행함 (CW:12, CW:23)
- create-tasks의 끝이 implement-tasks를 가리키고 implement-tasks는 보고서로 끝남. 반복은 없음. 예외는 하나: implement-tasks PHASE 3에서 수정 때문에 테스트가 실패하면 PHASE 2로 한 번 돌아감 (CW:23)
- tasks.md는 어떤 동작이 성립해야 하는지와 어떤 테스트가 그것을 보여주는지만 적음. 코드 변경(파일, 함수, 조건, 값)은 적지 않고 implement-tasks PHASE 2에서 코드를 열어 놓고 정함 (CW:15, CW:19)

### 2.1 산출물

경로: `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`. create-tasks가 한 번 만들고 implement-tasks도 여기서 작업함 (CW:40). 아래에서 `S` 로 표기.

| 경로 | 쓰는 단계 | 내용 |
| --- | --- | --- |
| `S/tasks.md` | create-tasks | task 목록. implement-tasks가 체크하고 task를 더할 수 있음 |
| `S/verify/` | implement-tasks | 스크립트로 쓴 테스트, 임시 파일. 만드는 명령이 없어 처음 필요할 때 직접 만듦 (CW:53) |
| `S/verifications/final-verification.md` | implement-tasks PHASE 3 | 최종 검증 보고서. `verifications/` 폴더는 create-tasks PHASE 1이 만듦 |

## 3 단계별 지침

### 3.1 create-tasks

**PHASE 1: 폴더 만들기와 변경 파악** (CT:7)

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | kebab-case 이름을 정해 `/tmp/agent-os/specs/<오늘 날짜>-<이름>/verifications` 생성 | CT:9, CT:22 |
| 2 | 과제 문장을 다시 읽고 저장소에서 해당 코드를 살펴봄. 무엇을 어디서 바꿔야 하는지 알 때까지 | CT:27 |

**PHASE 2: task 목록 작성** (CT:29)

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | 과제 문장과 PHASE 1에서 살펴본 코드를 분석함 | CT:46 |
| 2 | `S/tasks.md` 를 씀. 예시 양식의 내용을 이 변경에 맞게 바꿈 | CT:52, CT:54 |
| 3 | tasks.md를 쓰면 implement-tasks.md를 열고 이어서 함 | CT:142 |

tasks.md 양식 (CT:56~117)

| 부분 | 내용 |
| --- | --- |
| `# Task Breakdown: [이름]` | 제목 |
| `## Overview` | `Total Tasks: [수]` |
| `## Task List` | 영역 제목(`###`) 아래 `#### Task Group N: [이름]` |
| Task Group | `**Dependencies:**`, 체크박스 task(`- [ ] N.0 …`)와 하위 task(`- [ ] N.M …`), `**Acceptance Criteria:**` |
| 구현 그룹의 하위 task | x.1 테스트 2~8개 작성 → 수정(`Change the code so that [바꿀 동작] holds`. 파일 경로 없음) → 마지막에 그 테스트와 바뀐 코드의 기존 테스트 실행 |
| 테스트 검토 그룹 | 앞 그룹의 테스트 검토 → 빈 곳 분석 → 테스트 10개까지 추가 → 이 변경의 테스트만 실행 |
| `## Execution Order` | 그룹을 구현할 순서 |

- 그룹 구성, 순서, 하위 task 수는 바꿀 수 있음. 세 절(`## Overview` 와 `Total Tasks:` 줄, `## Task List`, `## Execution Order`)은 반드시 둠 (CT:119, CT:124)

제약 (CT:126~138)

| 제약 | 출처 |
| --- | --- |
| task는 구체적이고 확인할 수 있게 씀 | CT:128 |
| task에 코드 변경을 적지 않음. task는 어떤 동작이 성립해야 하는지와 어떤 테스트가 보여주는지를 말함. 바꿀 파일, 함수, 조건, 값은 코드로도 말로도 적지 않음. 코드 변경은 implement-tasks PHASE 2에서 정함 | CT:129 |
| 관련된 task끼리 묶음 | CT:130 |
| 구현 그룹은 테스트를 2~8개만 씀. 핵심 동작만 다룸 | CT:132, CT:133 |
| 테스트 확인은 새로 쓴 테스트와 바뀐 코드의 기존 테스트만 돌림. 전체 테스트는 아님 | CT:134 |
| 테스트 검토 그룹은 필요할 때만 10개까지 더함 | CT:135 |
| 그룹은 테스트 작성(x.1)으로 시작해 테스트 실행으로 끝남 | CT:136 |
| 테스트는 `S/verify/` 아래의 스크립트이거나, 바뀐 코드를 다루는 기존 테스트 모듈에 더한 함수임. 기존 테스트 줄은 고치거나 지우지 않음 | CT:137 |
| 그룹마다 Acceptance Criteria를 넣음 | CT:138 |

### 3.2 implement-tasks

**PHASE 1: 구현할 그룹 정하기** (IT:11)

- 지시가 따로 없으면 tasks.md의 모든 그룹을 순서대로 구현함. 첫 그룹부터 PHASE 2를 함 (IT:19)

**PHASE 2: 구현** (IT:21). 그룹 하나에 한 번씩 반복함. 코드 변경을 여기서 정함

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | 현 group의 task만 구현. task에 없는 필요한 작업(task가 놓친 동작이나 경우)을 찾으면 tasks.md에 먼저 더한 뒤 구현함. 줄 추가만 하고, 있던 task는 고치거나 지우지 않음| IT:25 |
| 2 | 과제 문장, tasks.md의 현재 그룹, 저장소의 패턴을 분석하고 그룹을 구현함 | IT:29~31 |
| 3 | 구현한 task를 tasks.md에서 `- [x]` 로 체크함 | IT:32 |
| 4 | 자기가 쓴 테스트와 바뀐 코드의 기존 테스트를 돌려 통과시킴 | IT:39 |
| 5 | 테스트가 코드 수정 또는 자기 테스트가 오류로 실패하면 수정이나 그 테스트를 고치고 다시 돌린 뒤에 그룹의 마지막 하위 task를 체크함 | IT:40 |
| 6 | 시도는 다섯 번까지. 그래도 통과하지 못하면 체크 대신 `- [!]` 로 표시하고 넘어감. 여섯 번째 시도는 하지 않음 | IT:40 |
| 7 | 모든 task가 `- [x]` 또는 `- [!]` 이면 PHASE 3으로. `- [ ]` 가 남았으면 다음 그룹으로 PHASE 2를 반복 | IT:44, IT:46 |

코딩 기준 (IT:48~110). 문서 안에 적혀 있고 따로 열 파일은 없음 (CW:27)

| 기준 | 항목 수 | 내용 |
| --- | --- | --- |
| coding-style | 5 | 이름 규칙, 포매팅, 뜻이 드러나는 이름, 작은 함수, 들여쓰기 |
| commenting | 3 | 스스로 설명되는 코드, 최소한의 주석, 변경·수정에 대한 주석 금지 |
| conventions | 2 | 프로젝트 구조, 환경 설정 |
| error-handling | 7 | 명확한 오류 메시지, 빨리 실패, 구체적 예외 타입, 자원 정리 등 |
| validation | 9 | 서버 쪽 검증, 빨리 실패, 타입·형식 검증, 입력 정리 등 |
| test-writing | 4 | 동작을 테스트, 명확한 이름, 외부 의존성 mock, 빠른 실행 |

**PHASE 3: 검증** (IT:112)

| 순서 | 할 일 | 출처 |
| --- | --- | --- |
| 1 | tasks.md의 모든 task가 `- [x]` 인지 확인함 | IT:120 |
| 2 | 체크 안 된 task는 코드에서 구현 증거를 찾아봄. 됐으면 체크하고, 안 됐으면 `- [!]` 로 표시하고 보고서에 적음 | IT:122~127 |
| 3 | 바뀐 코드의 테스트를 한 번 더 돌림: 고친 파일을 다루는 테스트 모듈과 자기가 쓴 테스트. 전체 테스트는 몇 분 안에 끝날 때만 추가로 | IT:131 |
| 4 | 통과, 실패, 오류 수를 세어 실패 목록과 함께 보고서에 넣음. | IT:131, IT:133 |
| 5-1 | 실패하면 수정 때문인지 확인함. 자기가 쓴 테스트면 수정 때문임. 기존 테스트면 수정 없이 한 번 돌려 봄 (`git stash -q && <테스트 명령>; git stash pop -q`) | IT:135 |
| 5-2 | 수정 때문이고 과제가 바꾸라는 동작을 기대하는 테스트가 아니면: PHASE 2로 한 번 돌아가 고치고 PHASE 3을 Step 1부터 다시 함. 한 번만. 남은 실패는 보고서에 적음 | IT:137 |
| 5-3 | 그 밖의 실패는 고치지 않고 보고서에 적기만 함 | IT:138 |
| 6 | `S/verifications/final-verification.md` 에 보고서를 씀 | IT:142 |

보고서 양식 (IT:146~193)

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

머리의 Status를 정하는 기준 (IT:195~198)

| 머리의 Status | 조건 |
| --- | --- |
| `Passed` | Tasks Verification이 `All Complete` 이고 Test Suite Results가 `All Passing` |
| `Passed with Issues` | `- [!]` 로 표시한 task가 있음(`Issues Found`), 또는 이 변경을 위해 쓴 것이 아닌 테스트가 실패함(`Some Failures`) |
| `Failed` | 이 변경을 위해 쓴 테스트가 실패함(`Critical Failures`) |

## 4 전 단계 공통 규칙

### 4.1 답해 줄 사람이 없음

| 규칙 | 출처 |
| --- | --- |
| 메시지를 읽거나 질문에 답하거나 다음 명령을 시작해 주는 사람이 없음. 도구 호출이 없는 답은 세션을 바로 끝냄 | CW:59 |
| 답을 기다리지 않음. 과제 문장이 정하지 않은 것은 저장소를 보고 스스로 정함 | CW:62 |
| create-tasks가 끝나면 요약하지 않고 바로 implement-tasks 문서를 엶. `finish` 전에는 일반 텍스트 메시지를 보내지 않음 | CW:63 |
| 진행 상황은 파일에 남김. 구현한 것의 기록은 tasks.md의 체크박스임. TaskTracker 도구는 개인 메모로만 쓸 수 있고 tasks.md 체크를 대신하지 않음 | CW:65 |
| 매 턴에 도구 호출을 넣음 | SP:88 |

### 4.2 저장소와 파일

| 규칙 | 출처 |
| --- | --- |
| 저장소를 고치는 것은 implement-tasks PHASE 2뿐임. create-tasks는 저장소를 읽고 명령을 돌릴 수 있지만 아무것도 고치지 않음 | CW:71 |
| implement-tasks PHASE 3은 테스트를 돌리고 보고서를 쓸 뿐 코드를 고치지 않음. PHASE 2로 한 번 돌아가는 것이 PHASE 3 시작 뒤의 유일한 코드 수정임 | CW:72 |
| 기존 테스트 줄은 고치거나 지우지 않음 | CW:76 |
| wf에 속한 것은 저장소에 넣지 않음. spec 파일, 메모, 요약, 임시 스크립트는 `S/` 에, 임시 파일은 `S/verify/` 에 둠 | CW:78 |
| 각 파일은 문서가 준 양식대로 씀. implement-tasks는 tasks.md를 체크하고, task가 다루지 않는 작업이 필요하면 task를 더함 | CW:53 |

### 4.3 시작과 끝

| 규칙 | 출처 |
| --- | --- |
| 저장소를 보기 전에 `/agent-os/overview.md` 를 엶. 그것이 첫 행동임 | IN:4, SP:83 |
| system prompt의 기본 절차 5단계(탐색, 분석, 테스트, 구현, 검증)를 Agent OS의 task 목록을 써서 수행함 | SP:61, SP:76 |
| 문서의 "기능", "spec"은 과제 문장과 그것이 요구하는 변경을 뜻함. 밖에서 받는 입력은 과제 문장뿐이고 나머지는 저장소에서 알아냄 | CW:33 |
| `S/verifications/final-verification.md` 를 쓰면 바로 `finish` 를 부름 | CW:83, SP:89 |

## 5 테스트에 관한 규칙 모음

여러 문서에 흩어져 있는 것을 시점순으로 모음.

| 시점 | 규칙 | 출처 |
| --- | --- | --- |
| 계획 (create-tasks) | 구현 그룹은 테스트 작성(x.1)으로 시작해 테스트 실행으로 끝나게 짬 | CT:136 |
| 계획 | 구현 그룹은 테스트 2~8개. 테스트 검토 그룹은 10개까지 추가 | CT:132, CT:135 |
| 작성 | 테스트는 `S/verify/` 의 스크립트이거나 기존 테스트 모듈에 더한 함수 | CT:137, CW:75 |
| 작성 | 기존 테스트 줄은 고치거나 지우지 않음 | CT:137, CW:76 |
| 구현 중 (PHASE 2) | 자기 테스트와 바뀐 코드의 기존 테스트를 돌림. 전체 테스트는 돌리지 않음 | IT:39, CT:134 |
| 구현 중 | 과제가 바꾸라는 동작을 기대하는 기존 테스트의 실패는 맞는 실패임. 보고서에 예상된 실패로 적음 | IT:39 |
| 구현 중 | 출력을 줄일 때 요약 줄이 보이게 `\| tail` 을 씀 | IT:39 |
| 실패했을 때 (PHASE 2) | 수정이나 자기 테스트를 고치고 다시 돌린 뒤에 체크함. 다섯 번까지. 안 되면 `- [!]` | IT:40 |
| 실패했을 때 | 검사를 느슨하게 하거나 지워서 통과시키지 않음 | IT:40 |
| 검증 (PHASE 3) | 바뀐 코드의 테스트와 자기 테스트를 한 번 더 돌림. 전체 테스트는 몇 분 안에 끝날 때만 | IT:131 |
| 검증에서 실패했을 때 | 기존 테스트는 수정 없이 돌려 원인을 확인함. 수정 때문이면 PHASE 2로 한 번만 돌아감 | IT:135, IT:137 |
| 보고 | 통과·실패·오류 수와 실패 목록을 보고서에 적음. 머리의 Status는 두 절의 Status에서 정해짐 | IT:133, IT:195 |

- implement-tasks.md의 PHASE 2 테스트 규칙은 불릿 2개(39행, 40행)에 들어 있음. agentos_bugfix는 12-02에 이를 6개로 나누고 32행에 한 문장을 더했는데, 이 wf의 문서에는 넣지 않음

## 6 숫자로 정해진 것

| 대상 | 값 | 출처 |
| --- | --- | --- |
| 구현 그룹의 테스트 | 2~8개 | CT:132 |
| 테스트 검토 그룹이 더하는 테스트 | 10개까지 | CT:135 |
| 실패한 테스트를 고치는 시도 | 5번까지 | IT:40 |
| PHASE 3에서 PHASE 2로 돌아가기 | 1번 | IT:137 |
| 보고서의 Executive Summary | 2~3문장 | IT:158 |
