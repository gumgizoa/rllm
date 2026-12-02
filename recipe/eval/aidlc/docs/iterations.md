# AI-DLC SWE 반복 실험 기록

- 방식: 매 iteration마다 아직 쓰지 않은 태스크 묶음에 C1, C2, C6-L2를 돌린다. 결과를 확인하고 workflow 규칙, user-simulator, Gate Router를 고친 뒤 다음 묶음으로 간다. 모든 태스크가 한 번씩 iteration을 거치면, 확정된 설정으로 전체 135개를 한 번 더 돌린다(최종 실행).
- 묶음: `plan_iterations.py`가 저장소별로 고르게 나눴다(`out/iterations/plan.json`). 크기 6, 6, 6, 8, 8, 12, 16, 24, 32, 17. 반복이 끝나 스크립트와 계획 파일은 지웠고, 커밋 `738d28e1`에 있다(`rerun_overflow.py`, `config/qwen3_8-flash-next-nopreserve.yaml`도 같다).
- 동시 실행: 총 8개 이하(공유 모델 서버).
- 다음 iteration으로 넘어가는 조건: 인프라 오류 없음, gate 준수 개선 또는 유지, simulator 감사 정상, C1이 푸는데 AI-DLC 조건만 못 푸는 체계적 문제 없음(있으면 원인을 고친 뒤 넘어간다).
- 실패 원인 분류(`triage_failures.py`): AI-DLC 조건의 resolve rate가 C1보다 낮은 것 자체는 정상적인 결과일 수 있다(모델이 질문을 잘 못하거나 hidden 정보를 다 얻지 못하는 경우). C1은 풀었는데 C2나 C6 round 0이 못 푼 태스크, C2는 풀었는데 C6 round 0이 못 푼 태스크마다 로그로 dossier를 만들고 Opus가 원인을 분류한다:
  - 설정 결함(고친다): `workflow_defect`, `gate_router_defect`, `simulator_defect`, `hidden_spec_defect`
  - `budget`: workflow 오버헤드로 step이나 context를 다 써서 끝남(설정 검토 대상)
  - `natural_model_failure`: 설정은 의도대로 동작했고 모델이 못 함(유지한다. 측정하려는 효과)
  - C1은 못 풀고 AI-DLC 조건이 푼 태스크(workflow가 도운 경우)도 따로 적는다.
  - judge 판정은 사람이 근거를 확인한 뒤 수정 여부를 정한다.
- 비용: simulator 토큰(Claude Sonnet 5.5)과 감사 judge(Claude Opus 5.5)를 iteration마다 적는다. 대부분 prompt cache 읽기다.

## iteration 1 (2026-11-13, 태스크 6개)

- 설정: context 128K, condenser 96K, `reasoning_effort: medium`, 500 step, SDK 원래 FinishTool.
- 결과(해결/채점): C1 6/6, C2 5/5(1개 미완료로 중단), C6-L2 6/6(모두 UAT round 0 통과, hidden atom 회수 16/20).
- 관찰:
  - 실패한 태스크는 없다. 문제는 준수 쪽이다.
  - gate를 FinishTool로 끝냄: rollout의 40~50%.
  - 승인 한 번에 여러 단계를 몰아서 진행: C2 2건(한 건은 gate 5개 건너뜀).
  - question file 형식 오류로 돌려보냄: 2건(둘 다 agent가 고침).
- simulator 감사(Opus judge, 이전 본실행의 답 120개): C6의 실제 오류 약 60개 중 3건(놓친 공개 2, 잘못된 `already_given` 1). 감사 스크립트가 C2의 visible 처리를 잘못하던 버그를 고쳤다.
- simulator 비용: 호출 321회, 입력 11.8M 토큰(대부분 cache), 출력 0.08M.
- 고친 것:
  - simulator prompt: 간접적으로 답을 정하는 hidden atom도 공개, 애매함을 실제로 풀지 못하면 `already_given` 금지.
  - core-workflow: 승인 하나는 한 단계, gate에서는 finish 없이 메시지로 기다림.
  - audit 검사: 정확한 prefix 대신 지워진 줄 수.
  - 형식 오류로 돌려보낸 question file 보관.

## iteration 2 진행 중 바뀐 설정 (사용자 결정)

- 모델 서버 context 262144, sampling `recipe/eval/config/qwen3_8-flash-next.yaml`(`xhigh`).
- condenser 끔. context를 넘기면 `context_exceeded`로 끝내고 실패로 채점.
- `recipe/eval/config/openhands-sdk.yaml`과 같게: 250 step, FinishTool만, `strict_tool_calls: false`.
- FinishTool 설명: C1은 SDK 원래 설명, C2·C5·C6은 neutral 설명(`finish_tool: neutral`).
- 이전 설정으로 돌던 iteration 2 부분 결과(`out/runs/iter2-ctx128k-condenser/`, `out/runs/iter2-sdkfinish-partial/`)는 보관하다가 2026-11-16에 삭제했다.

## iteration 2 (2026-11-13, 태스크 6개: teleport, navidrome, NodeBB, qutebrowser, openlibrary, vuls)

- 설정: 위의 바뀐 설정. FinishTool은 C1 원래 설명, C2·C6 neutral.
- 결과(공식, 해결/채점): C1 6/6, C2 5/6, C6-L2 4/6(resolve@0 4/5).
- AI-DLC 실패 3건은 모두 `context_exceeded`(262K 초과)였고, 세 건 모두 저장된 최종 패치가 숨은 테스트를 통과했다(사후 UAT, `uat/posthoc-final/`):
  - C2 qutebrowser: Build and Test 승인 직후, finish 한 step 전에 넘침.
  - C6 qutebrowser: G7 승인 뒤 Code Generation 중에 넘침.
  - C6 NodeBB: 아래 UAT 버그 때문에 생긴 rework 루프에서 넘침.
- 넘친 시점의 prompt 구성(C2 qutebrowser, 마지막 step, vLLM `/tokenize`): 257,574 tokens. 과거 턴의 reasoning을 다시 보내는 데 47,636 tokens(18%)가 든다(reasoning을 빼면 209,938). 나머지는 도구 결과(규칙 파일 읽기 포함) 약 40%, 문서·코드 작성 인자 약 21%, terminal 명령 약 11%.
- 설정 결함으로 확인되어 고친 것:
  - UAT runner의 이미지 이름: rLLM은 태스크 이미지 이름을 소문자로 만드는데(`rllm/eval/_resolution.py`), UAT runner는 instance id를 그대로 써서 대문자가 들어간 NodeBB에서 docker가 실패했다. 이 오류가 "acceptance tests failed" 피드백으로 agent에게 가서 쓸데없는 rework 루프가 생겼다. 이미지 이름을 rLLM과 같은 식으로 만들고, UAT 자체가 실행되지 못하면(인프라 오류) 한 번 다시 시도하고, 그래도 안 되면 agent에게 실패로 알리지 않고 `uat_infra_error`로 끝낸다.
  - 감사 스크립트: 이미 공개된 hidden atom의 식별자를 리뷰에서 다시 쓰는 것을 leak으로 잘못 셌다(5건 모두 앞서 공개된 atom). 이미 받은 atom은 빼도록 고쳤다.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 86.7%, 묻지 않은 공개 0%, 틀린 내용 0%. 틀린 8건 중 6건은 visible atom이 답을 정하거나 선택지를 배제하는데 `not_specified`로 답한 경우(보수적 오류), 1건은 여러 부분으로 된 질문에서 hidden atom 부분 공개를 놓친 경우. `not_specified`는 어떤 atom도 답을 제약하지 않을 때만 쓰도록 prompt를 고쳤다.
- gate 준수: `finish_at_gate`가 rollout의 40~50%(iteration 1)에서 C2·C6 모두 17%로 줄었다(neutral 설명 효과). gate 건너뛰기(C6 navidrome 등)와 question file 없이 "파일에 적었다"고 한 경우(C6 2건, router가 바르게 돌려보냄)는 agent 준수 문제로 기록.
- hidden atom 회수: 24/32 = 75%(질문 19, 리뷰 5).
- simulator 비용: 호출 381회, 입력 16.4M 토큰(대부분 cache), 출력 0.1M.
- 열린 결정: context overflow(아래 보고 참고).

## iteration 3 (2026-11-13, 태스크 6개: NodeBB, ansible, flipt, teleport, openlibrary, navidrome)

- 설정: iteration 2와 같음(`reasoning_replay: all`, overflow = 실패).
- 결과(해결/채점): C1 5/6, C2 6/6, C6-L2 4/6(resolve@0 4/6).
- C1만 못 푼 태스크: flipt(C2가 품, workflow가 도운 경우).
- C6-L2 실패 2건(NodeBB, flipt): 둘 다 UAT round 0에서 실패했고, L2 피드백으로 rework하던 중 `context_exceeded`로 끝났다. overflow가 원인이 아니라 round 0 실패가 먼저다. triage(Opus) 판정은 둘 다 `natural_model_failure`:
  - NodeBB: 공개된 atom이 `pid:{pid}:backlinks` 형태를 가리켰는데 agent가 자기가 제안한 `post:{pid}:backlinks` 키를 유지함.
  - flipt: 필요한 hidden atom(F8, F9, D1)과 정확한 오류 메시지가 모두 공개됐는데, agent가 저장소의 `errs.ErrInvalidf` 대신 자체 오류 타입을 만들어 오류 값 비교가 실패함.
- 설정 결함: 없음.
- gate 준수: compliance score C2 94.7%, C6 94.1%. `finish_at_gate`는 C6 flipt 1건(4번). premature finish 1건(router nudge 후 복구).
- hidden atom 회수: 21/23 = 91.3%(질문 19, 리뷰 2). iteration 2의 75%보다 높다(not_specified prompt 수정 뒤).
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 96.7%(iteration 2: 86.7%), 묻지 않은 공개 0%, 틀린 내용 0%. 틀린 2건은 모두 ansible에서 visible atom R2가 입력 목록을 정하는데 `not_specified`로 답한 경우(보수적 오류, 정보 누출 없음). 규칙 검사의 forbidden word 1건은 flipt의 도메인 용어 "evaluation"이었다.
- simulator 비용: 호출 352회, 입력 12.9M 토큰(대부분 cache), 출력 0.09M.
- 고친 것(분석 도구만, 실험 설정은 그대로):
  - `analyze.py` `stages_approved`: UAT 실패 뒤 Code Generation으로 돌아가면 G8/G9 승인이 지워지는데, 이것을 승인 누락으로 세고 있었다. 한 번이라도 승인된 gate로 센다(harness가 `approved_ever`도 기록).
  - `audit_simulator.py`: 태스크 원래 spec에 나오는 단어(예: flipt "evaluation")는 forbidden word로 세지 않는다. `--judge 0`으로 다시 돌려도 이전 judge 결과를 지우지 않는다.
- 관찰: AI-DLC 실패 5건(iteration 2, 3) 모두 `context_exceeded`로 끝났다. iteration 2의 3건은 overflow 자체가 원인(패치는 사후 통과), iteration 3의 2건은 round 0 실패 뒤 rework 중 overflow. C6의 UAT rework 여력이 context에 막혀 있어 resolve@k(k≥1)가 거의 측정되지 않는다. `reasoning_replay: since_last_user` 결정은 계속 열려 있다.

## iteration 4 (2026-11-13, 태스크 8개: ansible, element-web, flipt, vuls, teleport, openlibrary, webclients, qutebrowser)

- 설정: iteration 3과 같음.
- 결과(해결/채점): C1 8/8, C2 7/8, C6-L2 6/8(UAT를 받은 6개는 모두 round 0 통과).
- AI-DLC 실패 3건 모두 `context_exceeded`, triage 판정은 3건 모두 `budget`:
  - C2 vuls: G7 승인 뒤 Code Generation/Build and Test 중 넘침(132 step). 저장된 패치는 숨은 테스트를 통과한다(사후 UAT, `uat/posthoc-final/`).
  - C6 vuls: G5 질문 단계(115 step)에서 넘침. 코드는 한 줄도 쓰지 못했다. Reverse Engineering 문서, question file 형식 오류 rework, G2/G3 반복이 context를 썼다.
  - C6 element-web: G7 승인 뒤 Code Generation 중 넘침(171 step). 패치가 미완성이라 사후 UAT 실패.
- 누적(iteration 2-4): AI-DLC rollout 40개 중 8개(20%)가 context를 넘었다. 그중 4개는 이미 숨은 테스트를 통과하는 패치를 갖고 있었다. step 한도(250)는 한 번도 묶이지 않았고 context(262K)가 실질 예산이다. 규칙 파일 전체가 약 134KB(약 33K tokens)라서 규칙 읽기만으로는 설명되지 않는다.
- 진단 보강(iteration 5부터 적용): runner가 turn마다 각 model call의 prompt token 수(`turn` 이벤트의 `prompt_tokens`)를 기록하고, 끝날 때 대화 전체를 `conversation.jsonl.gz`로 저장한다. 다음 overflow부터 무엇이 context를 채웠는지(reasoning, 도구 출력, 문서 작성) 정확히 나눌 수 있다.
- hidden atom 회수: 32/42 = 76.2%(질문 29, 리뷰 3).
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 95.0%, 묻지 않은 공개 1.7%(1건), 틀린 내용 0%.
  - 묻지 않은 공개 1건(webclients G6 Q2): F6(인스턴스당 한 번)의 해석을 물었는데 retry label을 언급했다는 이유로 hidden F4를 공개. 경계 사례로 기록.
  - 틀린 유형 2건: visible atom이 답을 정하는데 `not_specified`(iteration 2부터 계속 남는 보수적 오류).
  - 리뷰에서 다른 hidden atom 식별자 노출 1건(ansible G3): F4를 정정하면서 F4 원문에 들어 있는 D4의 식별자 `GALAXY_SERVER_ADDITIONAL`이 함께 나감. simulator는 규칙대로 F4 전체를 줬고, 원인은 atom끼리 겹치는 구조다. 135개 중 74개 태스크(183쌍)에서 hidden atom 본문이 다른 hidden atom의 식별자를 담고 있다(함수 이름 atom과 그 동작 atom처럼). 실제 사용자도 동작을 설명하면서 함수 이름을 말하므로 atom이나 prompt는 고치지 않는다. 대신 ledger에 `identifier_leak_atom_ids`(이름만 전달된 hidden atom)를 기록해 회수·누출 분석에서 볼 수 있게 했다.
- simulator 비용: 호출 472회, 입력 18.1M 토큰(대부분 cache), 출력 0.12M.

## iteration 5 (2026-11-14, 태스크 8개: NodeBB, element-web, flipt, vuls, openlibrary, navidrome, webclients, qutebrowser)

- 설정: iteration 4와 같음. runner가 처음으로 대화 전체(`conversation.jsonl.gz`)와 step별 prompt 크기를 남겼다.
- 결과(해결/채점): C1 8/8, C2 5/8, C6-L2 6/8(resolve@0 6/7).
- AI-DLC 실패 5건 모두 `context_exceeded`. 사후 UAT(최종 패치에 숨은 테스트):
  - C2 NodeBB: 통과. G9 승인 뒤 마지막 finish step에서 넘침.
  - C2 element-web: 통과. Build and Test 중 넘침.
  - C6 element-web: 통과. G9 승인 뒤 마지막 step에서 넘침.
  - C2 flipt: 실패. Code Generation 중 넘침(미완성).
  - C6 flipt: 실패. UAT round 0에서 build 실패(추측한 go 모듈 버전), rework 중 넘침.
- triage(수정 후): budget 4건, natural_model_failure 1건(C6 flipt). 처음 판정에서 judge가 사후 통과한 두 건을 natural_model_failure로 봤다. overflow 시 저장소를 base로 되돌려 채점한다는 사실과 사후 UAT 결과를 dossier에 넣지 않았기 때문이다. `triage_failures.py`가 이를 dossier에 넣도록 고쳤다.
- 누적(iteration 2-5): AI-DLC rollout 56개 중 13개 overflow, 그중 7개는 숨은 테스트를 통과하는 패치를 갖고 있었다.
- context 구성(`context_breakdown.py`, AI-DLC 16 rollout의 마지막 prompt, vLLM `/tokenize`): 지난 reasoning 23.9%, file_editor 인자 22.4%(그중 약 85%가 aidlc-docs 문서 작성, rollout당 약 43K tokens, 파일 약 25개), terminal 출력(코드 탐색) 15.5%, file_editor 결과 9.4%, 규칙 파일 읽기 6.9%, terminal 명령 5.4%, system 4.8%, aidlc-docs 읽기 4.4%. 성공한 AI-DLC rollout도 마지막 prompt가 160K-240K라 거의 모든 rollout이 한도 근처다. C1은 30K-105K.
- `reasoning_replay: since_last_user`의 효과 추정(같은 dump): rollout당 지난 reasoning 32K-80K tokens를 덜 보낸다. C1은 user 메시지가 하나뿐이라 영향이 없다.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 95.0%, 묻지 않은 공개 0%, 틀린 내용 0%.
- hidden atom 회수: 18/23 = 78.3%(질문 16, 리뷰 2).
- simulator 비용: 호출 471회, 입력 17.2M 토큰(대부분 cache), 출력 0.10M.
- 열린 결정(사용자): overflow 대응(`since_last_user`, 문서 경량화, 또는 현행 유지). 답을 받기 전까지는 현행 설정으로 iteration을 계속한다.

## 결정: context overflow 처리 (2026-11-14, 사용자)

- chat template 확인(vLLM `/tokenize`): Qwen3.8-Flash-Next 템플릿은 `preserve_thinking`을 지원하고 기본값이 true다. 지정하지 않으면 이전 assistant 턴의 reasoning을 모두 `<think>`로 다시 렌더링한다. `preserve_thinking: false`면 마지막 user 메시지 이전의 reasoning만 지운다. tool 결과는 last user로 치지 않아서 한 단계 안의 tool loop reasoning은 남는다. vLLM은 `reasoning_content` 필드를 무시하고, rLLM runner가 `reasoning`으로 복사해서 replay된다.
- 결정: iteration은 지금 설정(템플릿 기본값 = reasoning 보존, overflow = 실패) 그대로 끝까지 돌린다. 모든 iteration이 끝나면 iteration 2 이후 C2·C6에서 `context_exceeded`로 끝난 rollout만, 같은 태스크와 조건으로 `preserve_thinking: false`(`config/qwen3_8-flash-next-nopreserve.yaml`)를 써서 다시 돌린다. C1은 다시 돌리지 않는다.
- 도구: `rerun_overflow.py`(목록 출력, `--launch`로 실행), `run_condition.sh`의 `AIDLC_SAMPLING`. 서버가 이 옵션을 반영하는 것을 확인했다(같은 요청의 prompt가 37 → 29 tokens).
- iteration 5까지 대상: C2 5건, C6-L2 8건.

## iteration 6 (2026-11-14, 태스크 12개: idx 15, 80, 0, 116, 30, 130, 63, 120, 55, 88, 20, 74)

- 설정: iteration 5와 같음(템플릿 기본값 = reasoning 보존, overflow = 실패).
- 결과(해결/채점): C1 10/12, C2 9/12, C6-L2 6/12(UAT를 받은 6개는 모두 round 0 통과).
- AI-DLC 실패 9건 모두 `context_exceeded`(C2 3, C6-L2 6). 사후 UAT(최종 패치에 숨은 테스트):
  - 통과 7건: C2 ansible-40ade, C2 element-web, C6 NodeBB, C6 ansible-7e1a3, C6 vuls, C6 webclients. 대부분 G8(Code Generation) 승인 뒤 Build and Test 중(테스트 실행, audit 기록) 넘쳤다.
  - 실패 1건: C2 flipt(G8 뒤 넘침, F2P 5개 실패).
  - 빈 패치 2건: C6 ansible-40ade, C6 flipt. 둘 다 G5까지만 승인, 코드 작성 전에 넘침.
- triage: discordant 실패 5건 모두 `budget`(사후 통과). 설정 결함 아님.
- 누적(iteration 2-6): AI-DLC rollout 80개 중 22개 overflow, 그중 14개는 숨은 테스트를 통과하는 패치를 갖고 있었다. 재실행 대상(`rerun_overflow.py`)에 iteration 6의 9건이 추가된다.
- context 구성(AI-DLC rollout 평균): 지난 reasoning 25.0%, file_editor 인자 22.2%, terminal 결과(코드) 14.5%, file_editor 결과 8.4%, 규칙 읽기 7.3%, terminal 인자 5.8%, aidlc-docs 읽기 5.1%, system 5.0%. iteration 5와 거의 같다.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 98.3%, 묻지 않은 공개 0%, 틀린 내용 1.7%(1건).
  - 틀린 내용 1건(C2 element-web G6 Q4): atom에 없는 busy 상태 처리(추가 제출 무시)를 담은 선택지 A를 `already_given`으로 골랐다. `not_specified`가 맞다. 경계 사례로 기록.
- hidden atom 회수: 59/76 = 77.6%(질문 53, 리뷰 6).
- simulator 비용: 호출 686회(C2 351, C6 335), 입력 27.7M 토큰(대부분 cache), 출력 0.18M.
- 발견한 설정 결함과 수정(iteration 7부터 적용, runner 수정은 즉시):
  1. zombie runner를 살아 있다고 판단: C1 element-web에서 agent가 jest 전체를 돌리다 컨테이너 메모리(16GB)가 차서 OOM killer가 runner를 죽였다. sandbox의 PID 1(`sleep infinity`)이 자식을 거두지 않아 runner가 zombie로 남았고, harness의 `kill -0` 확인은 zombie도 살아 있다고 봐서 약 3시간 대기했다(4시간 budget이 끝나면 `agent_timeout`으로 잘못 기록될 상황). `harness.py`가 `/proc/<pid>/stat`의 상태를 읽어 zombie를 죽은 것으로 본다(`RUNNER_ALIVE`). 이 rollout은 sandbox의 `runner.pid`를 없는 pid로 바꿔 수정과 같은 동작(termination `error`, 그때까지의 패치로 채점)을 내게 했고, 결과는 해결(1.0)이다.
  2. `finish()`에서 conversation dump가 없으면 `[ -f ... ] && base64`가 exit 1을 내 예외가 났다(runner.log 저장과 정리 생략, 패치는 먼저 저장되어 채점 영향 없음). `if ...; then ...; fi`로 바꿨고 aidlc-docs tar도 같이 고쳤다.
  3. OOM이 runner를 고를 수 있음: 커널 로그에 runner 크기(약 600MB)의 python이 여러 번 OOM으로 죽었다. `runner.py`의 `protect_from_oom()`이 runner의 자식(terminal shell)에 `oom_score_adj` 1000을 준다(자손이 상속). 올리는 것은 권한이 필요 없다(runner 값을 낮추려면 CAP_SYS_RESOURCE 필요). 로컬에서 자식·손자 1000, runner 0을 확인했다.

## iteration 7 (2026-11-14, 태스크 16개: idx 3, 113, 32, 128, 66, 121, 53, 105, 13, 77, 5, 117, 27, 134, 71, 118)

- 설정: iteration 6과 같고 iteration 6에서 고친 세 결함(zombie 판정, `finish()` 예외, OOM 보호)이 모두 적용됐다. 모든 sandbox에서 runner `oom_score_adj` 0, terminal shell 1000을 확인했다. runner가 멈춘 사례는 없었다.
- 결과(해결/채점): C1 16/16, C2 12/16, C6-L2 9/16(UAT를 받은 10개 중 9개 round 0 통과, resolve@0 90%).
- AI-DLC 실패 11건 모두 `context_exceeded`(C2 4, C6-L2 7). 사후 UAT:
  - 통과 7건: C2 element-web-12162, C2 element-web-776ff, C2 qutebrowser-ff1c0, C6 NodeBB-7b8bf, C6 NodeBB-a5afa, C6 navidrome, C6 qutebrowser-70248.
  - 실패 2건: C6 vuls(UAT round 0 실패 뒤 rework 중 넘침, TestParse 출력 세부), C6 webclients(G7 직후 넘침, composer 미연결로 F2P 8개 실패).
  - 빈 패치 2건: C2 webclients(G6 질문 단계), C6 element-web-776ff(G4까지만 승인).
- triage: discordant 실패 11건 중 `budget` 10건, `natural_model_failure` 1건(C6 vuls). 설정 결함 아님.
- 누적(iteration 2-7): AI-DLC rollout 112개 중 33개 overflow, 그중 21개는 숨은 테스트를 통과하는 패치를 갖고 있었다.
- context 구성(AI-DLC rollout 평균): 지난 reasoning 24.0%, file_editor 인자 23.8%, terminal 결과(코드) 14.4%, file_editor 결과 10.4%, 규칙 읽기 6.9%. 이전 iteration과 같은 모양이다.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 96.7%, 묻지 않은 공개 0%, 틀린 내용 0%.
  - 틀린 유형 2건: atom이 다루지 않는 세부(빈 collection의 nil 여부, 앞뒤 공백)를 묻는 질문에 visible atom을 다시 설명하고 `already_given`으로 표기. 내용은 맞고 hidden 공개도 없다(iteration 2부터 남은 보수적 표기 오류와 같은 종류).
- hidden atom 회수: 55/73 = 75.3%(질문 50, 리뷰 5).
- simulator 비용: 호출 949회(C2 482, C6 467), 입력 38.8M 토큰(대부분 cache), 출력 0.26M.

## iteration 8 (2026-11-14, 태스크 24개)

- 설정: iteration 7과 같음.
- 결과(해결/채점): C1 20/24, C2 19/24, C6-L2 20/24(UAT를 받은 19개 중 18개 round 0 통과, resolve@0 94.7%).
- 처음으로 workflow가 도운 사례 2건(C1 실패, C2 또는 C6 해결): teleport-bb562, flipt-c1728.
- overflow 8건(C2 4, C6-L2 4). 사후 UAT: 통과 5건(C2 NodeBB, C2 element-web, C2 vuls, C6 element-web, C6 openlibrary), 실패 2건(C2 ansible, C6 navidrome), 빈 패치 1건(C6 ansible).
- 새 종료 유형 `premature finish (second)` 2건:
  - C2 qutebrowser: G6 단계에서 코드를 구현하고 끝났다고 finish, nudge 뒤 G6 승인을 받고도 G7 plan 없이 다시 finish. router의 END가 맞다(모델 행동). 패치는 해결(1.0).
  - C6 flipt-56a62: 설정 결함. 아래 참조. 패치는 해결(1.0)이나 UAT를 받지 못해 resolve@0 표본에서 빠졌다.
- triage: discordant 실패 6건 중 `budget` 3건, `natural_model_failure` 3건(C6 navidrome, C6 webclients, C2 qutebrowser).
- 누적(iteration 2-8): AI-DLC rollout 160개 중 41개 overflow, 그중 26개는 숨은 테스트를 통과하는 패치를 갖고 있었다.
- context 구성(평균): file_editor 인자 24.1%, 지난 reasoning 23.1%, terminal 결과(코드) 13.4%, file_editor 결과 10.5%, 규칙 읽기 7.6%.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 93.3%, 묻지 않은 공개 0%, 틀린 내용 1.7%(1건).
  - 틀린 유형 3건은 visible atom이 답을 정하는데 `not_specified`(보수적 오류).
  - 1건(+ 틀린 내용 1건): atom에 없는 세부를 담은 선택지를 `already_given`으로 고름(C2 webclients G2, C2 NodeBB G5). iteration 6에도 1건. prompt에 이미 "Pick a letter only if that option matches an atom exactly" 규칙이 있다. 판정 180개 중 3건(약 1.7%)이라 모델의 간헐적 규칙 위반으로 보고 prompt는 바꾸지 않았다(실험 도중 simulator 동작을 바꾸지 않기 위해서이기도 하다).
- hidden atom 회수: 95/110 = 86.4%(질문 86, 리뷰 9).
- simulator 비용: 호출 1391회(C2 683, C6 708), 입력 52.6M 토큰(대부분 cache), 출력 0.36M.
- 발견한 설정 결함과 수정(iteration 9부터 적용):
  - router의 완료 heading 패턴 불일치: G1-G6은 "X (stage) (is) complete"를 받는데 G7-G9는 "is"/"stage"를 허용하지 않았다. C6 flipt-56a62가 G8 승인 뒤 "Build and Test is complete ..."로 finish했는데 G9로 인식되지 않아 premature finish로 처리됐고(classifier는 승인 요청 문구가 없어 `other`), 두 번째 finish에서 run이 끝나 UAT를 받지 못했다. G7-G9 패턴을 G1-G6과 같은 형태로 바꿨다.
  - 검증: iteration 2-8의 모든 turn 메시지에 새 패턴을 다시 적용하면 판정이 바뀌는 메시지는 4개뿐이고 모두 Build and Test 단계의 "Build and Test is complete" 형태다. 2개는 classifier가 이미 G9로 보냈고, 2개(iteration 3 C6 flipt-cd2f3, iteration 8 C6 flipt-56a62)가 잘못 nudge된 사례다. 대표 메시지 10개(문장 중간 언급 같은 negative 포함)로 확인했다.

## iteration 9 (2026-11-15, 태스크 32개)

- 설정: iteration 8과 같고 router의 G7-G9 완료 패턴 수정이 적용됐다.
- 결과(해결/채점): C1 29/32, C2 27/32, C6-L2 22/32(UAT를 받은 22개 중 21개 round 0 통과, resolve@0 95.5%).
- workflow가 도운 사례 2건: ansible-c1f2d, ansible-de585(C1 실패, C2 또는 C6 해결).
- overflow 13건(C2 4, C6-L2 9). 사후 UAT: 통과 8건, 실패 4건(C2 teleport-7744f, C6 NodeBB-f1a80, C6 ansible-de585, C6 teleport-7744f), 빈 패치 1건(C2 NodeBB-f1a80).
- `premature finish (second)` 2건:
  - C6 openlibrary-4a5d2: G4 이후 "dummy", "placeholder"라는 메시지로 두 번 finish. 모델 행동.
  - C2 ansible-d2f80: 설정 결함(아래 1).
- triage: discordant 실패 14건 중 `budget` 9건, `natural_model_failure` 4건, `simulator_defect` 1건(C6 NodeBB-f1a80, 아래 2).
- 누적(iteration 2-9): AI-DLC rollout 224개 중 54개 overflow, 그중 34개는 숨은 테스트를 통과하는 패치를 갖고 있었다.
- context 구성(평균): file_editor 인자 24.4%, 지난 reasoning 22.9%, terminal 결과(코드) 13.8%, file_editor 결과 10.8%, 규칙 읽기 7.1%.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 91.7%, 묻지 않은 공개 0%, 틀린 내용 1.7%(1건, visible D1이 정한 interface를 `not_specified`로 답함). 놓친 공개 1건(teleport F2).
- hidden atom 회수: 123/152 = 80.9%(질문 108, 리뷰 15).
- simulator 비용: 호출 1923회(C2 954, C6 969), 입력 80.7M 토큰(대부분 cache), 출력 0.48M.
- 발견한 설정 결함과 수정(iteration 10 뒤 적용, 아래 iteration 10b에서 검증):
  1. G8 승인 뒤 gate 없는 finish를 premature로 처리: C2 ansible-d2f80이 G8 승인 뒤 "Workflow complete ... implemented and verified" 보고로 finish했는데 Build and Test 완료 heading이 없어 "workflow is not finished" nudge를 받았다(agent가 대응할 수 없는 메시지이고 C6에서는 UAT를 건너뛰게 된다). iteration 2-9에서 6개 rollout, 8회. G8 승인 뒤에는 Build and Test만 남으므로 `router.route()`가 그때의 finish를 G9 gate 제시로 처리한다(simulator가 G9 리뷰로 build-and-test 산출물을 보고 변경을 요청할 수 있다). G8 이전과 G9 이후의 처리는 그대로다. iteration 10부터 적용.
  2. simulator의 `not_specified` 오답: 감사 judge가 판정한 답 420개 중 유형 오류 26개, 그중 19개가 atom이 답을 정하는데 `not_specified`(visible 17, hidden 2)였다. 앞의 것은 agent에게 spec이 이미 정한 것을 "판단해서 하라"고 말하는 셈이고(C2에도 영향), 뒤의 것은 hidden 정보를 놓친다. prompt에는 이미 규칙이 있어 prompt 수정 대신 2차 확인을 넣었다: `not_specified` 답마다 별도의 stateless 호출(`check_not_specified`, 같은 Sonnet, effort high)이 atom 목록과 질문을 보고 답을 명시적으로 정하거나 선택지를 명시적으로 배제하는 atom을 찾는다. 찾으면 답을 tool error로 돌려보내 simulator가 다시 검토한다(최종 판단은 simulator, 유지하려면 `confirm_not_specified`). ledger에 `not_specified_check`를 남긴다.
     - 오프라인 검증(iteration 2-9 judge 판정 `not_specified` 288개): 처음 prompt는 judge 오답 17/19를 잡았지만 judge 정답 50/269도 flag했다(hidden atom 6, 대부분 추론으로만 이어지는 경우). "atom이 직접 말해야 하고 추론으로 이어지는 답은 세지 않는다"로 조인 뒤: judge 오답 11/19, judge 정답 18/269(hidden 2). 남은 18건도 대부분 "visible atom이 선택지를 배제하면 already_given"이라는 simulator 규칙에 맞는 flag였다(judge가 관대했던 경우).
     - triage가 simulator_defect로 본 NodeBB-f1a80 G2 Q6은 조인 check도 flag하지 않는다. 질문은 admin client의 filter 버튼, R4는 서버 쪽 copy filter에 관한 것이라 경계 사례로 본다.

## iteration 10 (2026-11-15, 태스크 17개: idx 11, 83, 56, 87, 26, 44, 89, 42, 95, 48, 96, 50, 39, 46, 40, 41, 47)

- 설정: iteration 9와 같고 router 수정(G8 승인 뒤 finish를 G9 제시로 처리)이 적용됐다. simulator의 `not_specified` 2차 확인은 eval 프로세스가 수정 전에 시작돼 적용되지 않았다(iteration 10b에서 검증).
- 결과(해결/채점): C1 14/17, C2 14/17, C6-L2 12/17(UAT를 받은 13개 중 12개 round 0 통과, resolve@0 92.3%).
- workflow가 도운 사례 3건: openlibrary-43144, ansible-eea46, flipt-2ce8a(C1 실패, C2 또는 C6 해결).
- overflow 7건(C2 2, C6-L2 5). 사후 UAT: 통과 4건(C6 flipt-2ca5d, C6 flipt-50717, C6 teleport-d6ffe, C6 openlibrary-0dc5b), 실패 3건(C2 ansible-eea46, C2 flipt-2ca5d, C6 openlibrary-7cbfb).
- `premature finish (second)` 1건: C2 openlibrary-7cbfb. turn 4와 turn 8에서 "34 tests pass", "모든 gate 승인" 보고로 finish했지만 코드 변경이 하나도 없다(빈 패치, G4 건너뜀, audit에 승인을 지어 넣음). router의 nudge와 END가 맞다(모델 행동).
- 그 밖의 premature nudge 2건(C6 flipt-50717: G4 뒤 finish, C6 teleport-d6ffe: G7 승인 뒤 Code Generation(G8) 제시 없이 finish)도 gate를 제시하지 않은 finish라 nudge가 맞다. G8 승인 뒤 finish 10여 건은 모두 수정대로 처리됐다.
- triage: discordant 실패 7건 중 `budget` 5건, `natural_model_failure` 2건(openlibrary-7cbfb의 C2 위 사례, C6는 공개된 D8의 column 이름을 패치가 따르지 않음).
- 누적(iteration 2-10): AI-DLC rollout 258개 중 61개 overflow, 그중 38개는 숨은 테스트를 통과하는 패치를 갖고 있었다.
- context 구성(평균): file_editor 인자 23.6%, 지난 reasoning 22.2%, terminal 결과(코드) 15.0%, file_editor 결과 11.1%, 규칙 읽기 7.1%.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 96.7%, 묻지 않은 공개 0%, 틀린 내용 0%. 틀린 유형 2건은 모두 hidden atom(C6 flipt-2eac0 F3, C6 openlibrary-7cbfb F6)이 답을 정하는데 `not_specified`로 답한 경우로, iteration 9 뒤 넣은 2차 확인이 겨냥하는 오류다.
- hidden atom 회수: 54/66 = 81.8%(질문 51, 리뷰 3).
- simulator 비용: 호출 993회(C2 493, C6 500), 입력 37.5M 토큰(대부분 cache), 출력 0.24M.
- 새 설정 결함: 없음.

## iteration 10b (2026-11-15, simulator 2차 확인 검증, 태스크 6개: idx 2, 68, 107, 29, 84, 73, C2와 C6-L2만)

- 태스크: 지난 감사에서 judge가 틀린 `not_specified`를 가장 많이 기록한 태스크.
- 설정: iteration 10 + simulator의 `not_specified` 2차 확인(`check_not_specified`).
- 결과: C2 6/6, C6-L2 4/6(UAT를 받은 4개 모두 round 0 통과). C6 overflow 1건(element-web-66d0b, 사후 UAT 통과), C6 `premature finish (second)` 1건(teleport-13304, 아래 설정 결함).
- 2차 확인 동작: `not_specified` 답 105개 확인, 5개(4.8%) flag. flag된 답 중 2개는 simulator가 다시 검토해 `already_given`으로 바꿨고(C2 NodeBB F7 "성공한 write 뒤에만 cache 무효화", C2 teleport F7 "정확한 prefix/suffix"; 둘 다 atom이 직접 정함), 3개는 `confirm_not_specified`로 유지했다(atom이 질문의 일부만 다루는 경우). 추가 비용은 호출당 입력 약 3K 토큰.
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 98.3%, 묻지 않은 공개 1.7%, 틀린 내용 1.7%.
  - 묻지 않은 공개 1건(C6 navidrome G2 Q2: D3를 공개하며 F2까지 덧붙임)은 첫 답의 `disclose`라 2차 확인과 무관하다.
  - 틀린 유형 1건(C6 navidrome G6 Q3)은 visible atom에서 추론으로만 이어지는 답이라 2차 확인이 의도대로 flag하지 않았다.
  - 2차 확인이 공개를 늘리지 않았다. 동작은 유지한다.
- 발견한 설정 결함과 수정(iteration 10c에서 검증):
  - 형식이 틀린 question file이 조용히 무시됨: router는 이번 turn에 바뀐 파일에서 비어 있는 `[Answer]:` 슬롯을 찾지만, `## Question <N>` heading이 없으면(`### Q1 - ...`, `## Question A`, `### QF-1`) 질문이 0개로 parse되어 QUESTION도 malformed도 아닌 채 넘어갔다. 그 결과 finish로 질문을 제시한 turn은 premature nudge를, message로 제시한 turn은 classifier의 "question in chat" 판정("질문을 question file에 써 달라", 이미 써 놓은 agent에게는 대응할 수 없는 메시지)을 받았다.
  - 영향: 저장된 aidlc-docs에서 빈 슬롯이 있는데 parse되는 질문이 없는 파일 13개, 8개 rollout(iteration 4 C2 flipt-dae02, 5 C2 flipt-3d5a3, 6 C6 element-web-6961c, 7 C2 element-web-12162, 8 C2/C6 teleport-bb562, 9 C2 teleport-7744f, 10b C6 teleport-13304). iteration 9 C2 teleport-7744f는 "question in chat"을 4 turn 연속 받은 뒤 overflow했고, iteration 10b C6 teleport-13304는 두 번째 finish에서 끝나 빈 패치였다.
  - 수정: 빈 `[Answer]:` 슬롯이 있는데 parse되는 질문이 없는 파일도 malformed question file로 돌려보낸다("no '## Question <N>' headings found; number each question with a heading such as '## Question 1', ..."). `audit.md`와 `aidlc-state.md`는 question file에서 제외했다(지난 모든 run에서 이 두 파일이 질문으로 parse된 적은 없다). 저장된 13개 파일은 모두 실제 질문을 담고 있었다. teleport-13304의 두 turn을 다시 routing하면 malformed VIOLATION(finish_at_gate)이 된다.

## iteration 10c (2026-11-15, router 수정 검증, 태스크 6개: idx 73, 58, 30, 82, 79, 27, C2와 C6-L2만)

- 태스크: 형식이 틀린 question file이 무시되던 rollout이 나온 태스크.
- 설정: iteration 10b + router의 형식 오류 question file 처리(heading 없는 파일을 malformed로 돌려보냄, `audit.md`/`aidlc-state.md` 제외). 이 설정을 동결한다.
- 결과: C2 4/6, C6-L2 4/6(UAT를 받은 4개 모두 round 0 통과). overflow 3건(C2 element-web-12162 사후 통과, C6 element-web-6961c 사후 통과, C6 teleport-7744f 사후 실패).
- 이번에는 agent가 모두 `## Question <N>` heading을 썼다. 저장된 aidlc-docs에 빈 슬롯이 있는데 parse되는 질문이 없는 파일은 없고, 새 분기는 실행되지 않았다(검증은 iteration 10b의 turn 재생으로 한정). 기존 형식 검사로 malformed가 2번(C2 teleport-7744f: 선택지 부족, C6 element-web-6961c: 마지막 선택지가 Other가 아님) 나왔고 두 agent 모두 다음 turn에 파일을 고쳐 QUESTION으로 넘어갔다. iteration 9에서 같은 태스크(C2 teleport-7744f)가 "question in chat"을 4 turn 받던 것과 대조된다.
- premature nudge 1건(C2 element-web-12162: G7 승인 뒤 "noop" finish)은 맞는 판정이고, agent는 다음 turn에 G8을 제시했다.
- simulator 2차 확인: `not_specified` 145개 확인, 20개(13.8%) flag. 9개를 바꿨고(`already_given` 7, `disclose` 2) 11개를 유지했다.
  - `disclose` 2건은 모두 놓쳤던 공개를 바로잡았다: C6 teleport-bb562 G5 Q3(cursor registry 구조를 묻는데 모든 선택지가 hidden F8 "buffer는 cursor를 강하게 참조하지 않는다"에 어긋남), C6 element-web-12162 G6 Q1(URL 검증 여부를 묻는데 R2가 `href`를 그대로 전달한다고 정함).
- simulator 감사(Opus judge, 답 60개): 응답 유형 정답 95.0%, 묻지 않은 공개 0%, 틀린 내용 0%.
  - 2차 확인이 만든 오류 1건: C2 element-web-6961c G6 Q6. check가 F2("type은 서버가 알린 type")를 fallback 배제로 읽어 `already_given`으로 바뀌었는데, judge는 F2가 `loginType`이 없는 경우를 다루지 않는다고 봤다. visible atom이라 hidden 정보는 새지 않는 경계 사례다.
  - 나머지 2건은 2차 확인과 무관하다(첫 답의 `already_given` 1건, hidden F10을 놓친 `not_specified` 1건: check가 flag하지 않음).
- 10b와 10c 종합: 2차 확인은 flag 25건 중 11건의 답을 바꿨고, judge 판정 120개 중 그로 인한 오류는 경계 사례 1건, 묻지 않은 공개는 0건이었다. 유지한다.
- 새 설정 결함: 없음. 반복을 마치고 설정을 동결한다.

## overflow 재실행 (2026-11-15 시작, `out/runs/overflow-rerun/`)

- 결정(2026-11-14)대로, 반복이 끝난 뒤 iteration 2 이후 C2/C6-L2에서 `context_exceeded`로 끝난 rollout을 `preserve_thinking: false`(`config/qwen3_8-flash-next-nopreserve.yaml`)로 다시 돌린다. C1은 제외.
- 대상: overflow rollout 65개(C2 23, C6-L2 42; iteration 10b/10c 포함). 같은 태스크가 여러 iteration에서 overflow한 경우는 한 번만 돌려 62개(C2 22, C6-L2 40). `rerun_overflow.py`가 `iter10b` 같은 이름도 받도록, 같은 태스크를 한 번만 launch하도록 고쳤다.
- 설정은 동결한 설정(iteration 10c)이다. 원래 rollout과는 `preserve_thinking` 외에 그 뒤의 router/simulator 수정도 다르다.

## 최종 full run (2026-11-16, `out/runs/final/`)

- 완료(2026-11-17 14:08 UTC): C1 128/135(94.8%), C2 108/135(80.0%), C6-L2 98/135(72.6%). 결과와 해석은 `results.md`에 있다.
- 사용자가 최대 동시성을 24로 올려 C1 4 + C2 8 + C6-L2 8 = 20(overflow 재실행 4와 합쳐 24)으로 시작했다(01:40 UTC).
- 약 2.9시간 뒤 C2/C6 rollout의 agent 시간이 이미 8000-10000초였다(iteration 중앙값 약 2200-2400초). vLLM `/metrics`: 서버마다 running 5, waiting 6-7(capacity), preemption 60여 회. 긴 context에서 KV cache가 서버당 약 5개 요청만 수용하므로 약 10개를 넘는 동시성은 총 처리량을 올리지 못하고 대기만 늘린다. agent 시간은 대기를 포함하므로 대부분의 rollout이 14400초 budget에 걸릴 상황이었다(부하로 인한 설정 artifact).
- 04:45 UTC에 중단하고(final run의 rLLM 프로세스와 sandbox 20개만 정리, overflow 재실행은 유지) `out/runs/aborted-final-concurrency20/`으로 옮겼다(뒤에 삭제). C1 2 + C2 4 + C6-L2 4 = 10으로 다시 시작했다. `run_full.sh` 기본값도 이 값으로 바꿨다.

## 결과물 정리 (2026-11-16)

- 삭제: 중단·smoke 실행(`aborted-*` 4개, `smoke`, `smoke2`), 초기 부분 실행 `main`(final로 대체), 이전 설정의 iteration 2 부분 결과 2개, `$RLLM_HOME/eval_results`의 이 실험 rLLM episode 사본 53개(29G; 판정은 조건별 로그에서 읽으므로 분석에 쓰이지 않는다), `__pycache__`.
- 유지: iteration 1-10c, overflow 재실행, final(진행 중; 그 rLLM 결과 디렉터리 포함), `data/atoms-v2`, subset 분류 결과.
- overflow 사후 UAT 스크립트를 `posthoc_overflow.py`로 저장소에 옮겼다(`experiment.md` 2장 4단계).

## proxy session affinity (2026-11-16 06:37 UTC, final run 진행 중 적용)

- 증상: final run(동시성 10)에서 agent step당 시간이 약 8.3초로 iteration(1.8-2.3초)의 약 4배, 처리량은 시간당 rollout 약 4개로 iteration(11-12개)의 절반 이하.
- 원인: `lb_proxy`가 요청마다 in-flight가 가장 적은 서버를 골라 같은 대화의 연속 step이 두 서버를 오갔다. step마다 전체 대화(100-250K 토큰)를 다시 보내므로, 직전 step을 처리하지 않은 서버는 prefix cache가 없어 전체를 다시 prefill한다. 2분 측정: 8007 prefix-cache hit 66%, 요청당 e2e 27초; 8008 hit 5%, e2e 117초, prefill 15.5초, 대기 17.3초. iteration 때부터 같은 구조였고 부하가 커지며 드러났다.
- 수정: 대화 단위 session affinity. 요청의 처음 두 message(system prompt, 첫 user message; 대화 안에서 바뀌지 않음)의 hash를 대화 key로 쓰고, 새 대화는 활성 대화 수가 적은 서버에 고정한다. message가 없는 요청(`/tokenize` 등)과 연결 오류 뒤의 재시도는 부하가 적은 서버로 간다. 1시간 쓰이지 않은 key는 잊는다. `/lb/stats`에 서버별 활성 대화 수를 더했다.
- 적용: proxy를 재시작했다(진행 중 요청은 OpenHands SDK의 재시도(최대 5회)로 다시 보내진다). 재시작 직후 13개 대화가 7/6으로 고정됐고 오류는 0건이다.
- 결과에 미치는 영향: 판정 방식과 모델 출력은 그대로이고 처리 속도만 달라진다. agent 시간 budget(14400초)은 부하에 따라 달라지는 벽시계 시간이므로, final run의 rollout들이 budget에 걸리는지 확인한다.
- 크기 가중 분배(07:08): 새 대화를 최근 15분 활성 대화의 요청 크기 합이 작은 서버로 보냈다. 측정 결과 두 서버 모두 hit 8-13%, 요청당 66-92초였다. 서버마다 활성 대화 요청이 약 3.7MB(약 1M 토큰)로 KV cache(770K 토큰)를 넘었다. 분배가 아니라 총 동시성이 문제다(앞의 98%는 한 서버에 대화가 4개뿐이었던 우연).
- 07:40 UTC에 final run을 다시 중단했다. 끝난 15개 rollout(budget에 걸린 것 없음)은 유지하고, 진행 중이던 10개 attempt 디렉터리를 지웠다. 남은 태스크(C1 127, C2 132, C6-L2 131)를 C1 2 + C2 3 + C6-L2 3 = 8(iteration과 같은 수준)로 다시 시작했다. 조건별 로그는 이어 쓴다(판정은 로그에서 읽는다). 첫 실행의 `rllm-<label>.json`은 `rllm-<label>-part1.json`으로 옮겼다.
- 고정 쏠림(10:37 UTC): 동시성 8에서도 서버 고정이 대화 시작 때만 정해져 한쪽으로 쏠렸다. 8008에서 요청 7개가 실행 중이었고 KV 80%, prefix-cache hit 5%였으며 대기와 preemption이 생겼다. 그동안 8007은 놀고 있었다. 수정: 고정된 대화의 서버가 다른 서버보다 in-flight 요청이 3개 이상 많으면 그 대화를 다른 서버로 옮긴다. 비용은 재 prefill 1회이고, 옮기면 차이가 2 줄어 다시 되돌아오지 않는다. `/lb/stats`에 `moves`를 더했다. proxy 재시작(PID 3910053) 직후 in-flight가 3/3으로 맞춰졌고 오류는 0건이다.
- 사고: final run의 sandbox를 지우며 이름 제외 목록으로 거른 탓에, 같은 host docker를 쓰는 다른 평가의 sandbox 4개(procrastinate-1117, fastmcp-2838, opentelemetry-collector-12454, argocd-operator-1553)를 지웠다. 되돌릴 수 없다. 앞으로 sandbox는 내 run의 진행 중 instance 이름으로만 골라 지운다.

### overflow 재실행 결과 (2026-11-16 완료)

- 대상 62개(C2 22, C6-L2 40), `preserve_thinking: false`, 동결 설정.
- C2: 해결 12/22(54.5%). 다시 overflow 7, step 상한 2, 정상 종료 13.
- C6-L2: 해결 25/40(62.5%), UAT를 받은 21개 중 round 0 통과 18(85.7%). 다시 overflow 13, step 상한 6, agent 시간 초과 2, UAT 통과 19.
- 다시 overflow한 비율 20/62(32%): 지난 reasoning을 빼도 context가 크게 줄지 않는 rollout이 많다(overflow 당시 context에서 reasoning 비중은 약 22-25%). context에서 벗어난 rollout 일부는 250 step 상한에 걸렸다(8건).
- 원래 rollout의 사후 UAT와 비교: C2는 원래 패치가 사후 통과한 14개 중 8개가 재실행에서 해결, 사후 실패·빈 패치였던 8개 중 4개가 해결. C6-L2는 사후 통과 24개 중 18개, 사후 실패·빈 패치 16개 중 7개가 해결.
- agent 시간 초과 2건은 재실행 후반에 겹친 final run(동시성 20)과 proxy affinity 이전의 부하 때문이다(부하 artifact; 해석에서 제외 대상).
- 동시성 8에서의 측정(재시작 25분 뒤, 5분 구간): 두 서버 모두 prefix-cache hit 98%, prefill 0.4초, 대기 0초, preemption 0. 5분 동안 요청 207개(동시성 10-11일 때 약 50개). agent step당 시간 C2 1.6초, C6-L2 1.4초로 iteration(1.8-2.3초)보다 빠르다.

## 결과물 정리 (2026-11-18)

- 문서를 `docs/`로 모았다. subset 선정의 방법(옛 `README.md`)과 결과(옛 `REPORT.md`)는 `docs/subset-selection.md` 하나로 합쳤고, 설계 당시 문서 세 개는 `docs/design/`에 그대로 두었다. 새 `README.md`가 전체 안내다.
- 지웠다(커밋 `738d28e1`에 있음): `plan_iterations.py`, `out/iterations/plan.json`, `rerun_overflow.py`, `config/qwen3_8-flash-next-nopreserve.yaml`, `config/aidlc-c5.yaml`과 harness의 `c5` 조건(돌리지 않았다. C6 round 0이 그 역할이다).
- 공용 함수(`.env` 읽기, 조건별 판정 로그 읽기, 경로)를 `common.py`로 모았다. 스크립트마다 따로 있던 사본을 지웠다.
- flipt-cd2f3 upstream 보고용 재실행(`out/claude-check`, `out/runs/claude-check-flipt`, `out/runs/pr132-check`)은 실험 산출물이 아니라서 `/workspace/contrib/replay/runs/`로 옮겼다.
- rollout 원본(`out/runs/<run>/<label>/`)은 디스크에만 두고 git에서 뺐다. 실행별 요약과 조건별 판정 로그는 git에 넣었다.

## hidden atom 재구성 atoms-v3 (2026-11-18 - 19)

방식과 결과는 `results.md` 2.8절. 진행 기록:

- 시범 1(NodeBB, ansible, flipt, navidrome)에서 고친 것:
  - LiteLLM이 마지막 message(tool 결과)에 cache_control을 넣어 API가 거부했다. system 지점과 Anthropic 자동 caching으로 바꿨다.
  - 질문이 답의 모양을 흘렸다("(nil)" 등). 후보 값, 예시, 예/아니오 형태를 금지했다.
  - Sonnet이 upstream 코드를 기억해 답했다(navidrome의 기본 키 문자열 등). 기억 규칙과 recall 표시를 넣었다. 자기 표시가 일관되지 않아(ansible D1이 회차에 따라 visible_spec으로 표시됨) 채점자가 근거가 답을 정하는지(supported)를 따로 판정하게 했다.
  - 같은 질문도 시도마다 답이 달랐다(flipt F5). 회차마다 2회 시도하고 하나라도 맞히면 인정한다.
  - 답 파일이 저장되지 않았다(heredoc 명령과 finish를 한 응답에서 호출). 파일 편집 도구로 쓰게 하고, 없으면 harness가 다시 요청한다.
- 시범 2(element-web, openlibrary, teleport, qutebrowser, vuls, webclients)는 새 문제 없이 통과했다(prompt 고정, 커밋 `15b7f3a7`).
- 전체 회차 1 뒤: 자기 표시 recall 때문에 감춤이 된 364개 중 관례로 정해지는 것이 많아, 자기 표시는 무시하고 근거만으로 판정하도록 바꿨다(`d42e3935`). 실행 중이던 회차 2를 멈추고 회차 1부터 다시 채점했다. 멈춘 회차 2의 sandbox 16개는 권한 문제로 사용자가 지웠다.
- 실수: 멈춘 회차 2의 rollout을 옮길 때 시각 패턴을 잘못 골라 새 회차 2의 rollout 10개까지 옮겨 실패시켰다. 그 10회를 다시 돌렸다.
- 버그: 남은 atom이 spec 재작성 뒤에도 spec에 남아 감춤이 비는 태스크를 끝내지 않고 질문 없는 probe를 돌렸다(vuls-7eb77). 바로 끝내도록 고쳤다. 회차 3에서도 atom을 더 알아낸 6개 태스크를 위해 최대 회차를 5로 늘렸다.
- `finalize` 시험에서: 다른 atom의 이름을 모두 중립 표현으로 바꾸니 atom 자신의 문자열(flipt F2의 오류 문구)과 위치(ansible D4)가 깨졌다. 단순 참조만 바꾸고 자기 내용에 포함된 이름은 의존 관계로 기록하게 했다. derivable 대조군의 이름은 바꾸지 않는다.

## 결과물 정리 (2026-11-19)

- 지웠다: 어떤 `state.json`도 참조하지 않는 probe rollout. recall 규칙 이전의 시범 1, 옛 채점 기준으로 돌린 시범 회차 2, 멈춘 회차 2.
- 분석 스크립트(`analyze.py`, `triage_failures.py`, `audit_simulator.py`, `atom_audit.py`)는 rollout의 `summary.json`에 기록된 `atoms_dir`에서 atom을 읽는다(`common.rollout_atoms_dir`). 기록이 없는 옛 rollout은 atoms-v2.

## workflow 간소화 검토와 정리 (2026-11-20)

- 사용자가 workflow 간소화(RE 한 문서, WP 축소, AD 한 문서, FD 중복 제거, G1 절 검사)를 머지한 뒤 전체를 검토했다. 고친 것: G1 절 매칭이 다른 절의 하위 제목을 그 절로 잡던 문제(상위 제목 우선), RE에 Package Diagram 절 추가(다이어그램은 AI-DLC의 일부로 유지; AD의 data flow 다이어그램도 유지), `workflow-changes.md`와 `error-handling.md`를 현재 구조에 맞춤(채팅 확인 대신 질문 파일, 깊이가 기록되는 위치, `.md` 백업).
- 질문 파일 형식(같은 날 추가 검토): 최종 실행에서 malformed question file 반려 76건 중 41건이 "no '## Question <N>' headings"였다. 원인은 둘이다. 규칙이 heading 형식을 규칙으로 쓰지 않고 예시에만 보여서 plan에서는 `### Design Question N` 같은 heading을 만들었고, guide의 clarification 템플릿(`## Contradiction 1` 아래 `### Clarification Question 1`)을 그대로 따른 파일은 parser가 몰라서 반려했다. `## Question 2b` 같은 하위 번호는 앞 질문에 합쳐져 "found 2 [Answer]: lines"로 반려됐다. 고친 것: 질문 종류를 셋으로 정의하고 한 파일에는 한 종류만 둔다. 질문 파일은 `## Question N`, plan은 `## Questions` 절 안의 `### Question N`, follow-up은 stage별 별도 파일 `*-clarification-questions.md`의 `## Contradiction N: ...` / `## Ambiguity N: ...` 절 안의 `### Clarification Question N`(질문 heading은 담는 heading보다 한 단계 아래). 번호는 파일 안에서 유일한 정수다. `qfile.py`는 파일 이름으로 종류를 정하고 heading level을 강제하며, 질문 블록을 같거나 높은 level의 다음 heading까지로 자르고, clarification 질문의 text에 상위 절을 넣는다(`check_not_specified`와 ledger가 쓴다). fenced code 안의 `[Answer]:`는 무시한다. plan 절 이름은 "Questions"라는 단어만 보고(`## Design Questions` 허용), AD/FD 규칙에 plan 골격을 넣었다. 지난 실행 파일로 재생한 결과: 최종 실행에서 통과한 805개 중 580개 통과, 225개 반려(200개는 plan에서 `## Question N`을 쓴 파일로 골격이 없던 때의 형식, 11개는 질문 절 밖, 9개는 clarification 파일에 일반 `Question N`, 3개는 `2b` 번호, 2개는 기타). 반려됐던 74개 중 5개가 새로 통과했고 다섯 모두 guide의 clarification 템플릿을 따른 파일이다. 나머지 69개는 여전히 반려된다(사유가 heading 형식이면 기대 heading을 메시지에 적는다).
- 수정 전 규칙으로 돌린 실행(iter1 - iter10c, final, overflow-rerun)을 `out/archive/workflow-2026-11-17/runs/`로 옮겼다. atoms-v3 probe 실행은 뒤에 `out/probe-runs/atoms-v3/`로 옮겼다(아래).
- 새 실험 준비: c2/c6의 기본 atom을 atoms-v3로 바꾸고 `config/aidlc-c6-v3.yaml`을 지웠다(`aidlc-c6.yaml`에 `atoms_dir: data/atoms-v2`를 주면 atoms-v2). `run_full.sh`는 세 조건 모두 atoms-v3의 106개 태스크로 돌린다(106개의 `original_spec.md`는 v2와 같아 C1, C2도 그대로 비교된다). probe 실행(`probe`, 시범 `pilot`, `pilot2`)은 `out/probe-runs/atoms-v3/`로 옮겨 `out/runs/`에는 새 실험만 남긴다(`run_condition.sh`의 `AIDLC_RUNS_ROOT`, `build_atoms_v3.py --run` 기본 `probe`).
