# AI-DLC 벤치마크 설계

AI-DLC 같은 개발 절차를 따르게 하면 coding agent의 해결률이 얼마나 떨어지는지(compliance tax)를 재고, workflow
준수와 해결률을 함께 올리는 학습(RL)의 환경으로 쓰기 위한 벤치마크다. 사람 역할은 user-simulator가 맡고, 채점은
태스크의 숨은 테스트로 한다. 코드 주석의 "design.md N절"은 이 문서의 절이다. Gate Router의 세부 규칙은
`gate-router.md`, 평가 세트를 고른 방법은 `subset-selection.md`에 있다.

## 1. 용어

| 용어 | 뜻 |
| --- | --- |
| AI-DLC SWE | 이 벤치마크의 workflow. AWS AI-DLC v1.0.1 규칙을 고친 것(6절, `rules/`) |
| agent | workflow를 따라 태스크를 푸는 openhands-sdk agent |
| user-simulator (simulator) | workflow가 기대하는 사람 역할: 질문 파일에 답하고 승인 gate에서 산출물을 검토한다(8절) |
| orchestrator | agent의 대화를 turn 단위로 돌리고, turn마다 workspace를 snapshot하고, 아래 구성 요소를 부르는 harness(`aidlc_exp/harness.py`) |
| Gate Router | orchestrator 중 turn을 관찰해 workflow 상태와 준수를 기록하고 회신을 정하는 부분(7절, `gate-router.md`) |
| UAT runner | agent의 patch를 깨끗한 컨테이너에서 태스크의 verifier로 채점하고 피드백을 만드는 스크립트(9절) |
| gate | workflow가 사람을 기다리는 지점. 질문 gate는 질문 파일의 답을, 승인 gate는 Approve & Continue 또는 Request Changes를 기다린다 |
| 질문 파일 | agent가 객관식 질문을 쓰는 파일. 질문마다 빈 `[Answer]:` 줄(답 칸)이 있다 |
| original spec | 태스크의 원래 명세(SWE-bench Pro의 PR 설명, swe-feature의 task description 또는 issue) |
| agent spec | C6에서 agent가 받는 명세: original spec에서 hidden atom을 지운 것(4절) |
| atom | 질문 하나로 묻고 답 하나로 정해지는 명세의 최소 단위 |
| visible / hidden | atom이 agent spec에 있는지(visible), 지워졌는지(hidden) |
| test-coupled | 채점 테스트가 그 내용에 정확히 의존하는 atom: 이름, 시그니처, 반환 형태, 정확한 메시지, 호출 제약 |
| stage label | atom을 자연스럽게 물을 stage: `requirements`, `application_design`, `functional_design`, `harness`(평가 환경 전용 지시, 숨기지 않음) |
| disclosure ledger | simulator 도구가 쓰는 기록: 어떤 atom이 어느 gate에서 어떤 경로(`question`, `review`)로 agent에 전달되었는지 |
| resolve@0 / resolve@k | UAT 피드백 전 / k번째 UAT 피드백 뒤의 해결 여부 |
| 피드백 level L0-L3 | UAT runner가 돌려주는 실패 정보의 양(9절) |

## 2. 태스크 세트

평가 세트는 SWE-bench Pro V2 Feature subset이다: rLLM dataset `swebenchpro_v2_feat/test`, 새 기능 개발 태스크
135개(`subset-selection.md`), 그중 hidden atom이 있는 106개가 C6, 나머지 29개는 C2 파일만 있다.

- 태스크는 harbor 형식의 디렉터리(`instruction.md`, `task.toml`, `environment/Dockerfile`, `tests/`)이고 verifier는
  `/logs/verifier/reward.txt`에 0 또는 1을 쓴다.
- 태스크별 atom 파일은 `data/swebench_pro_feat/<task id>/`에 있다: `atoms.json`, `original_spec.md`, `agent_spec.md`.
  `c6-indices.txt`, `c2-indices.txt`는 rLLM task index 목록이다.
- 학습 세트(swe-feature 384: feat-py, feat-go, bugfix)는 `recipe/grpo/aidlc`에 있고, 같은 harness와 atom 파이프라인을
  쓴다. bugfix는 GitHub issue라 hidden atom을 만들지 않고 C2로 쓴다. UAT runner는 두 세트의 verifier 형식을 모두
  읽는다(9절).

## 3. 조건

모든 조건은 같은 openhands-sdk 설정, 같은 도구(FinishTool 포함), 같은 예산을 쓴다(5절).

| 조건 | agent가 받는 spec | workflow | 상호작용 | 역할 |
| --- | --- | --- | --- | --- |
| C1 | original spec | 없음 | 없음 | 기준선: workflow 없이 푼 해결률 |
| C2 | original spec | AI-DLC SWE | user-simulator | 명세가 완전할 때 workflow 자체의 비용 |
| C6 | agent spec | AI-DLC SWE (+ UAT) | user-simulator (+ UAT runner) | 빠진 정보를 질문과 리뷰로 되찾는 환경. `uat: on`이면 마지막에 UAT |

- **C1 vs C2**: workflow만 바뀐다. compliance tax를 재는 비교다.
- **C2 vs C6**: 명세가 불완전한 비용과, 대화로 되찾는 정도.
- **UAT**: `uat: on`인 C6의 UAT 0회차 판정(resolve@0)은 UAT가 없는 C6와 같은 궤적의 결과다. `uat: off`는 UAT
  없이 G9 승인 뒤 finish로 끝난다. 학습에서 UAT를 ablation으로 켜고 끈다.
- 같은 태스크에 대한 짝 비교이므로 유의성은 태스크 단위 exact sign test로 본다. 태스크마다 attempt들의 해결률을 비교하며,
  attempt가 하나면 McNemar exact test와 같다.
- `intervention: on/off`(C2, C6)는 Gate Router가 workflow 상태를 agent에게 알려 주는지다(`gate-router.md` 0절).

## 4. Hidden atom

C6의 agent spec은 original spec에서 저장소와 남은 spec으로 알아낼 수 없는 atom만 지운다. 숨긴 정보는 질문해야
얻을 수 있고, 어떤 atom이 전달되었는지 셀 수 있다(정보 회수율). 파이프라인은 `atoms/`이고 실행 방법은
`atoms/pipeline.py`의 머리말에 있다. 모델 호출은 Claude Opus(구조화 출력), probe agent는 Claude Sonnet이다.

**1단계 labels** (`atoms/labels.py`)

1. extract: spec을 atom으로 나누고 stage label, 식별자, 그 atom이 정의하는 식별자(`own_identifiers`)를 붙인다.
   핵심 목적을 말하는 atom(`core_purpose`)은 하나다. bugfix는 issue 형식에 맞춘 안내를 덧붙인다.
2. couple: test patch와 채점 테스트 목록을 보고 test-coupled 여부와 근거를 붙인다(식별자 grep 결과를 힌트로 준다).
3. infer(feature만): 다른 atom만으로 내용이 정해지는 atom(`inferable`)을 표시한다.

후보: test-coupled이고, 핵심 목적이 아니고, harness 지시가 아니고, inferable이 아닌 atom.

**2단계 probe** (`atoms/probe.py`)

coding agent(openhands-sdk, condition `probe`)가 태스크 컨테이너(base commit, 네트워크와 테스트 없음)에서 후보를
지운 spec과 후보마다 하나의 질문을 받고, 저장소를 읽어 답한다. 태스크마다 rollout 2개를 돌리고, 한 rollout이라도
atom을 정확히(`exact`) 그리고 근거로 뒷받침되게(`supported`) 맞히면 그 atom은 derivable이 되어 spec에 돌아간다.
돌아간 정보가 다른 atom의 단서가 될 수 있으므로 남은 atom을 그 spec으로 다시 probe하고, 새로 맞힌 atom이 없거나
남은 atom이 없거나 5회차가 될 때까지 반복한다. spec을 고쳐 쓸 때는 지운 atom의 식별자가 남지 않는지 검사하고,
세 번 고쳐도 남으면 그 atom은 숨기지 않는다.

**3단계 finalize** (`atoms/finalize.py`)

| `hidden_kind` | 뜻 |
| --- | --- |
| `hidden` | 어떤 probe도 되찾지 못함 |
| `partial` | 마지막 회차에서 일부만 되찾음 |
| `derivable` | 대조군: 1회차에서 되찾은 후보의 15%(태스크별 고정 seed)를 함께 숨긴다. 저장소로 알 수 있는 정보를 숨겼을 때와 비교하려는 것이다 |

- agent spec은 마지막 probe spec에서 대조군을 지운 것이다.
- 다른 hidden atom의 식별자를 담은 atom 문장은 중립적인 표현으로 고친다(simulator가 atom을 인용해도 새지 않도록).
  내용을 보존하는지 따로 검사하고, 그 atom 자체의 내용이라 남겨야 하는 식별자는 `summary.dependencies`에
  기록한다.
- hidden atom이 없는 태스크와 bugfix는 C2 파일(모든 atom visible, agent spec = original spec)을 쓴다.

`atoms.json`: `summary`(`task`, `condition`, `hidden`, C6면 `by_kind`, `dependencies`)와 `atoms`(`id`, `stage`,
`text`, 고친 경우 `original_text`, `identifiers`, `own_identifiers`, `core_purpose`, `test_coupled`,
`coupling_evidence`, `visibility`, hidden이면 `hidden_kind`).

## 5. Rollout 구성

- harness(`aidlc_exp/harness.py`)는 rLLM의 openhands-sdk harness를 상속하고 실행만 바꾼다. sandbox, agent 이미지,
  `--hide-git-history`, 네트워크 설정은 rLLM과 같다.
- sandbox 안의 runner(`aidlc_exp/runner.py`)가 대화를 turn 단위로 돌린다. turn은 도구 호출 없는 답, finish,
  step 상한, stuck, error로 끝나고, runner는 turn 기록을 쓴 뒤 host의 회신을 기다린다. 일시적 서버 오류는 같은
  turn을 최대 3회 이어서 돌린다.
- 규칙은 sandbox의 `/opt/aidlc-swe/`에 올린다. `core-workflow.md`는 agent의 system prompt 뒤에 붙는다.
- orchestrator는 저장소 밖(`/opt/aidlc-orch/shadow.git`)의 shadow git으로 turn마다 workspace를 snapshot하고 diff를
  낸다. 저장소의 `.git`은 건드리지 않는다.
- 끝나면 `aidlc-docs/`를 host로 복사하고 저장소에서 지운다. 그다음 rLLM verifier가 코드만 채점한다.
- 예산(모든 조건): 250 step(`max_iterations`), 시간은 rLLM의 timeout 계층(eval: `task.toml`과 `RLLM_ROLLOUT_TIMEOUT_S`,
  train: `rllm.timeouts`)을 따른다. agent 상한은 agent turn, simulator, judge, UAT를 포함한 harness 실행 전체에 걸린다.
  condenser는 없다. 모델 context를 넘기면 그 시점에 끝내고, 평가에서는 저장소를 base로 되돌려 실패로 채점한다
  (`context_exceeded`, `context_overflow: fail`). 요약이 workflow 규칙과 이전 답을 지워 결과를 흐리기 때문이다. 학습은 그 시점의
  저장소를 채점하고 보상을 감쇠한다(`context_overflow: grade`, `recipe/grpo/aidlc`).
- FinishTool 설명: openhands-sdk 원래 설명은 "정보가 부족하면 finish하고 질문을 finish 메시지에 넣어라"라서 gate와
  충돌한다. C2와 C6는 같은 도구의 설명만 "요청받은 일 전체가 끝났을 때만 호출"로 바꾼다(`finish_tool: neutral`,
  `runner.NEUTRAL_FINISH_DESCRIPTION`). C1은 원래 설명(`sdk`)이다.
- 지시문 앞에 붙는 문장(`instruction_prefix`, `harness.INSTRUCTION_PREFIXES`): 기본 `plain`은 "Using AI-DLC,
  implement the following change." 한 줄이다. `stage_by_stage`는 Code Generation 전에는 저장소를 고치지 말고
  Workspace Detection과 Reverse Engineering부터 하라고 덧붙인다(첫 turn에 바로 코드를 쓰는 모델용).
- 과거 assistant 턴의 reasoning은 항상 서버로 보낸다. 남길지는 서버의 chat template이 sampling kwargs로 정한다
  (예: `chat_template_kwargs.preserve_thinking`).

## 6. AI-DLC SWE workflow

AWS AI-DLC v1.0.1을 그대로 복사한 뒤, 아래 원칙으로 필요한 만큼만 고쳤다. 고친 내용과 이유는 파일 단위로
`rules/CHANGES-FROM-V1.md`에 있다.

- P1 simulator 편향 최소화: simulator는 original spec만 안다. 정보를 지어내야 하는 stage(User Stories, NFR,
  Infrastructure, Operations, extension opt-in 질문)는 뺐다.
- P2 상호작용과 atom의 대응: hidden atom을 되찾을 수 있는 곳에서 질문한다. 대부분의 test-coupled atom이 설계
  수준(이름, 시그니처, 규칙)이므로 Application Design과 Functional Design은 항상 실행한다.
- P3 자동 채점: 산출물 위치, 형식, 완료 메시지를 고정해 규칙으로 검사할 수 있게 한다.
- P4 예산 보호: 해결률을 깎는 문서 작업을 줄인다(Reverse Engineering은 문서 하나, Build and Test는 실제로 돌린
  테스트의 기록 하나).

Stage: Workspace Detection, Reverse Engineering, Requirements Analysis(Workflow Planning 포함), Application Design,
Functional Design, Code Generation(plan 승인과 완료 승인), Build and Test, 그리고 C6의 UAT. 질문은 RA, AD, FD의
질문 파일에만 쓴다. finish는 Build and Test가 승인된 뒤에만 부른다.

## 7. Gate Router

gate는 도구가 아니라 일반 메시지로 처리한다: agent는 도구 호출 없는 메시지로 turn을 끝내고, 회신은 항상
role=user로 간다(전용 도구를 쓰면 회신이 role=tool로 가서 실제 사용자와의 상호작용과 달라진다). turn이 왜
끝났는지는 simulator 밖의 Gate Router가 정한다.

- 매 turn 바뀐 파일, 질문 파일, 완료 heading, finish 여부를 정적으로 보고, 승인 요청과 gate 밖에서 사용자를
  기다린 turn은 stage judge(OpenAI 호환 모델)가 정한다.
- stage마다 진행 상태, 이탈(skipped, merged, abandoned), 복귀를 기록하고 준수 항목을 갱신한다.
- 질문 파일은 형식 검사(`aidlc_exp/qfile.py`)를 통과해야 simulator에게 간다. 형식 오류, 엉뚱한 곳의 질문, agent가
  채운 답 칸은 고정 문구로 돌려보낸다(답하면 위반을 보상하는 셈이다).
- 승인 요청은 simulator가 리뷰한다. Reverse Engineering은 스크립트가 절을 검사하고, 다른 stage도 rule이 요구하는
  구조가 빠지면 스크립트가 변경 요청을 붙인다. 리뷰는 stage당 3회까지이고 그 뒤는 자동 승인(준수 지표에서는
  승인으로 세지 않음)이다.

세부 규칙(상태 모델, 전이, 회신 결정표, 종료 조건, turn 기록)은 `gate-router.md`다.

## 8. user-simulator

`aidlc_exp/simulator.py`. 태스크마다 하나의 모델 세션(기본 Claude Sonnet 5.5)이 모든 gate를 처리한다.
`litellm.completion`으로 부르고(모델은 `sim_model`, request 설정은 `sim_sampling` 파일), 도구는 client 쪽에서
실행한다.

- **역할**: persona 없이 workflow가 기대하는 사람 역할만 한다(질문에 답하고, 승인하거나 변경을 요청). 설계 수준
  atom도 묻는 gate에서 답한다. 숨은 테스트는 모른다(UAT runner와 분리).
- **아는 것**(task brief, 세션의 첫 메시지): original spec, agent spec, atom 목록(id, stage, visible/hidden,
  test-coupled, 문장). gold patch, test patch, 테스트 목록은 주지 않는다.
- **도구**: 읽기 전용 `read_file`, `grep`, `glob`(agent가 멈춘 동안 sandbox에서 읽기 명령만 실행), 그리고 검증되고
  기록되는 쓰기 도구 두 개: `answer_question`(답 칸 하나), `submit_review`(승인 또는 변경 요청). 코드를 바꿀 수
  없다.
- **질문 응답 유형**: `disclose`(hidden atom을 물음: 그 atom 전체를, test-coupled면 그대로), `already_given`(visible
  atom에 있음), `not_specified`(어떤 atom도 다루지 않음: "Not specified in the requirements; use your judgment."),
  `check_codebase`(기존 코드의 위치나 동작을 물음), `too_broad`(전부 알려 달라는 질문). `atom_ids`는 필수이고
  유형과 맞지 않으면 도구가 거절한다. `not_specified`는 별도 호출이 atom이 질문을 정하는지 다시 확인한다.
- **객관식**: atom과 정확히 맞는 선택지만 고르고, 아니면 Other에 올바른 내용을 쓴다. 명세에 없으면 Other에
  `not_specified` 문장을 쓴다(agent가 제안한 선택지를 대신 고르지 않는다).
- **리뷰**: atom과의 모순만 지적한다. 다루지 않은 것(누락)은 지적하지 않는다: 그러면 G8에서 질문 없이 모든 hidden
  atom을 넘겨주게 된다. 정정은 모순된 atom의 내용만 담는다.
- **workflow 단속 없음**: stage 건너뛰기나 형식은 Gate Router가 다룬다.

## 9. UAT runner

`aidlc_exp/uat.py`. `uat: on`인 C6에서 G9 승인 뒤 finish하면 돈다. LLM이 아니라 스크립트다.

1. agent workspace의 코드 patch(shadow snapshot의 diff, `aidlc-docs/` 제외)를 만든다.
2. rollout과 같은 태스크 이미지로 깨끗한 컨테이너를 띄우고 patch를 적용한다.
3. 태스크의 `tests/`를 `/tests`에 복사하고 `test.sh`를 그대로 돌린다. 판정(`reward.txt`)은 공식 채점과 같다.
4. 테스트별 결과를 형식에 따라 읽는다.

| 형식 | `tests/` | 실패한 테스트 |
| --- | --- | --- |
| SWE-bench Pro | `config.json`(fail_to_pass, pass_to_pass) | `output.json`의 테스트별 상태 |
| swe-feature feat (학습 세트) | `instance.json` | `reward.json`의 `f2p_failed`, `p2p_broken_tests`, 테스트별 실패 출력 |
| swe-feature bugfix (학습 세트) | `run_tests.sh` | `run_tests.log`에 없는 `pass_evidence_required.ere`의 통과 줄(fail/pass-to-pass 구분 없음) |

| level | agent가 받는 것 |
| --- | --- |
| L0 | 통과 또는 실패만 |
| L1 | 실패한 테스트 이름(형식에 구분이 있으면 fail-to-pass와 pass-to-pass로 나눔) |
| L2 | L1과 각 실패 테스트의 에러 메시지(짧은 발췌) |
| L3 | L1과 각 실패 테스트의 전체 실패 출력(긴 발췌, stack trace) |

실패하면 workflow를 다시 열지 않고 acceptance round로 넘어간다(`gate-router.md` 7.4절). 피드백은 `uat_rounds`(기본
3)회까지이고 resolve@0..k를 기록한다. 에러 메시지는 assertion과 기댓값을 드러내므로, 표준 해결률과 비교할 수 있는
것은 resolve@0뿐이다.

## 10. 지표

`python -m aidlc_exp.analysis.analyze <run>`.

| 지표 | 정의 |
| --- | --- |
| resolve@0 / resolve@k | 최종 저장소의 공식 판정(rLLM verifier). C6는 UAT 회차별 |
| 정보 회수율 | hidden atom 중 agent에 전달된 비율. stage label, 전달 경로, `hidden_kind`별 |
| 준수 | Gate Router의 turn별, stage별 준수 항목의 비율(`gate-router.md` 5절) |
| workflow 상태 | 이탈과 개입 뒤의 복귀 |
| clean stage | 건너뛰거나 합치거나 버리지 않았고, 리뷰나 스크립트로 승인되었고(자동 승인 제외), Code Generation 전에는 코드를 바꾸지 않은 stage |
| 비용 | agent step과 시간, simulator 호출과 토큰과 시간, UAT 회차 |
| 종료 | 각 rollout이 끝난 방식(`gate-router.md` 7.3절) |

학습 보상은 `resolved × (1 + α · compliance)` 형태로, 해결하지 못한 궤적은 준수와 관계없이 0이다.

## 11. Rollout 기록

rollout마다 `$RLLM_HOME/eval_results/aidlc/<run>/<condition>/rollouts/<task id>/attempt<k>-<시각>/`에 남는다. 같은
조건 디렉터리에 rLLM의 `episodes/`(공식 판정)도 저장된다.

| 파일 | 내용 |
| --- | --- |
| `events.jsonl` | turn, 라우팅, 회신 |
| `records/turn-<n>.json` | turn별 관찰, 기대·실제 stage, 이탈, 전이, 준수 항목, 회신, 전체 상태(`gate-router.md` 8절) |
| `ledger.jsonl` | disclosure ledger |
| `simulator.jsonl`, `simulator_transcript.json` | simulator 호출과 대화 |
| `aidlc-docs.tar.gz`, `final.patch` | workflow 문서와 최종 코드 patch |
| `uat/` | UAT 회차별 patch, verifier 출력, `result.json` |
| `summary.json` | 종료 사유, stage 기록, `at_end` 판정, 비용 |

`python -m aidlc_exp.show <dir>`로 이벤트를 읽는다.
