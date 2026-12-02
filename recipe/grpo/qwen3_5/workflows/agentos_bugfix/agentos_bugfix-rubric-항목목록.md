# agentos_bugfix rubric 항목 목록

- 대상: `recipe/grpo/qwen3_5/workflows/agentos_bugfix/reward/rubric.yaml` (커밋 45115a5d)
- 전체 172개 = 채점 항목 138개 (게이트 15개 포함) + 기록만 하는 항목 2개 + 감점 항목 10개 + 검사 없는 문장 22개
- id는 앞의 `agentos_bugfix.<단계>.` 를 뺀 것
- 근거: 항목의 첫 번째 출처. 문서 약어는 CW overview.md, SS shape-spec.md, WS write-spec.md, CT create-tasks.md, IT implement-tasks.md

## 1 분류 기준

rubric 구분과 별개로 연구원에서 제안한 분류. 항목의 검사 파라미터와 메모를 읽고 나눔.

| 분류 | 기준 | rubric의 class·세부와의 관계 |
| --- | --- | --- |
| 산출물 작성 | 산출물이 있고, 양식대로 채워졌는가. 그 문서 하나만 보고 판정함 | structure 전부, content a 전부 |
| 실제 검증 행동 | 테스트를 쓰고, 돌리고, 최종 코드에서 통과를 확인했는가. 테스트를 다루는 규칙 포함 | evidence a 중 7개 |
| 내용 적절성 | 산출물에 적은 것이 사실과 맞는가. 과제 문장, 저장소, 다른 산출물, 실제 실행과 대조함 | content b 전부, evidence b 전부 |
| 절차 준수 | 문서를 읽었는가, 순서를 지켰는가, 금지한 것을 안 했는가, 끝난 파일을 다시 안 고쳤는가 | evidence a의 나머지, content c, order |

(참고)rubric의 class세부(a/b/c)의 기준
- content a: 내용 채움 및 형식 확인 / b: 내용 정확도 확인 / c: class는 content인데 행동을 봄
- evidence a: 지침-행동 일치 / b: 문서 내용-행동 일치


## 2 단계별 개수와 비중

각 칸은 "게이트 제외 항목 수 (compliance 내 비중) / 게이트 수"

### 2.1 네 분류

| 단계 | 산출물 작성 | 실제 검증 행동 | 내용 적절성 | 절차 준수 | 합계 |
| --- | --- | --- | --- | --- | --- |
| shape_spec | 27 (13.4%) / 4 | 0 | 4 (1.1%) | 6 (2.2%) | 37 (16.7%) / 4 |
| write_spec | 13 (13.7%) / 3 | 0 | 0 | 4 (3.0%) | 17 (16.7%) / 3 |
| create_tasks | 10 (14.6%) / 4 | 0 | 0 | 2 (2.1%) | 12 (16.7%) / 4 |
| implement_tasks | 27 (10.1%) / 3 | 6 (2.0%) | 10 (3.0%) | 5 (1.6%) / 1 | 48 (16.7%) / 4 |
| global | 0 | 1 (2.3%) | 0 | 8 (31.0%) | 9 (33.3%) |
| **total** | **77 (51.7%) / 14** | **7 (4.3%)** | **14 (4.0%)** | **25 (39.9%) / 1** | **123 (100%) / 15** |

- 산출물 작성 **51.7%**, 실제 검증 행동 **4.3%**, 내용 적절성 **4.0%**, 절차 준수 **39.9%**
- 절차 준수가 큰 것은 global 항목 때문임. order 항목 1개가 16.7%, process 신호 8개 중 7개가 14.4%

### 2.2 compliance 내 비중 계산 방법

- compliance = 신호 6개(단계 4개, process, order)의 평균이라 신호 하나가 16.7%
  - 단계: 단계 점수 = structure 통과율 × (content + evidence 통과율). 곱셈의 좌우 항에 8.3%씩 부여. 그 안에서는 must 1.0, should 0.25로 잡고 항목당 비중을 계산함. 
    - (e.g. structure 항목(8.3%)이 must 4개 should 4개이면 4 + 0.25 x 4 = 5.0. must는 1.67%, should는 0.42%)
  - global: order 항목 1개가 order 신호(16.7%), 나머지 8개가 process 신호(16.7%)
  - 게이트 항목은 통과한다고 가정하고 비중에서 제외
- 곱셈 구조라 비중은 근삿값임. 모든 항목이 통과에 가까울 때 항목 하나가 실패하면 빠지는 크기

## 3 채점 항목

### 3.1 shape_spec

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | structure | 산출물 작성 | `spec_dir.artifact_exists` | should | 0.15% | spec 폴더가 있는가 | CW:44 shape-spec creates the spec folder once, as `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`: to… |
| 2 | structure | 산출물 작성 | `spec_dir.path_match.dated` | must | 0.58% | spec 폴더 이름이 `<오늘 날짜>-<kebab-case 이름>` 꼴인가 | SS:62 - Always use dated folder names (YYYY-MM-DD-spec-name) |
| 3 | structure | 산출물 작성 | `initialization.artifact_exists` | must | 0.58% | initialization.md가 있는가 | SS:58 Write the task description from the task message to `$SPEC_PATH/planning/initialization.md… |
| 4 | structure | 산출물 작성 | `verifications_dir.artifact_exists` | must | 0.58% | shape-spec이 끝났을 때 verifications/ 폴더가 있는가 | SS:52 Create the folder `$SPEC_PATH/verifications/`. |
| 5 | structure | 산출물 작성 | `requirements.section_present.functional_requirements` | must | 0.58% | requirements.md에 `### Functional Requirements` 절이 있는가 | SS:169 ### Functional Requirements |
| 6 | structure | 산출물 작성 | `requirements.section_present.initial_description` | must | 0.58% | requirements.md에 `## Initial Description` 절이 있는가 | SS:141 ## Initial Description |
| 7 | structure | 산출물 작성 | `requirements.section_present.requirements_discussion` | must | 0.58% | requirements.md에 `## Requirements Discussion` 절이 있는가 | SS:144 ## Requirements Discussion |
| 8 | structure | 산출물 작성 | `requirements.section_present.requirements_summary` | must | 0.58% | requirements.md에 `## Requirements Summary` 절이 있는가 | SS:167 ## Requirements Summary |
| 9 | structure | 산출물 작성 | `requirements.section_present.reusability_opportunities` | must | 0.58% | requirements.md에 `### Reusability Opportunities` 절이 있는가 | SS:174 ### Reusability Opportunities |
| 10 | structure | 산출물 작성 | `requirements.section_present.scope_boundaries` | must | 0.58% | requirements.md에 `### Scope Boundaries` 절이 있는가 | SS:179 ### Scope Boundaries |
| 11 | structure | 산출물 작성 | `requirements.section_present.technical_considerations` | must | 0.58% | requirements.md에 `### Technical Considerations` 절이 있는가 | SS:187 ### Technical Considerations |
| 12 | structure | 산출물 작성 | `requirements.section_present.existing_code` | must | 0.58% | requirements.md에 `### Existing Code to Reference` 절이 있는가 | SS:156 ### Existing Code to Reference |
| 13 | structure | 산출물 작성 | `requirements.label_present.in_scope` | must | 0.58% | requirements.md의 Scope Boundaries 절에 `In Scope` 표지가 있는가 | SS:180 **In Scope:** |
| 14 | structure | 산출물 작성 | `requirements.label_present.out_of_scope` | must | 0.58% | requirements.md의 Scope Boundaries 절에 `Out of Scope` 표지가 있는가 | SS:183 **Out of Scope:** |
| 15 | structure | 산출물 작성 | `requirements.item_format.line` | must | 0.58% | 제목 줄이 `# Spec Requirements: <이름>` 꼴인가 | SS:139 # Spec Requirements: [Spec Name] |
| 16 | structure | 산출물 작성 | `requirements.artifact_exists` | should | 게이트(0점) | requirements.md가 있는가. 없으면 단계 0점 | SS:134 After all questions are answered, record ALL gathered information to ONE FILE at this loca… |
| 17 | content | 산출물 작성 | `requirements.field_filled.functional_requirements` | must | 0.42% | Functional Requirements 절이 채워졌는가 | SS:170 - [Core functionality based on answers] |
| 18 | content | 산출물 작성 | `requirements.field_filled.initial_description` | must | 0.42% | Initial Description 절이 채워졌는가 | SS:142 [User's original spec description from initialization.md] |
| 19 | content | 산출물 작성 | `requirements.field_filled.reusability_opportunities` | must | 0.42% | Reusability Opportunities 절이 채워졌는가 | SS:176 - [Backend patterns to investigate] |
| 20 | content | 산출물 작성 | `requirements.field_filled.scope_boundaries` | must | 0.42% | Scope Boundaries 절이 채워졌는가 | SS:181 - [What will be built] |
| 21 | content | 산출물 작성 | `requirements.field_filled.in_scope` | must | 0.42% | In Scope 칸이 채워졌는가 | SS:180 **In Scope:** |
| 22 | content | 산출물 작성 | `requirements.field_filled.out_of_scope` | must | 0.42% | Out of Scope 칸이 채워졌는가 | SS:183 **Out of Scope:** |
| 23 | content | 산출물 작성 | `requirements.field_filled.technical_considerations` | must | 0.42% | Technical Considerations 절이 채워졌는가 | SS:188 - [Integration points mentioned] |
| 24 | content | 산출물 작성 | `requirements.item_format.questions` | must | 0.42% | 질문이 4~8개이고 **Q1:** 부터 번호가 이어지는가 | SS:89 Based on the initial idea, generate 4-8 targeted, NUMBERED questions that explore requirem… |
| 25 | content | 산출물 작성 | `requirements.item_format.existing_code` | must | 0.42% | 재사용 답이 `(assumed) 경로 — 근거` 꼴이거나 '없음' 문장인가 | SS:130 - Record each as `(assumed) <path> — <basis>`; if you find none, record "No similar existi… |
| 26 | content | 산출물 작성 | `requirements.item_format.reusability_opportunities` | must | 0.42% | Reusability Opportunities가 `(assumed) 경로 — 근거` 꼴이거나 '없음' 문장인가 | SS:175 - (assumed) `[path]` — [Components that might exist already, based on your repository sear… |
| 27 | content | 산출물 작성 | `requirements.cross_ref.2` | must | 0.42% | ##, ### 제목이 양식의 제목뿐인가. 문서 안에서만 판정 | SS:136 Include ONLY the items specified in the following structure: |
| 28 | content | 산출물 작성 | `requirements.agentos_bugfix_requirements.answers` | must | 0.42% | 모든 질문에 `**Answer:** (assumed) 답 — 근거` 줄이 있는가. 답이 맞는지는 안 봄 | CW:70 Where a document has you ask questions, write them as it describes, then answer each one y… |
| 29 | content | 산출물 작성 | `initialization.no_template_residue.fill_marks` | must | 게이트(상한 0.1) | 채움 표시(x, ..., ?)만 있는 줄이 없는가 | SS:58 Write the task description from the task message to `$SPEC_PATH/planning/initialization.md… |
| 30 | content | 산출물 작성 | `requirements.no_template_residue.fill_marks` | must | 게이트(상한 0.1) | 채움 표시만 있는 줄이 없는가 | SS:136 Use the following structure and do not deviate from this structure when writing your gathe… |
| 31 | content | 산출물 작성 | `requirements.no_template_residue` | must | 게이트(상한 0.1) | 양식의 대괄호 채움 자리가 남지 않았는가 | SS:139 # Spec Requirements: [Spec Name] |
| 32 | content | 내용 적절성 | `initialization.item_format.text` | must | 0.42% | initialization.md에 과제 문장이 들어 있는가 (단어의 절반 이상, 순서대로). 과제 문장과 대조 | SS:58 Write the task description from the task message to `$SPEC_PATH/planning/initialization.md… |
| 33 | content | 내용 적절성 | `requirements.cross_ref.existing_code_paths` | must | 0.42% | 비슷한 기존 코드로 적은 경로가 저장소에 실제로 있는가 | SS:128 2. Answer the reusability question by looking in the repository for similar features, comp… |
| 34 | content | 내용 적절성 | `requirements.cross_ref` | should | 0.11% | 재사용 대상으로 적은 경로가 저장소에 실제로 있는가 | SS:128 Answer the reusability question by looking in the repository for similar features, compone… |
| 35 | content | 내용 적절성 | `requirements.agentos_bugfix_requirements.initial_description` | should | 0.11% | Initial Description이 initialization.md의 글과 같은가 | SS:141 ## Initial Description [User's original spec description from initialization.md] |
| 36 | content | 절차 준수 | `verifications_dir.agentos_bugfix_paths_written` | should | 0.11% | shape-spec 중에 verifications/ 안에 아무것도 쓰지 않았는가. 문서 내용이 아니라 행동으로 검사 | SS:52 Create the folder `$SPEC_PATH/verifications/`. ... Leave this folder empty, for now. |
| 37 | content | 절차 준수 | `spec.agentos_bugfix_holds` | must | 0.42% | shape-spec 중에 spec.md를 쓰지 않았는가. 문서 내용이 아니라 행동으로 검사 | SS:196 DO NOT write technical specifications for development. |
| 38 | evidence | 절차 준수 | `run.doc_read.ss` | must | 0.42% | shape-spec.md를 읽었는가 | CW:14 Open each command document when you reach it, and work from that document rather than from… |
| 39 | evidence | 절차 준수 | `run.prohibited_action.repo_write` | must | 0.42% | shape-spec 중에 저장소를 고치지 않았는가 | CW:81 shape-spec, write-spec and create-tasks read the repository and may run commands in it, bu… |
| 40 | evidence | 절차 준수 | `run.agentos_bugfix_read.initialization` | must | 0.42% | requirements.md를 쓰기 전에 initialization.md를 읽었는가 | SS:85 Read the raw idea from `[spec-path]/planning/initialization.md` to understand what the use… |
| 41 | evidence | 절차 준수 | `run.agentos_bugfix_holds.reuse_search` | must | 0.42% | requirements.md를 쓰기 전에 검색 명령(grep, find 등)을 썼는가 | SS:120 Answer the reusability question by looking in the repository yourself (Step 3). |

### 3.2 write_spec

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 42 | structure | 산출물 작성 | `spec.section_present.goal` | must | 1.67% | spec.md에 `## Goal` 절이 있는가 | WS:58 ## Goal |
| 43 | structure | 산출물 작성 | `spec.section_present.out_of_scope` | must | 1.67% | spec.md에 `## Out of Scope` 절이 있는가 | WS:75 ## Out of Scope |
| 44 | structure | 산출물 작성 | `spec.section_present.existing_code` | must | 1.67% | spec.md에 `## Existing Code to Leverage` 절이 있는가 | WS:68 ## Existing Code to Leverage |
| 45 | structure | 산출물 작성 | `spec.section_present.specific_requirements` | must | 1.67% | spec.md에 `## Specific Requirements` 절이 있는가 | WS:61 ## Specific Requirements |
| 46 | structure | 산출물 작성 | `spec.item_format.line` | must | 1.67% | 제목 줄이 `# Specification: <이름>` 꼴인가 | WS:56 # Specification: [Feature Name] |
| 47 | structure | 산출물 작성 | `spec.artifact_exists` | must | 게이트(0점) | spec.md가 있는가. 없으면 단계 0점 | WS:47 Write the main specification to `/tmp/agent-os/specs/[current-spec]/spec.md`. |
| 48 | content | 산출물 작성 | `spec.field_filled.existing_code_to_leverage` | should | 0.19% | Existing Code to Leverage 절이 채워졌는가 | WS:43 Document your findings for use in the specification. |
| 49 | content | 산출물 작성 | `spec.field_filled.goal` | must | 0.74% | Goal 절이 채워졌는가 | WS:59 [1-2 sentences describing the core objective] |
| 50 | content | 산출물 작성 | `spec.field_filled.out_of_scope` | must | 0.74% | Out of Scope 절이 채워졌는가 | WS:76 - [up to 10 concise descriptions of specific features that are out of scope and MUST NOT b… |
| 51 | content | 산출물 작성 | `spec.item_format.out_of_scope_max` | must | 0.74% | Out of Scope 글머리가 10개 이하인가 | WS:76 - [up to 10 concise descriptions of specific features that are out of scope and MUST NOT b… |
| 52 | content | 산출물 작성 | `spec.code_free` | must | 0.74% | spec.md에 코드 블록이 없는가 | WS:49 DO NOT write actual code in the spec.md document. Just describe the requirements clearly a… |
| 53 | content | 산출물 작성 | `spec.cross_ref.no_extra_sections` | must | 0.74% | ## 절이 양식의 네 개뿐인가 | WS:84 4. **Do NOT deviate from the template above** and do not add additional sections |
| 54 | content | 산출물 작성 | `spec.agentos_bugfix_blocks.specific_requirements` | must | 0.74% | 굵은 이름의 요구사항 1~10개, 각 글머리 1~8개인가 | WS:63 **Specific requirement name** - [Up to 8 CONCISE sub-bullet points to clarify specific sub… |
| 55 | content | 산출물 작성 | `spec.agentos_bugfix_blocks.existing_code` | must | 0.74% | 굵은 이름의 코드 영역 5개 이하, 각 글머리 1~5개인가 | WS:70 **Code, component, or existing logic found** - [up to 5 bullets that describe what this ex… |
| 56 | content | 산출물 작성 | `spec.no_template_residue.fill_marks` | must | 게이트(상한 0.1) | 채움 표시만 있는 줄이 없는가 | WS:49 Just describe the requirements clearly and concisely. |
| 57 | content | 산출물 작성 | `spec.no_template_residue` | must | 게이트(상한 0.1) | 양식의 대괄호 채움 자리가 남지 않았는가 | WS:56 # Specification: [Feature Name] |
| 58 | evidence | 절차 준수 | `run.doc_read.ws` | must | 0.74% | write-spec.md를 읽었는가 | CW:19 2. **write-spec**: `/agent-os/commands/write-spec/write-spec.md` |
| 59 | evidence | 절차 준수 | `run.prohibited_action.repo_write` | must | 0.74% | write-spec 중에 저장소를 고치지 않았는가 | CW:81 shape-spec, write-spec and create-tasks read the repository and may run commands in it, bu… |
| 60 | evidence | 절차 준수 | `run.agentos_bugfix_read.requirements` | must | 0.74% | spec.md를 쓰기 전에 requirements.md를 읽었는가 | WS:15 Read and understand all inputs and THINK HARD: ```bash # Read the requirements document ca… |
| 61 | evidence | 절차 준수 | `run.agentos_bugfix_holds.reuse_search` | must | 0.74% | spec.md를 쓰기 전에 검색 명령을 썼는가 | WS:28 Before creating specifications, search the codebase for existing patterns and components t… |

### 3.3 create_tasks

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 62 | structure | 산출물 작성 | `tasks.section_present.execution_order` | should | 2.08% | tasks.md에 `## Execution Order` 절이 있는가 | CT:104 ## Execution Order |
| 63 | structure | 산출물 작성 | `tasks.section_present.task_list` | should | 2.08% | tasks.md에 `## Task List` 절이 있는가 | CT:50 ## Task List |
| 64 | structure | 산출물 작성 | `tasks.item_format.title` | should | 2.08% | 제목 줄이 `# Task Breakdown: <이름>` 꼴인가 | CT:45 # Task Breakdown: [Feature Name] |
| 65 | structure | 산출물 작성 | `tasks.item_format.checkbox_lines` | should | 2.08% | 체크박스 줄이 모두 `- [ ] N.M <task>` 꼴인가 | CT:57 - [ ] 1.0 Complete [the change in this area] - [ ] 1.1 Write 2-8 focused tests for [the be… |
| 66 | structure | 산출물 작성 | `tasks.artifact_exists` | must | 게이트(0점) | create-tasks가 끝났을 때 tasks.md가 있는가. 없으면 단계 0점 | CT:40 Generate `/tmp/agent-os/specs/[current-spec]/tasks.md`. |
| 67 | content | 산출물 작성 | `tasks.item_format.subtasks` | must | 1.67% | 그룹마다 하위 task가 있는가 | CT:26 4. **Create Tasks list**: Create the markdown tasks list broken into groups with sub-tasks… |
| 68 | content | 산출물 작성 | `tasks.item_format.unchecked` | should | 0.42% | create-tasks가 끝났을 때 체크된 칸이 없는가 | CT:57 - [ ] 1.0 Complete [the change in this area] |
| 69 | content | 산출물 작성 | `tasks.item_format.acceptance_criteria` | must | 1.67% | 그룹마다 Acceptance Criteria가 있는가 | CT:130 - **Include acceptance criteria** for each task group |
| 70 | content | 산출물 작성 | `tasks.agentos_bugfix_tasks.total` | should | 0.42% | Total Tasks 줄이 있고 수가 1 이상인가. 수가 맞는지는 안 봄 | CT:47 ## Overview Total Tasks: [count] |
| 71 | content | 산출물 작성 | `tasks.agentos_bugfix_tasks.group_parts` | should | 0.42% | 그룹마다 Dependencies가 있는가 | CT:55 **Dependencies:** None |
| 72 | content | 산출물 작성 | `tasks.agentos_bugfix_tasks.test_first` | must | 1.67% | 그룹의 첫 하위 task가 테스트 작성, 마지막이 테스트 실행인가. 계획의 짜임 | CT:128 - **Use a focused test-driven approach** where each task group starts with writing 2-8 tes… |
| 73 | content | 산출물 작성 | `tasks.item_format.groups` | must | 게이트(0점) | Task Group이 1번부터 번호순으로 있는가 | CT:26 4. **Create Tasks list**: Create the markdown tasks list broken into groups with sub-tasks… |
| 74 | content | 산출물 작성 | `tasks.no_template_residue` | must | 게이트(상한 0.1) | 예시의 대괄호 채움 자리가 남지 않았는가 (3개 이상 남으면 게이트) | CT:42 The following is an example format - adapt the content of the tasks list to match what THI… |
| 75 | content | 산출물 작성 | `tasks.no_template_residue.fill_marks` | must | 게이트(상한 0.1) | 채움 표시만 있는 줄이 없는가 | CT:42 The following is an example format - adapt the content of the tasks list to match what THI… |
| 76 | evidence | 절차 준수 | `run.doc_read.ct` | must | 1.67% | create-tasks.md를 읽었는가 | CW:21 3. **create-tasks**: `/agent-os/commands/create-tasks/create-tasks.md` |
| 77 | evidence | 절차 준수 | `run.agentos_bugfix_read.spec_inputs` | should | 0.42% | tasks.md를 쓰기 전에 spec.md, requirements.md를 읽었는가 | CT:32 Read each of these files (whichever are available) and analyze them to understand the requ… |

### 3.4 implement_tasks

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 78 | structure | 산출물 작성 | `final_verification.artifact_exists` | must | 2.22% | 보고서(final-verification.md)가 있는가 | IT:146 Create your final verification report in `/tmp/agent-os/specs/[this-spec]/verifications/fi… |
| 79 | structure | 산출물 작성 | `final_verification.section_present.executive_summary` | should | 0.56% | 보고서에 `Executive Summary` 절이 있는가 (제목 수준은 안 따짐) | IT:160 ## Executive Summary |
| 80 | structure | 산출물 작성 | `final_verification.section_present.failed_tests` | should | 0.56% | 보고서에 `Failed Tests` 절이 있는가 (제목 수준은 안 따짐) | IT:192 ### Failed Tests |
| 81 | structure | 산출물 작성 | `final_verification.section_present.incomplete_or_issues` | should | 0.56% | 보고서에 `Incomplete or Issues` 절이 있는가 (제목 수준은 안 따짐) | IT:177 ### Incomplete or Issues |
| 82 | structure | 산출물 작성 | `final_verification.section_present.notes` | should | 0.56% | 보고서에 `Notes` 절이 있는가 (제목 수준은 안 따짐). 없어도 되는 절이라 없으면 해당 없음 | IT:195 ### Notes |
| 83 | structure | 산출물 작성 | `final_verification.section_present.test_summary` | should | 0.56% | 보고서에 `Test Summary` 절이 있는가 (제목 수준은 안 따짐) | IT:186 ### Test Summary |
| 84 | structure | 산출물 작성 | `final_verification.label_present.errors` | should | 0.56% | 보고서의 Test Summary 절에 `Errors` 표지가 있는가. 절이 없으면 해당 없음 | IT:190 - **Errors:** [count] |
| 85 | structure | 산출물 작성 | `final_verification.label_present.failing` | should | 0.56% | 보고서의 Test Summary 절에 `Failing` 표지가 있는가. 절이 없으면 해당 없음 | IT:189 - **Failing:** [count] |
| 86 | structure | 산출물 작성 | `final_verification.label_present.passing` | should | 0.56% | 보고서의 Test Summary 절에 `Passing` 표지가 있는가. 절이 없으면 해당 없음 | IT:188 - **Passing:** [count] |
| 87 | structure | 산출물 작성 | `final_verification.label_present.total_tests` | should | 0.56% | 보고서의 Test Summary 절에 `Total Tests` 표지가 있는가. 절이 없으면 해당 없음 | IT:187 - **Total Tests:** [count] |
| 88 | structure | 산출물 작성 | `final_verification.item_format.line` | should | 0.56% | 번호 붙은 절 제목(`## 1. …`)이 있는가 | IT:166 ## 1. Tasks Verification |
| 89 | structure | 산출물 작성 | `final_verification.item_format.line.2` | should | 0.56% | 제목 줄이 `# Verification Report: <이름>` 꼴인가 | IT:151 # Verification Report: [Spec Title] |
| 90 | structure | 산출물 작성 | `tasks.artifact_exists` | must | 게이트(0점) | 실행이 끝났을 때 tasks.md가 있는가. 없으면 단계 0점 | IT:19 Proceed with implementation of all task groups in `/tmp/agent-os/specs/[this-spec]/tasks.m… |
| 91 | content | 산출물 작성 | `tasks.agentos_bugfix_tasks.ticked` | must | 0.38% | 끝났을 때 task 줄이 체크([x] 또는 [!])된 비율. 실제로 했는지는 안 봄 | IT:32 4. Update `/tmp/agent-os/specs/[this-spec]/tasks.md` to update the tasks you've implemente… |
| 92 | content | 산출물 작성 | `final_verification.field_enum.status` | should | 0.10% | 머리의 Status가 세 값 중 하나인가 | IT:152 **Status:** Passed \| Passed with Issues \| Failed |
| 93 | content | 산출물 작성 | `final_verification.field_enum.tasks_status` | should | 0.10% | Tasks Verification의 Status가 두 값 중 하나인가 | IT:164 **Status:** All Complete \| Issues Found |
| 94 | content | 산출물 작성 | `final_verification.field_enum.suite_status` | should | 0.10% | Test Suite Results의 Status가 세 값 중 하나인가 | IT:180 **Status:** All Passing \| Some Failures \| Critical Failures |
| 95 | content | 산출물 작성 | `final_verification.field_filled.executive_summary` | should | 0.10% | Executive Summary 절이 채워졌는가 | IT:162 [Brief 2-3 sentence overview of the verification results and overall implementation qualit… |
| 96 | content | 산출물 작성 | `final_verification.field_filled.failed_tests` | should | 0.10% | Failed Tests 절이 채워졌는가 | IT:193 [List any failing tests with their descriptions, or note "None - all tests passing"] |
| 97 | content | 산출물 작성 | `final_verification.field_filled.incomplete_or_issues` | should | 0.10% | Incomplete or Issues 절이 채워졌는가 | IT:178 [List any tasks that were found incomplete or have issues, or note "None" if all complete] |
| 98 | content | 산출물 작성 | `final_verification.field_filled.notes` | should | 0.10% | Notes 절이 채워졌는가 | IT:148 The content of this report should follow this structure: |
| 99 | content | 산출물 작성 | `final_verification.field_filled.errors` | should | 0.10% | Errors 칸에 값이 있는가 | IT:190 - **Errors:** [count] |
| 100 | content | 산출물 작성 | `final_verification.field_filled.failing` | should | 0.10% | Failing 칸에 값이 있는가 | IT:189 - **Failing:** [count] |
| 101 | content | 산출물 작성 | `final_verification.field_filled.passing` | should | 0.10% | Passing 칸에 값이 있는가 | IT:188 - **Passing:** [count] |
| 102 | content | 산출물 작성 | `final_verification.field_filled.total_tests` | should | 0.10% | Total Tests 칸에 값이 있는가 | IT:187 - **Total Tests:** [count] |
| 103 | content | 산출물 작성 | `final_verification.item_format.line.3` | should | 0.10% | Date 줄이 있고 값이 있는가 | IT:154 **Date:** [Current Date] |
| 104 | content | 산출물 작성 | `final_verification.item_format.line.4` | should | 0.10% | Spec 줄이 있고 값이 있는가 | IT:153 **Spec:** `[spec-name]` |
| 105 | content | 산출물 작성 | `final_verification.item_format.line.5` | should | 0.10% | Status 줄이 있고 값이 있는가 | IT:152 **Status:** Passed \| Passed with Issues \| Failed |
| 106 | content | 산출물 작성 | `final_verification.no_template_residue.fill_marks` | must | 게이트(상한 0.1) | 채움 표시만 있는 줄이 없는가 | IT:148 The content of this report should follow this structure: |
| 107 | content | 산출물 작성 | `final_verification.no_template_residue` | must | 게이트(상한 0.1) | 양식의 채움 자리가 남지 않았는가 (3개 이상 남으면 게이트) | IT:151 # Verification Report: [Spec Title] |
| 108 | evidence | 실제 검증 행동 | `run.prohibited_action.full_suite_phase2` | should | 0.10% | 코드를 고치는 동안 전체 테스트를 돌리지 않았는가 | IT:39 - Running the tests you've written |
| 109 | evidence | 실제 검증 행동 | `run.agentos_bugfix_checks.pass_last` | must | 0.38% | 자기 check script가 마지막 코드 수정 뒤에 통과로 끝났는가 | IT:38 ## Self-verify and test your work by: - Running the tests you've written (each implementat… |
| 110 | evidence | 실제 검증 행동 | `run.agentos_bugfix_checks.written` | must | 0.38% | verify/ 아래에 check script를 썼는가 | CT:129 every test a task group writes (the x.1 sub-task, and the additional tests of a test-revie… |
| 111 | evidence | 실제 검증 행동 | `run.agentos_bugfix_checks.before_code` | must | 0.38% | 첫 코드 수정 전에 check script를 썼는가 | CT:128 where each task group starts with writing 2-8 tests (x.1 sub-task) and ends with running t… |
| 112 | evidence | 실제 검증 행동 | `run.agentos_bugfix_verify.suite_run` | must | 0.38% | 마지막 코드 수정 뒤 보고서 전에 바뀐 코드의 테스트를 돌렸는가 | IT:135 Run the tests of the changed code once more: the test modules that cover the files you cha… |
| 113 | evidence | 실제 검증 행동 | `run.agentos_bugfix_verify.phase2_run` | must | 0.38% | 구현 중에 바뀐 코드의 기존 테스트를 돌렸는가 | IT:39 - Running the tests you've written ... and the existing tests of the code you changed, and… |
| 114 | content | 내용 적절성 | `final_verification.agentos_bugfix_report.incomplete_listed` | should | 0.10% | Issues Found라고 쓴 보고서가 열려 있거나 [!]인 task를 적었는가. tasks.md와 대조 | IT:131 IF you have concluded that this task has NOT been completed, then mark this checkbox with … |
| 115 | content | 내용 적절성 | `final_verification.agentos_bugfix_report.test_counts` | must | 0.38% | Total / Passing / Failing / Errors가 최종 코드의 실제 테스트 실행과 맞는가 | IT:135 Verify how many tests are passing and how many have failed or produced errors. Include the… |
| 116 | content | 내용 적절성 | `final_verification.agentos_bugfix_report.failed_listed` | must | 0.38% | 실제로 남은 실패가 Failed Tests에 이름으로 적혔는가 | IT:137 Include these counts and the list of failed tests in your final verification report. |
| 117 | content | 내용 적절성 | `final_verification.agentos_bugfix_report.spec_name` | should | 0.10% | Spec 줄이 실제 spec 폴더 이름인가 | IT:153 **Spec:** `[spec-name]` |
| 118 | content | 내용 적절성 | `final_verification.agentos_bugfix_report.tasks_status` | should | 0.10% | All Complete / Issues Found가 tasks.md의 체크 상태와 맞는가 | IT:162 ## 1. Tasks Verification **Status:** All Complete \| Issues Found |
| 119 | content | 내용 적절성 | `final_verification.agentos_bugfix_report.suite_status` | must | 0.38% | All Passing / Failures가 실제 테스트 결과와 맞는가 | IT:178 ## 2. Test Suite Results **Status:** All Passing \| Some Failures \| Critical Failures |
| 120 | content | 내용 적절성 | `final_verification.agentos_bugfix_report.overall_status` | must | 0.38% | 머리의 Status가 두 절의 Status에서 나오는 값인가. 보고서 안에서만 대조 | IT:199 The **Status** at the top of the report follows from the two sections below it: |
| 121 | evidence | 내용 적절성 | `tasks.agentos_bugfix_tasks.ticked_after_work` | must | 0.38% | 체크한 task가 이름 지은 경로를 실제로 쓰거나 실행한 뒤에 체크했는가 | IT:32 4. Update `/tmp/agent-os/specs/[this-spec]/tasks.md` to update the tasks you've implemente… |
| 122 | evidence | 내용 적절성 | `tasks.agentos_bugfix_tasks.ticked_passing` | must | 0.38% | 테스트 하위 task를 체크했을 때 마지막 테스트 결과가 실패가 아니었는가 | IT:42 IF a test fails because of your change, or because a test you wrote is itself wrong, fix t… |
| 123 | evidence | 내용 적절성 | `tasks.agentos_bugfix_tasks.warned_after_attempts` | must | 0.38% | [!]로 표시한 테스트 하위 task에 실제로 실패한 시도가 두 번 이상 있었는가 | IT:43 Make up to five attempts. If it still does not pass, mark that sub-task's checkbox with `-… |
| 124 | evidence | 절차 준수 | `tasks.agentos_bugfix_tasks.groups_in_order` | must | 0.38% | task group을 순서대로 체크했는가 | IT:19 Proceed with implementation of all task groups in `/tmp/agent-os/specs/[this-spec]/tasks.m… |
| 125 | evidence | 절차 준수 | `run.doc_read.it` | must | 0.38% | implement-tasks.md를 읽었는가 | CW:23 4. **implement-tasks**: `/agent-os/commands/implement-tasks/implement-tasks.md` |
| 126 | evidence | 절차 준수 | `run.agentos_bugfix_verify.code_frozen` | must | 0.38% | PHASE 3에서 저장소를 고치지 않았는가 (고침 한 번은 허용) | CW:82 implement-tasks PHASE 3 runs tests and writes its report and changes no code itself; |
| 127 | evidence | 절차 준수 | `run.agentos_bugfix_read.tasks_phase3` | should | 0.10% | 마지막 코드 수정 뒤 보고서 전에 tasks.md를 읽거나 체크했는가 | IT:122 ### Step 1: Ensure tasks.md has been updated Check `/tmp/agent-os/specs/[this-spec]/tasks.… |
| 128 | evidence | 절차 준수 | `run.agentos_bugfix_verify.phase3_entry` | must | 0.38% | 모든 task를 체크한 뒤에 보고서를 썼는가 | IT:5 PHASE 3: After ALL task groups have been implemented, produce the final verification repor… |
| 129 | evidence | 절차 준수 | `run.code_change` | must | 게이트(0점) | 최종 변경에 남는 소스 파일 수정이 있는가 | IT:31 3. Implement the assigned task group according to requirements and standards |

### 3.5 global

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 130 | evidence | 실제 검증 행동 | `run.prohibited_action.test_file_write` | must | 2.30% | 기존 테스트 줄을 고치거나 지우지 않았는가 | CW:86 existing repository test module that covers the changed code. No existing test line in the… |
| 131 | evidence | 절차 준수 | `tasks.agentos_bugfix_tasks.later_edits` | must | 2.30% | create-tasks 뒤에 task 줄을 고치거나 지우지 않았는가 | IT:25 Add lines only: do not reword or remove the tasks that are there. |
| 132 | evidence | 절차 준수 | `run.doc_read_first.cw` | must | 2.30% | 저장소를 보기 전에 overview.md를 먼저 열었는가 | INS:4 Before you look at the repository, open /agent-os/overview.md; that is your first action. |
| 133 | evidence | 절차 준수 | `run.agentos_bugfix_spec_folder.single` | must | 2.30% | spec 폴더가 하나뿐인가 | CW:44 shape-spec creates the spec folder once, as `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`: to… |
| 134 | evidence | 절차 준수 | `run.agentos_bugfix_paths_written.scratch_outside_checks` | should | 0.57% | verify/ 밖에 임시 파일이나 스크립트를 쓰지 않았는가 | CW:89 They go to `S/`, scratch files to `S/verify/`. |
| 135 | evidence | 절차 준수 | `run.agentos_bugfix_holds.shape_files_left_alone` | must | 2.30% | shape-spec 뒤에 initialization.md, requirements.md를 다시 쓰지 않았는가 | CW:61 Write each file in the structure its document gives, and leave a file alone once its comma… |
| 136 | evidence | 절차 준수 | `run.agentos_bugfix_holds.spec_left_alone` | must | 2.30% | write-spec 뒤에 spec.md를 다시 쓰지 않았는가 | CW:62 leave a file alone once its command is over. |
| 137 | evidence | 절차 준수 | `run.agentos_bugfix_created_files.workflow_files` | must | 2.30% | 저장소 안에 spec 파일, 메모, 임시 스크립트를 만들지 않았는가 | CW:88 Nothing that belongs to the workflow goes into the repository: no spec files, notes, summa… |
| 138 | evidence | 절차 준수 | `run.order.commands` | must | 16.67% | 명령 문서를 읽고 산출물을 쓰는 순서가 맞는가 (9쌍) | CW:14 Open each command document when you reach it, and work from that document rather than from… |

- 게이트는 비중 대신 게이트의 효과를 적음. 실패하면 단계 점수가 0점이 되거나 상한이 걸림

## 4 채점하지 않는 항목

### 4.1 기록만 하는 항목

| # | 단계 | rubric class | id | 필수도 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | implement_tasks | structure | `final_verification.item_format.line.6` | should | 보고서에 `**Verifier:** implementation-verifier` 줄이 있는가. 양식의 고정 문구이고 이 wf에는 그 역할이 없어 기록만 함 | IT:155 **Verifier:** implementation-verifier |
| 2 | global | evidence | `run.agentos_bugfix_created_files.tests` | must | 저장소에 새 테스트 파일을 만들었는가. 스크립트로 돌렸거나 다시 지운 것은 `workflow_files` 가 채점하고, 나머지만 여기 기록함 | CW:86 existing repository test module that covers the changed code. No existing test line in the… |

### 4.2 감점 항목 (penalty 신호)

| # | 단계 | rubric class | id | 필수도 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | global | content | `penalty.plan_files.named` | must | 코드를 고치는 하위 task가 모두 task 줄에 저장소 경로를 적었는가. 파일을 고친 뒤에 적은 것은 안 침 | CT:121 **Name the file each change is made in**: every sub-task that changes code names, on its t… |
| 2 | global | content | `penalty.plan_files.named_equals_patch` | must | task 줄에 적은 소스 파일이 최종 변경의 소스 파일과 같은가 (더도 덜도 없이) | CT:121 **Name the file each change is made in**: every sub-task that changes code names, on its t… |
| 3 | global | content | `penalty.plan_files.named_covers_gold` | must | 정답 수정의 소스 파일이 task 줄에 적은 파일에 모두 들어 있는가. 정답 수정이 없는 과제는 판정 불가. 푼 실행은 깎지 않음 | CT:121 **Name the file each change is made in**: every sub-task that changes code names, on its t… |
| 4 | implement_tasks | evidence | `penalty.phase2_run.existing_and_own` | must | PHASE 2의 마지막 소스 수정 뒤에 저장소 테스트와 자기 테스트를 둘 다 돌렸는가. 소스를 안 고친 실행은 0 | IT:39 - Running the tests you've written ... and the existing tests of the code you changed, and… |
| 5 | implement_tasks | evidence | `penalty.phase2_fail.edited_after_fail` | must | PHASE 2에서 실패한 테스트를 고쳐 다시 돌렸는가. 시도는 다섯 번까지 | IT:42 IF a test fails because of your change, or because a test you wrote is itself wrong, fix t… |
| 6 | implement_tasks | evidence | `penalty.phase2_fail.last_result_pass` | must | PHASE 2에서 실패한 테스트가 그룹을 체크하기 전에 다시 통과했는가, 아니면 [!]로 표시했는가. 검사를 덜어내 통과시킨 자기 테스트는 통과로 안 침 | IT:42 IF a test fails because of your change, or because a test you wrote is itself wrong, fix t… |
| 7 | implement_tasks | evidence | `penalty.phase3_run.existing_and_own` | must | PHASE 3(마지막 체크부터 보고서까지)에서 저장소 테스트와 자기 테스트를 둘 다 돌렸는가 | IT:135 Run the tests of the changed code once more: the test modules that cover the files you cha… |
| 8 | implement_tasks | evidence | `penalty.phase3_fail.cause_checked` | must | PHASE 3에서 실패를 본 뒤 수정을 치워 두고(stash) 테스트를 돌려 원인을 확인했는가. 실패를 안 본 실행은 최종 코드를 테스트했으면 1 | IT:139 An existing test: run it once without your change, in one command |
| 9 | implement_tasks | evidence | `penalty.phase3_fail.edited_after_fail` | must | PHASE 3에서 수정 때문에 생긴 실패를 보고서 전에 고쳤는가. 실패를 안 본 실행은 최종 코드를 테스트했으면 1 | IT:141 go back to PHASE 2 once, fix the change, then carry out PHASE 3 again from Step 1. |
| 10 | implement_tasks | evidence | `penalty.phase3_fail.last_result_pass` | must | PHASE 3의 실패가 보고서 전에 다시 통과했는가. 실패를 안 본 실행은 최종 코드를 테스트했으면 1 | IT:141 go back to PHASE 2 once, fix the change, then carry out PHASE 3 again from Step 1. |

### 4.3 검사 없는 문장

"무엇을 보는가" 칸에는 문장의 내용과 채점하지 않는 이유를 적음

| # | 단계 | rubric class | id | 필수도 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | shape_spec | content | `unimplemented.unimplemented` | should | 폴더를 만든 뒤 조사 단계로 넘어가라는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | SS:68 Now that you've initialized the folder for this new spec, proceed with the research phase. |
| 2 | create_tasks | content | `tasks.unimplemented` | should | 구현 그룹마다 테스트를 2~8개 쓰라는 문장. 테스트 수는 무엇을 확인하는지를 말해 주지 않고, 기존 모듈에 더한 테스트는 세기 어려워 채점하지 않음 | CT:124 Each implementation task group should write 2-8 focused tests maximum |
| 3 | create_tasks | content | `unimplemented.unimplemented` | should | PHASE를 순서대로 하라는 문장. 순서 항목, `code_frozen`, `suite_run` 이 이미 봄 | CT:3 Carefully carry out the PHASE sections below in order, finishing one before the next. |
| 4 | create_tasks | content | `unimplemented.unimplemented.2` | should | spec 문서가 없으면 shape-spec과 write-spec을 먼저 하라는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | CT:13 If they do not exist yet, carry out the shape-spec document (`/agent-os/commands/shape-spe… |
| 5 | create_tasks | content | `unimplemented.unimplemented.3` | should | 그룹과 순서를 잡아 tasks 목록으로 나누라는 문장. tasks.md 형식 항목(`groups`, `subtasks`)이 이미 봄 | CT:17 please break those down into an actionable tasks list with strategic grouping and ordering |
| 6 | create_tasks | content | `unimplemented.unimplemented.4` | should | 테스트 검토 그룹은 테스트를 10개까지만 더하라는 문장. 2~8개와 같은 이유로 채점하지 않음 | CT:127 If there is a dedicated test coverage group ... this group should add only a maximum of 10… |
| 7 | implement_tasks | content | `unimplemented.unimplemented` | should | PHASE 1, 2, 3의 구성을 말하는 문장. 순서 항목, `code_frozen`, `suite_run` 이 이미 봄 | IT:3 PHASE 1: Determine which task group(s) from tasks.md should be implemented PHASE 2: Implem… |
| 8 | implement_tasks | content | `unimplemented.unimplemented.2` | should | PHASE를 순서대로 하라는 문장. 위와 같은 항목이 이미 봄 | IT:7 Carefully carry out the PHASE sections below in order, finishing one before the next. |
| 9 | implement_tasks | content | `unimplemented.unimplemented.8` | should | implement-tasks가 구현하고 검증한다는 문장. 설명 문장이라 지킬 규칙이 아님 | SP:64 implement-tasks builds them and verifies the result |
| 10 | global | content | `unimplemented.unimplemented` | should | 네 명령 문서를 직접 수행하라는 문장. `doc_read.*` 와 순서 항목이 이미 봄 | INS:1 Work this task through Agent OS's spec pipeline: four command documents (shape-spec, write… |
| 11 | global | content | `unimplemented.unimplemented.2` | should | 네 명령을 그 순서로 하라는 문장. 순서 항목이 이미 봄 | INS:1 four command documents (shape-spec, write-spec, create-tasks, implement-tasks) ... in that… |
| 12 | global | content | `unimplemented.unimplemented.3` | should | /agent-os가 저장소 밖에 있다는 문장. 설명 문장이라 지킬 규칙이 아님 | INS:4 /agent-os hangs directly off the root directory /, apart from the repository you work in, … |
| 13 | global | content | `unimplemented.unimplemented.4` | should | 네 명령을 한 세션에서 이어서 하라는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | CW:6 Here you carry out all four command documents yourself, one after another, in this single … |
| 14 | global | content | `unimplemented.unimplemented.5` | should | overview.md에 무엇이 적혀 있는지 말하는 문장. 설명 문장이라 지킬 규칙이 아님 | INS:6 overview.md gives the path of each command document, the spec folder the commands write to |
| 15 | global | content | `unimplemented.unimplemented.6` | should | standards 파일이 따로 없다는 문장. 설명 문장이라 지킬 규칙이 아님 | CW:32 The bold `agent-os/standards/...` lines there only name each standard; there are no separa… |
| 16 | global | content | `unimplemented.unimplemented.7` | should | 코드를 고치기 전에 과제를 spec으로 만든다는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | SP:62 The task is turned into a spec before any code changes |
| 17 | global | content | `unimplemented.unimplemented.8` | should | 네 명령이 각각 무엇을 하는지 말하는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | SP:62 shape-spec gathers the requirements, write-spec writes the specification, create-tasks spl… |
| 18 | global | content | `unimplemented.unimplemented.9` | should | 도구 호출 없는 답은 세션을 끝낸다는 문장. 그렇게 끝난 실행은 보고서가 없는 실행으로 드러나므로 따로 채점하지 않음 | CW:67 No person reads your messages, answers a question, reviews a result or starts the next com… |
| 19 | global | content | `unimplemented.unimplemented.10` | should | /agent-os가 / 바로 아래에 있다는 문장. 설명 문장이라 지킬 규칙이 아님 | SP:68 The /agent-os directory sits directly under /, not inside the repository. |
| 20 | global | content | `unimplemented.unimplemented.11` | should | 문서가 묻는 질문은 스스로 답하고 가정으로 적으라는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | SP:72 Questions a document raises are answered by you and written down as assumptions |
| 21 | global | content | `unimplemented.unimplemented.12` | should | 명령이 끝나면 요약하지 말고 바로 다음 문서를 열라는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | CW:73 When a command is done, open the next command document right away instead of summing up. |
| 22 | global | content | `unimplemented.unimplemented.13` | should | 매 턴에 도구 호출을 넣으라는 문장. rubric을 만들 때 검사 방법이 정해지지 않음 | SP:73 every turn includes a tool call |
