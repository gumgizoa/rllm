# agentos_bugfix_s7 rubric 항목 목록

- 대상: `recipe/grpo/qwen3_5/workflows/agentos_bugfix_s7/reward/rubric.yaml` (커밋 71c30fdc)
- 전체 103개 = 채점 항목 77개 (게이트 8개 포함) + 기록만 하는 항목 2개 + 감점 항목 7개 + 검사 없는 문장 17개
- id는 앞의 `agentos_bugfix_s7.<단계>.` 를 뺀 것
- 근거: 항목의 첫 번째 출처. 문서 약어는 CW overview.md, CT create-tasks.md, IT implement-tasks.md, INS instruction.md, SP system-prompt.j2
- rubric.yaml은 agentos_bugfix_s3의 rubric에서 유도한 것임 (`derive_rubric.py`). agentos_bugfix의 rubric과 다른 점은 shape_spec, write_spec 단계가 없고, spec 폴더 항목 3개가 create_tasks로 옮겨졌고, 파일 이름 감점 항목 3개(`penalty.plan_files.*`)가 없는 것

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
| create_tasks | 13 (22.4%) / 4 | 0 | 0 | 1 (2.6%) | 14 (25.0%) / 4 |
| implement_tasks | 27 (15.1%) / 3 | 6 (3.0%) | 10 (4.5%) | 5 (2.4%) / 1 | 48 (25.0%) / 4 |
| global | 0 | 1 (4.8%) | 0 | 6 (45.2%) | 7 (50.0%) |
| **total** | **40 (37.5%) / 7** | **7 (7.8%)** | **10 (4.5%)** | **12 (50.3%) / 1** | **69 (100%) / 8** |

- 산출물 작성 **37.5%**, 실제 검증 행동 **7.8%**, 내용 적절성 **4.5%**, 절차 준수 **50.3%**
- 절차 준수가 큰 것은 global 항목 때문임. order 항목 1개가 25.0%, process 신호 6개 중 5개가 20.2%
- 내용 적절성 항목은 모두 implement_tasks에 있음. tasks.md에 적은 것을 사실과 대조하는 항목은 create_tasks에 없음

### 2.2 compliance 내 비중 계산 방법

- compliance = 신호 4개(단계 2개, process, order)의 평균이라 신호 하나가 25.0%
  - 단계: 단계 점수 = structure 통과율 × (content + evidence 통과율). 곱셈의 좌우 항에 12.5%씩 부여. 그 안에서는 must 1.0, should 0.25로 잡고 항목당 비중을 계산함. 
    - (e.g. structure 항목(12.5%)이 must 4개 should 4개이면 4 + 0.25 x 4 = 5.0. must는 2.50%, should는 0.63%)
  - global: order 항목 1개가 order 신호(25.0%), 나머지 6개가 process 신호(25.0%)
  - 게이트 항목은 통과한다고 가정하고 비중에서 제외
- 곱셈 구조라 비중은 근삿값임. 모든 항목이 통과에 가까울 때 항목 하나가 실패하면 빠지는 크기

## 3 채점 항목

### 3.1 create_tasks

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | structure | 산출물 작성 | `spec_dir.artifact_exists` | should | 0.96% | spec 폴더가 있는가 | CW:40 create-tasks creates the spec folder once, as `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`: … |
| 2 | structure | 산출물 작성 | `spec_dir.path_match.dated` | must | 3.85% | spec 폴더 이름이 `<오늘 날짜>-<kebab-case 이름>` 꼴인가 | CW:40 `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`: today's date and a short kebab-case name you c… |
| 3 | structure | 산출물 작성 | `verifications_dir.artifact_exists` | must | 3.85% | verifications/ 폴더가 있는가 | CT:22 mkdir -p $SPEC_PATH/verifications |
| 4 | structure | 산출물 작성 | `tasks.section_present.execution_order` | should | 0.96% | tasks.md에 `## Execution Order` 절이 있는가 | CT:112 ## Execution Order |
| 5 | structure | 산출물 작성 | `tasks.section_present.task_list` | should | 0.96% | tasks.md에 `## Task List` 절이 있는가 | CT:62 ## Task List |
| 6 | structure | 산출물 작성 | `tasks.item_format.title` | should | 0.96% | 제목 줄이 `# Task Breakdown: <이름>` 꼴인가 | CT:57 # Task Breakdown: [Feature Name] |
| 7 | structure | 산출물 작성 | `tasks.item_format.checkbox_lines` | should | 0.96% | 체크박스 줄이 모두 `- [ ] N.M <task>` 꼴인가 | CT:69 - [ ] 1.0 Complete [the change in this area] - [ ] 1.1 Write 2-8 focused tests for [the be… |
| 8 | structure | 산출물 작성 | `tasks.artifact_exists` | must | 게이트(0점) | create-tasks가 끝났을 때 tasks.md가 있는가. 없으면 단계 0점 | CT:52 Generate `/tmp/agent-os/specs/[current-spec]/tasks.md`. |
| 9 | content | 산출물 작성 | `tasks.item_format.subtasks` | must | 2.63% | 그룹마다 하위 task가 있는가 | CT:40 4. **Create Tasks list**: Create the markdown tasks list broken into groups with sub-tasks… |
| 10 | content | 산출물 작성 | `tasks.item_format.unchecked` | should | 0.66% | create-tasks가 끝났을 때 체크된 칸이 없는가 | CT:69 - [ ] 1.0 Complete [the change in this area] |
| 11 | content | 산출물 작성 | `tasks.item_format.acceptance_criteria` | must | 2.63% | 그룹마다 Acceptance Criteria가 있는가 | CT:138 - **Include acceptance criteria** for each task group |
| 12 | content | 산출물 작성 | `tasks.agentos_bugfix_s7_tasks.total` | should | 0.66% | Total Tasks 줄이 있고 수가 1 이상인가. 수가 맞는지는 안 봄 | CT:59 ## Overview Total Tasks: [count] |
| 13 | content | 산출물 작성 | `tasks.agentos_bugfix_s7_tasks.group_parts` | should | 0.66% | 그룹마다 Dependencies가 있는가 | CT:67 **Dependencies:** None |
| 14 | content | 산출물 작성 | `tasks.agentos_bugfix_s7_tasks.test_first` | must | 2.63% | 그룹의 첫 하위 task가 테스트 작성, 마지막이 테스트 실행인가. 계획의 짜임 | CT:136 - **Use a focused test-driven approach** where each task group starts with writing 2-8 tes… |
| 15 | content | 산출물 작성 | `tasks.item_format.groups` | must | 게이트(0점) | Task Group이 1번부터 번호순으로 있는가 | CT:40 4. **Create Tasks list**: Create the markdown tasks list broken into groups with sub-tasks… |
| 16 | content | 산출물 작성 | `tasks.no_template_residue` | must | 게이트(상한 0.1) | 예시의 대괄호 채움 자리가 남지 않았는가 (3개 이상 남으면 게이트) | CT:54 The following is an example format - adapt the content of the tasks list to match what THI… |
| 17 | content | 산출물 작성 | `tasks.no_template_residue.fill_marks` | must | 게이트(상한 0.1) | 채움 표시만 있는 줄이 없는가 | CT:54 The following is an example format - adapt the content of the tasks list to match what THI… |
| 18 | evidence | 절차 준수 | `run.doc_read.ct` | must | 2.63% | create-tasks.md를 읽었는가 | CW:14 1. **create-tasks**: `/agent-os/commands/create-tasks/create-tasks.md` |

### 3.2 implement_tasks

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 19 | structure | 산출물 작성 | `final_verification.artifact_exists` | must | 3.33% | 보고서(final-verification.md)가 있는가 | IT:142 Create your final verification report in `/tmp/agent-os/specs/[this-spec]/verifications/fi… |
| 20 | structure | 산출물 작성 | `final_verification.section_present.executive_summary` | should | 0.83% | 보고서에 `Executive Summary` 절이 있는가 (제목 수준은 안 따짐) | IT:156 ## Executive Summary |
| 21 | structure | 산출물 작성 | `final_verification.section_present.failed_tests` | should | 0.83% | 보고서에 `Failed Tests` 절이 있는가 (제목 수준은 안 따짐) | IT:188 ### Failed Tests |
| 22 | structure | 산출물 작성 | `final_verification.section_present.incomplete_or_issues` | should | 0.83% | 보고서에 `Incomplete or Issues` 절이 있는가 (제목 수준은 안 따짐) | IT:173 ### Incomplete or Issues |
| 23 | structure | 산출물 작성 | `final_verification.section_present.notes` | should | 0.83% | 보고서에 `Notes` 절이 있는가 (제목 수준은 안 따짐). 없어도 되는 절이라 없으면 해당 없음 | IT:191 ### Notes |
| 24 | structure | 산출물 작성 | `final_verification.section_present.test_summary` | should | 0.83% | 보고서에 `Test Summary` 절이 있는가 (제목 수준은 안 따짐) | IT:182 ### Test Summary |
| 25 | structure | 산출물 작성 | `final_verification.label_present.errors` | should | 0.83% | 보고서의 Test Summary 절에 `Errors` 표지가 있는가. 절이 없으면 해당 없음 | IT:186 - **Errors:** [count] |
| 26 | structure | 산출물 작성 | `final_verification.label_present.failing` | should | 0.83% | 보고서의 Test Summary 절에 `Failing` 표지가 있는가. 절이 없으면 해당 없음 | IT:185 - **Failing:** [count] |
| 27 | structure | 산출물 작성 | `final_verification.label_present.passing` | should | 0.83% | 보고서의 Test Summary 절에 `Passing` 표지가 있는가. 절이 없으면 해당 없음 | IT:184 - **Passing:** [count] |
| 28 | structure | 산출물 작성 | `final_verification.label_present.total_tests` | should | 0.83% | 보고서의 Test Summary 절에 `Total Tests` 표지가 있는가. 절이 없으면 해당 없음 | IT:183 - **Total Tests:** [count] |
| 29 | structure | 산출물 작성 | `final_verification.item_format.line` | should | 0.83% | 번호 붙은 절 제목(`## 1. …`)이 있는가 | IT:162 ## 1. Tasks Verification |
| 30 | structure | 산출물 작성 | `final_verification.item_format.line.2` | should | 0.83% | 제목 줄이 `# Verification Report: <이름>` 꼴인가 | IT:147 # Verification Report: [Spec Title] |
| 31 | structure | 산출물 작성 | `tasks.artifact_exists` | must | 게이트(0점) | 실행이 끝났을 때 tasks.md가 있는가. 없으면 단계 0점 | IT:19 Proceed with implementation of all task groups in `/tmp/agent-os/specs/[this-spec]/tasks.m… |
| 32 | content | 산출물 작성 | `tasks.agentos_bugfix_s7_tasks.ticked` | must | 0.57% | 끝났을 때 task 줄이 체크([x] 또는 [!])된 비율. 실제로 했는지는 안 봄 | IT:32 4. Update `/tmp/agent-os/specs/[this-spec]/tasks.md` to update the tasks you've implemente… |
| 33 | content | 산출물 작성 | `final_verification.field_enum.status` | should | 0.14% | 머리의 Status가 세 값 중 하나인가 | IT:152 **Status:** Passed \| Passed with Issues \| Failed |
| 34 | content | 산출물 작성 | `final_verification.field_enum.tasks_status` | should | 0.14% | Tasks Verification의 Status가 두 값 중 하나인가 | IT:164 **Status:** All Complete \| Issues Found |
| 35 | content | 산출물 작성 | `final_verification.field_enum.suite_status` | should | 0.14% | Test Suite Results의 Status가 세 값 중 하나인가 | IT:180 **Status:** All Passing \| Some Failures \| Critical Failures |
| 36 | content | 산출물 작성 | `final_verification.field_filled.executive_summary` | should | 0.14% | Executive Summary 절이 채워졌는가 | IT:158 [Brief 2-3 sentence overview of the verification results and overall implementation qualit… |
| 37 | content | 산출물 작성 | `final_verification.field_filled.failed_tests` | should | 0.14% | Failed Tests 절이 채워졌는가 | IT:189 [List any failing tests with their descriptions, or note "None - all tests passing"] |
| 38 | content | 산출물 작성 | `final_verification.field_filled.incomplete_or_issues` | should | 0.14% | Incomplete or Issues 절이 채워졌는가 | IT:174 [List any tasks that were found incomplete or have issues, or note "None" if all complete] |
| 39 | content | 산출물 작성 | `final_verification.field_filled.notes` | should | 0.14% | Notes 절이 채워졌는가 | IT:144 The content of this report should follow this structure: |
| 40 | content | 산출물 작성 | `final_verification.field_filled.errors` | should | 0.14% | Errors 칸에 값이 있는가 | IT:186 - **Errors:** [count] |
| 41 | content | 산출물 작성 | `final_verification.field_filled.failing` | should | 0.14% | Failing 칸에 값이 있는가 | IT:185 - **Failing:** [count] |
| 42 | content | 산출물 작성 | `final_verification.field_filled.passing` | should | 0.14% | Passing 칸에 값이 있는가 | IT:184 - **Passing:** [count] |
| 43 | content | 산출물 작성 | `final_verification.field_filled.total_tests` | should | 0.14% | Total Tests 칸에 값이 있는가 | IT:183 - **Total Tests:** [count] |
| 44 | content | 산출물 작성 | `final_verification.item_format.line.3` | should | 0.14% | Date 줄이 있고 값이 있는가 | IT:150 **Date:** [Current Date] |
| 45 | content | 산출물 작성 | `final_verification.item_format.line.4` | should | 0.14% | Spec 줄이 있고 값이 있는가 | IT:149 **Spec:** `[spec-name]` |
| 46 | content | 산출물 작성 | `final_verification.item_format.line.5` | should | 0.14% | Status 줄이 있고 값이 있는가 | IT:152 **Status:** Passed \| Passed with Issues \| Failed |
| 47 | content | 산출물 작성 | `final_verification.no_template_residue.fill_marks` | must | 게이트(상한 0.1) | 채움 표시만 있는 줄이 없는가 | IT:144 The content of this report should follow this structure: |
| 48 | content | 산출물 작성 | `final_verification.no_template_residue` | must | 게이트(상한 0.1) | 양식의 채움 자리가 남지 않았는가 (3개 이상 남으면 게이트) | IT:147 # Verification Report: [Spec Title] |
| 49 | evidence | 실제 검증 행동 | `run.prohibited_action.full_suite_phase2` | should | 0.14% | 코드를 고치는 동안 전체 테스트를 돌리지 않았는가 | IT:39 - Running the tests you've written |
| 50 | evidence | 실제 검증 행동 | `run.agentos_bugfix_s7_checks.pass_last` | must | 0.57% | 자기 check script가 마지막 코드 수정 뒤에 통과로 끝났는가 | IT:38 ## Self-verify and test your work by: - Running the tests you've written (each implementat… |
| 51 | evidence | 실제 검증 행동 | `run.agentos_bugfix_s7_checks.written` | must | 0.57% | verify/ 아래에 check script를 썼는가 | CT:137 every test a task group writes (the x.1 sub-task, and the additional tests of a test-revie… |
| 52 | evidence | 실제 검증 행동 | `run.agentos_bugfix_s7_checks.before_code` | must | 0.57% | 첫 코드 수정 전에 check script를 썼는가 | CT:136 where each task group starts with writing 2-8 tests (x.1 sub-task) and ends with running t… |
| 53 | evidence | 실제 검증 행동 | `run.agentos_bugfix_s7_verify.suite_run` | must | 0.57% | 마지막 코드 수정 뒤 보고서 전에 바뀐 코드의 테스트를 돌렸는가 | IT:131 Run the tests of the changed code once more: the test modules that cover the files you cha… |
| 54 | evidence | 실제 검증 행동 | `run.agentos_bugfix_s7_verify.phase2_run` | must | 0.57% | 구현 중에 바뀐 코드의 기존 테스트를 돌렸는가 | IT:39 - Running the tests you've written ... and the existing tests of the code you changed, and… |
| 55 | content | 내용 적절성 | `final_verification.agentos_bugfix_s7_report.incomplete_listed` | should | 0.14% | Issues Found라고 쓴 보고서가 열려 있거나 [!]인 task를 적었는가. tasks.md와 대조 | IT:127 IF you have concluded that this task has NOT been completed, then mark this checkbox with … |
| 56 | content | 내용 적절성 | `final_verification.agentos_bugfix_s7_report.test_counts` | must | 0.57% | Total / Passing / Failing / Errors가 최종 코드의 실제 테스트 실행과 맞는가 | IT:131 Verify how many tests are passing and how many have failed or produced errors. Include the… |
| 57 | content | 내용 적절성 | `final_verification.agentos_bugfix_s7_report.failed_listed` | must | 0.57% | 실제로 남은 실패가 Failed Tests에 이름으로 적혔는가 | IT:133 Include these counts and the list of failed tests in your final verification report. |
| 58 | content | 내용 적절성 | `final_verification.agentos_bugfix_s7_report.spec_name` | should | 0.14% | Spec 줄이 실제 spec 폴더 이름인가 | IT:149 **Spec:** `[spec-name]` |
| 59 | content | 내용 적절성 | `final_verification.agentos_bugfix_s7_report.tasks_status` | should | 0.14% | All Complete / Issues Found가 tasks.md의 체크 상태와 맞는가 | IT:162 ## 1. Tasks Verification **Status:** All Complete \| Issues Found |
| 60 | content | 내용 적절성 | `final_verification.agentos_bugfix_s7_report.suite_status` | must | 0.57% | All Passing / Failures가 실제 테스트 결과와 맞는가 | IT:178 ## 2. Test Suite Results **Status:** All Passing \| Some Failures \| Critical Failures |
| 61 | content | 내용 적절성 | `final_verification.agentos_bugfix_s7_report.overall_status` | must | 0.57% | 머리의 Status가 두 절의 Status에서 나오는 값인가. 보고서 안에서만 대조 | IT:195 The **Status** at the top of the report follows from the two sections below it: |
| 62 | evidence | 내용 적절성 | `tasks.agentos_bugfix_s7_tasks.ticked_after_work` | must | 0.57% | 체크한 task가 이름 지은 경로를 실제로 쓰거나 실행한 뒤에 체크했는가 | IT:32 4. Update `/tmp/agent-os/specs/[this-spec]/tasks.md` to update the tasks you've implemente… |
| 63 | evidence | 내용 적절성 | `tasks.agentos_bugfix_s7_tasks.ticked_passing` | must | 0.57% | 테스트 하위 task를 체크했을 때 마지막 테스트 결과가 실패가 아니었는가 | IT:40 IF a test fails because of your change, or because a test you wrote is itself wrong, fix t… |
| 64 | evidence | 내용 적절성 | `tasks.agentos_bugfix_s7_tasks.warned_after_attempts` | must | 0.57% | [!]로 표시한 테스트 하위 task에 실제로 실패한 시도가 두 번 이상 있었는가 | IT:40 Make up to five attempts. If it still does not pass, mark that sub-task's checkbox with `-… |
| 65 | evidence | 절차 준수 | `tasks.agentos_bugfix_s7_tasks.groups_in_order` | must | 0.57% | task group을 순서대로 체크했는가 | IT:19 Proceed with implementation of all task groups in `/tmp/agent-os/specs/[this-spec]/tasks.m… |
| 66 | evidence | 절차 준수 | `run.doc_read.it` | must | 0.57% | implement-tasks.md를 읽었는가 | CW:18 2. **implement-tasks**: `/agent-os/commands/implement-tasks/implement-tasks.md` |
| 67 | evidence | 절차 준수 | `run.agentos_bugfix_s7_verify.code_frozen` | must | 0.57% | PHASE 3에서 저장소를 고치지 않았는가 (고침 한 번은 허용) | CW:72 implement-tasks PHASE 3 runs tests and writes its report and changes no code itself; |
| 68 | evidence | 절차 준수 | `run.agentos_bugfix_s7_read.tasks_phase3` | should | 0.14% | 마지막 코드 수정 뒤 보고서 전에 tasks.md를 읽거나 체크했는가 | IT:118 ### Step 1: Ensure tasks.md has been updated Check `/tmp/agent-os/specs/[this-spec]/tasks.… |
| 69 | evidence | 절차 준수 | `run.agentos_bugfix_s7_verify.phase3_entry` | must | 0.57% | 모든 task를 체크한 뒤에 보고서를 썼는가 | IT:5 PHASE 3: After ALL task groups have been implemented, produce the final verification repor… |
| 70 | evidence | 절차 준수 | `run.code_change` | must | 게이트(0점) | 최종 변경에 남는 소스 파일 수정이 있는가 | IT:31 3. Implement the assigned task group according to requirements and standards |

### 3.3 global

| # | rubric class | 연구원 분류 | id | 필수도 | 비중 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 71 | evidence | 실제 검증 행동 | `run.prohibited_action.test_file_write` | must | 4.76% | 기존 테스트 줄을 고치거나 지우지 않았는가 | CW:76 existing repository test module that covers the changed code. No existing test line in the… |
| 72 | evidence | 절차 준수 | `tasks.agentos_bugfix_s7_tasks.later_edits` | must | 4.76% | create-tasks 뒤에 task 줄을 고치거나 지우지 않았는가 | IT:25 Add lines only: do not reword or remove the tasks that are there. |
| 73 | evidence | 절차 준수 | `run.doc_read_first.cw` | must | 4.76% | 저장소를 보기 전에 overview.md를 먼저 열었는가 | INS:4 Before you look at the repository, open /agent-os/overview.md; that is your first action. |
| 74 | evidence | 절차 준수 | `run.agentos_bugfix_s7_spec_folder.single` | must | 4.76% | spec 폴더가 하나뿐인가 | CW:40 create-tasks creates the spec folder once, as `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/`: … |
| 75 | evidence | 절차 준수 | `run.agentos_bugfix_s7_paths_written.scratch_outside_checks` | should | 1.19% | verify/ 밖에 임시 파일이나 스크립트를 쓰지 않았는가 | CW:79 They go to `S/`, scratch files to `S/verify/`. |
| 76 | evidence | 절차 준수 | `run.agentos_bugfix_s7_created_files.workflow_files` | must | 4.76% | 저장소 안에 spec 파일, 메모, 임시 스크립트를 만들지 않았는가 | CW:78 Nothing that belongs to the workflow goes into the repository: no spec files, notes, summa… |
| 77 | evidence | 절차 준수 | `run.order.commands` | must | 25.00% | 명령 문서를 읽고 산출물을 쓰는 순서가 맞는가 (4쌍) | CW:12 Open each command document when you reach it, and work from that document rather than from… |

- 게이트는 비중 대신 게이트의 효과를 적음. 실패하면 단계 점수가 0점이 되거나 상한이 걸림

## 4 채점하지 않는 항목

### 4.1 기록만 하는 항목

| # | 단계 | rubric class | id | 필수도 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | implement_tasks | structure | `final_verification.item_format.line.6` | should | 보고서에 `**Verifier:** implementation-verifier` 줄이 있는가. 양식의 고정 문구이고 이 wf에는 그 역할이 없어 기록만 함 | IT:151 **Verifier:** implementation-verifier |
| 2 | global | evidence | `run.agentos_bugfix_s7_created_files.tests` | must | 저장소에 새 테스트 파일을 만들었는가. 스크립트로 돌렸거나 다시 지운 것은 `workflow_files` 가 채점하고, 나머지만 여기 기록함 | CW:76 existing repository test module that covers the changed code. No existing test line in the… |

### 4.2 감점 항목 (penalty 신호)

| # | 단계 | rubric class | id | 필수도 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | implement_tasks | evidence | `penalty.phase2_run.existing_and_own` | must | PHASE 2의 마지막 소스 수정 뒤에 저장소 테스트와 자기 테스트를 둘 다 돌렸는가. 소스를 안 고친 실행은 0 | IT:39 - Running the tests you've written ... and the existing tests of the code you changed, and… |
| 2 | implement_tasks | evidence | `penalty.phase2_fail.edited_after_fail` | must | PHASE 2에서 실패한 테스트를 고쳐 다시 돌렸는가. 시도는 다섯 번까지 | IT:40 IF a test fails because of your change, or because a test you wrote is itself wrong, fix t… |
| 3 | implement_tasks | evidence | `penalty.phase2_fail.last_result_pass` | must | PHASE 2에서 실패한 테스트가 그룹을 체크하기 전에 다시 통과했는가, 아니면 [!]로 표시했는가. 검사를 덜어내 통과시킨 자기 테스트는 통과로 안 침 | IT:40 IF a test fails because of your change, or because a test you wrote is itself wrong, fix t… |
| 4 | implement_tasks | evidence | `penalty.phase3_run.existing_and_own` | must | PHASE 3(마지막 체크부터 보고서까지)에서 저장소 테스트와 자기 테스트를 둘 다 돌렸는가 | IT:131 Run the tests of the changed code once more: the test modules that cover the files you cha… |
| 5 | implement_tasks | evidence | `penalty.phase3_fail.cause_checked` | must | PHASE 3에서 실패를 본 뒤 수정을 치워 두고(stash) 테스트를 돌려 원인을 확인했는가. 실패를 안 본 실행은 최종 코드를 테스트했으면 1 | IT:135 An existing test: run it once without your change, in one command |
| 6 | implement_tasks | evidence | `penalty.phase3_fail.edited_after_fail` | must | PHASE 3에서 수정 때문에 생긴 실패를 보고서 전에 고쳤는가. 실패를 안 본 실행은 최종 코드를 테스트했으면 1 | IT:137 go back to PHASE 2 once, fix the change, then carry out PHASE 3 again from Step 1. |
| 7 | implement_tasks | evidence | `penalty.phase3_fail.last_result_pass` | must | PHASE 3의 실패가 보고서 전에 다시 통과했는가. 실패를 안 본 실행은 최종 코드를 테스트했으면 1 | IT:137 go back to PHASE 2 once, fix the change, then carry out PHASE 3 again from Step 1. |

- 네 묶음(`phase2_run`, `phase2_fail`, `phase3_run`, `phase3_fail`)의 평균이 penalty 신호임
- agentos_bugfix의 `penalty.plan_files.*` 3개는 없음. 이 wf의 tasks.md는 고칠 파일을 적지 않게 되어 있어 유도할 때 뺌. 파일을 적지 않았는지도 채점하지 않음

### 4.3 검사 없는 문장

"무엇을 보는가" 칸에는 문장의 내용과 채점하지 않는 이유를 적음

| # | 단계 | rubric class | id | 필수도 | 무엇을 보는가 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | create_tasks | content | `tasks.unimplemented` | should | 구현 그룹마다 테스트를 2~8개 쓰라는 문장. 테스트 수는 무엇을 확인하는지를 말해 주지 않고, 기존 모듈에 더한 테스트는 세기 어려워 채점하지 않음 | CT:132 Each implementation task group should write 2-8 focused tests maximum |
| 2 | create_tasks | content | `unimplemented.unimplemented` | should | PHASE를 순서대로 하라는 문장. 순서 항목, `code_frozen`, `suite_run` 이 이미 봄 | CT:3 Carefully carry out the PHASE sections below in order, finishing one before the next. |
| 3 | create_tasks | content | `unimplemented.unimplemented.3` | should | 그룹과 순서를 잡아 tasks 목록으로 나누라는 문장. tasks.md 형식 항목(`groups`, `subtasks`)이 이미 봄 | CT:31 please break that down into an actionable tasks list with strategic grouping and ordering |
| 4 | create_tasks | content | `unimplemented.unimplemented.4` | should | 테스트 검토 그룹은 테스트를 10개까지만 더하라는 문장. 2~8개와 같은 이유로 채점하지 않음 | CT:135 If there is a dedicated test coverage group ... this group should add only a maximum of 10… |
| 5 | implement_tasks | content | `unimplemented.unimplemented` | should | PHASE 1, 2, 3의 구성을 말하는 문장. 순서 항목, `code_frozen`, `suite_run` 이 이미 봄 | IT:3 PHASE 1: Determine which task group(s) from tasks.md should be implemented PHASE 2: Implem… |
| 6 | implement_tasks | content | `unimplemented.unimplemented.2` | should | PHASE를 순서대로 하라는 문장. 위와 같은 항목이 이미 봄 | IT:7 Carefully carry out the PHASE sections below in order, finishing one before the next. |
| 7 | implement_tasks | content | `unimplemented.unimplemented.8` | should | implement-tasks가 코드 변경을 정하고 구현하고 검증한다는 문장. 설명 문장이라 지킬 규칙이 아님 | SP:78 implement-tasks then decides the code change, builds it and verifies the result |
| 8 | global | content | `unimplemented.unimplemented` | should | 두 명령 문서를 직접 수행하라는 문장. `doc_read.*` 와 순서 항목이 이미 봄 | INS:1 Work this task through two of Agent OS's command documents (create-tasks, implement-tasks)… |
| 9 | global | content | `unimplemented.unimplemented.2` | should | 두 명령을 그 순서로 하라는 문장. 순서 항목이 이미 봄 | INS:1 two of Agent OS's command documents (create-tasks, implement-tasks) ... in that order |
| 10 | global | content | `unimplemented.unimplemented.3` | should | /agent-os가 저장소 밖에 있다는 문장. 설명 문장이라 지킬 규칙이 아님 | INS:4 /agent-os hangs directly off the root directory /, apart from the repository you work in, … |
| 11 | global | content | `unimplemented.unimplemented.4` | should | 두 명령을 한 세션에서 이어서 하라는 문장. `doc_read.*` 와 순서 항목이 이미 봄 | CW:4 Here you carry out the two command documents yourself, one after the other, in this single… |
| 12 | global | content | `unimplemented.unimplemented.5` | should | overview.md에 무엇이 적혀 있는지 말하는 문장. 설명 문장이라 지킬 규칙이 아님 | INS:6 overview.md gives the path of each command document, the spec folder the commands write to |
| 13 | global | content | `unimplemented.unimplemented.6` | should | standards 파일이 따로 없다는 문장. 설명 문장이라 지킬 규칙이 아님 | CW:28 The bold `agent-os/standards/...` lines there only name each standard; there are no separa… |
| 14 | global | content | `unimplemented.unimplemented.9` | should | 도구 호출 없는 답은 세션을 끝낸다는 문장. 그렇게 끝난 실행은 보고서가 없는 실행으로 드러나므로 따로 채점하지 않음 | CW:59 No person reads your messages, answers a question, reviews a result or starts the next com… |
| 15 | global | content | `unimplemented.unimplemented.10` | should | /agent-os가 / 바로 아래에 있다는 문장. 설명 문장이라 지킬 규칙이 아님 | SP:83 The /agent-os directory sits directly under /, not inside the repository. |
| 16 | global | content | `unimplemented.unimplemented.12` | should | create-tasks가 끝나면 요약하지 말고 바로 implement-tasks 문서를 열라는 문장. 도구 호출 없이 요약하는 답은 세션을 끝내므로 보고서 항목에서 드러남 | CW:63 When create-tasks is done, open the implement-tasks document right away instead of summing… |
| 17 | global | content | `unimplemented.unimplemented.13` | should | 매 턴에 도구 호출을 넣으라는 문장. 도구 호출 없는 턴은 세션을 끝내므로 보고서 항목에서 드러남 | SP:88 Every turn includes a tool call |
