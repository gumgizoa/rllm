# AI-DLC SWE 실험: user-simulator + openhands-sdk

- 설계: `design/experiment-design-v0.md`(설계 결정), `design/user-simulator-prompt-v0.md`(simulator prompt 초안), `design/task-brief-example-flipt.md`(task brief 예시). 설계 당시 문서이고, 구현과 달라진 점은 4장에 있다.
- 대상: `subset-ids-feat.txt`의 Feature 개발 태스크 135개(`subset-selection.md`). rLLM에는 `swebenchpro_v2_feat`로 등록했다(`subset-selection.md` 5장).
- 이 문서는 구현과 실행 방법, 설계 문서와 달라진 점을 적는다. 결과는 `results.md`, 반복 과정은 `iterations.md`에 있다. 경로는 `recipe/eval/aidlc/` 기준이다.

## 1. 구성

| 경로 | 내용 |
| --- | --- |
| `atoms/build_atoms.py` | spec 불완전화 파이프라인(설계 5장). 출력: `data/atoms-v2/<id>/` |
| `rules/` | AI-DLC SWE 규칙(v1.0.1을 수정). 변경 목록: `rules/CHANGES-FROM-V1.md` |
| `aidlc_exp/harness.py` | rLLM harness. `openhands-sdk` harness를 상속하고 `run()`만 바꾼다(orchestrator). 조건 c1, c2, c6, probe(atoms-v3용, 읽기 전용 한 턴). c2/c6의 atom은 `atoms_dir`(기본 `data/atoms-v3`, `data/atoms-v2` = atoms-v2) |
| `aidlc_exp/runner.py` | sandbox 안에서 대화를 턴 단위로 돌리는 runner. 턴이 끝날 때마다 host의 답을 기다린다 |
| `aidlc_exp/router.py`, `workflow.py`, `compliance.py`, `judge.py` | Gate Router(2026-11-22부터 `docs/design/router-redesign.md`): 턴의 정적 관찰, stage 상태 기계(기대·실제 stage, 이탈, 개입), stage별 준수 항목, stage judge. 그 전에는 설계 7장 규칙 1~7(`router.py` 하나) |
| `aidlc_exp/qfile.py` | question file 파싱, 형식 검사, 답 쓰기 |
| `aidlc_exp/simulator.py` | user-simulator(설계 8장, system prompt는 `SYSTEM_PROMPT`). 2026-12-02부터 `litellm.completion`(OpenAI 형식)으로 부르고, 모델은 `sim_model`, 요청 설정은 `sim_sampling`(`config/sim-*.yaml`). Claude 5.x는 `recipe/eval/patches/litellm-1.83.0-claude-5.patch`가 필요하다. 그 전에는 Anthropic SDK를 직접 썼고, vLLM simulator는 `sim_openai.py`로 변환했다 |
| `aidlc_exp/uat.py` | UAT runner(설계 9장), 피드백 L0~L3 |
| `archive/lb_proxy.py` | agent 모델의 두 포트에 요청을 나누는 proxy (대화 단위 session affinity, in-flight 차이 3 이상이면 대화를 옮김) |
| `aidlc_exp/show.py` | rollout 이벤트 로그 보기 |
| `config/aidlc-<cond>.yaml` | 조건별 agent kwargs(c1, c2, c6). sampling은 `recipe/eval/config/qwen3_8-flash-next.yaml` |
| `scripts/run_condition.sh`, `scripts/run_full.sh` | 조건 하나를 `rllm eval`로 실행 / 세 조건을 함께 실행 |
| `aidlc_exp/common.py` | 공용 경로와 로딩(태스크, 조건별 판정 로그, `.env`) |
| `analysis/analyze.py` | 집계(resolve rate, McNemar, compliance, 정보 회수율, 비용) |
| `analysis/posthoc_overflow.py` | context 초과 rollout의 마지막 patch를 UAT로 사후 채점 |
| `analysis/context_breakdown.py` | 대화 context의 구성(토큰) 분석 |
| `analysis/triage_failures.py` | 짝 비교에서 갈린 실패의 원인 분류(Opus judge) |
| `analysis/audit_simulator.py` | simulator 감사(규칙 검사, Opus judge) |
| `atoms/build_atoms_v3.py`, `config/atom-probe.yaml`, `config/litellm-claude.yaml` | hidden atom 재구성(atoms-v3): 태스크 컨테이너에서 Sonnet probe, 반복, C6용 atom 작성(`finalize`). probe 실행은 `out/probe-runs/atoms-v3/`(`run_condition.sh`의 `AIDLC_RUNS_ROOT`) |
| `atoms/atom_audit.py` | hidden atom 감사: 전달 여부, patch 반영, 출처, 저장소에서 알아낼 수 있는지(Opus judge) |
| `atoms/build_atoms_384.py`, `atoms/atoms384_*.sh` | swe-feature 384 세트: dataset 등록, bugfix C2 atom, feat atoms-v2, C2 파일, 검사 |
| `scripts/run_384.sh` | 384 세트 추론(C6 206, C2 178, UAT 없음) |
| `datasets/` | 태스크 세트별 선정 스크립트와 목록(`swebench_pro_feat/`, `swe_feature_384/`) |
| `data/`, `results/` | atom 세트 / 실행별 분석 보고서와 판정 로그 |

## 2. 실행

```bash
cd /workspace/rllm
export RLLM_HOME=/data/MMI/eungizoa/rllm-home
A=recipe/eval/aidlc

# 1) spec 불완전화 (Claude Opus 5.5 + 검증은 Qwen agent 모델)
python -m aidlc_exp.atoms.build_atoms --concurrency 24
python -m aidlc_exp.atoms.build_atoms --reconcile

# 2) agent 모델 proxy (두 vLLM 포트)
(cd $A && mkdir -p out/logs && nohup ../../../.venv/bin/python archive/lb_proxy.py --listen 0.0.0.0:18000 \
    --upstream http://27.122.129.133:8007 --upstream http://27.122.129.133:8008 > out/logs/lb_proxy.log 2>&1 &)

# 3) 세 조건을 같은 시간대에 함께 실행 (같은 부하를 받게 한다; 기본 동시성 C1 2 + C2 3 + C6-L2 3; 서버 KV cache에 긴 대화가 약 8개만 들어간다)
#    태스크는 atoms-v3의 106개(data/atoms-v3/c6-task-indices.txt). AIDLC_TASK_INDICES로 바꾼다(빈 값 = 135개 전부)
$A/scripts/run_full.sh final

# 4) 집계와 사후 분석 (작업 디렉터리 $A)
python -m aidlc_exp.analysis.analyze final --md out/runs/final/report.md
python -m aidlc_exp.analysis.posthoc_overflow final   # overflow rollout 패치의 사후 UAT
python -m aidlc_exp.analysis.triage_failures final
python -m aidlc_exp.analysis.audit_simulator final --judge 60
python -m aidlc_exp.analysis.context_breakdown final
python -m aidlc_exp.atoms.atom_audit final --all
```

- rollout마다 로그가 `out/runs/<run>/<label>/<instance_id>/attempt<k>-<시각>/`에 남는다: `events.jsonl`(턴, 라우팅, 답), `records/turn-<n>.json`(2026-11-22부터: 턴마다 관찰, 기대·실제 stage, 이탈, 전이, 준수 항목, 답, 전체 상태), `ledger.jsonl`(disclosure ledger), `simulator.jsonl`과 `simulator_transcript.json`, `aidlc-docs.tar.gz`, `final.patch`, `uat/`, `summary.json`.
- `python -m aidlc_exp.show <dir>`(작업 디렉터리 `recipe/eval/aidlc/`)로 이벤트를 읽는다.

## 3. 동작

한 rollout의 흐름:

1. harness가 sandbox에 규칙(`/opt/aidlc-swe/`), runner, 지시문을 올리고, 저장소 밖(`/opt/aidlc-orch/shadow.git`)에 shadow git을 만든다. 턴마다 이 git으로 workspace를 snapshot하고 diff를 낸다. `--hide-git-history`가 만든 `/app/.git`은 건드리지 않는다.
2. runner가 첫 user message(지시문)를 보내고 agent 턴을 돌린다. 턴이 끝나면(도구 호출 없는 답, FinishTool, step 상한, stuck, error) `turn-<n>.json`을 쓰고 답을 기다린다.
3. host의 Gate Router가 턴 끝을 분류하고 답을 만든다. 2026-11-22부터는 `docs/design/router-redesign.md`의 상태 기계다: 바뀐 파일의 stage와 질문 파일은 정적으로 보고, 승인 요청의 stage와 gate 밖에서 사용자를 기다린 turn(`awaiting_user`, 2026-11-26 전에는 chat 질문)은 매 turn judge(Qwen3.8 Flash Next, 관찰만)가 정한다(2026-11-23부터; 그 전에는 정적 신호가 불분명할 때만 Sonnet judge). 2026-11-26부터 질문은 각 stage rule 파일이 정한 질문 파일 7개에만 쓰고(RE와 BT는 질문하지 않음; WP는 2026-11-27에 RA로 통합), 그 밖의 곳에 쓴 질문은 정답 경로를 알려 주지 않고 되돌려 보낸다(design 4.6절). 2026-11-23에는 judge 8008, 에이전트 8007이었고, 2026-11-24부터는 judge가 8007, 에이전트는 `lb_proxy` :18000을 거쳐 8007과 실험 host의 로컬 vLLM(GPU 4장, 8007과 같은 설정)을 나눠 쓴다. 기대 stage보다 앞의 미승인 stage는 이탈(skipped, merged, abandoned)로 기록하고, `intervention: on`이면 skip fallback, state fallback, finish warning을 보낸다. 리뷰 때 산출물이 없거나 rule이 요구하는 섹션이 빠지면 simulator 판단과 관계없이 스크립트 변경 요청을 붙인다(design 4.5절). 메시지가 없는 `aidlc-docs/` 문서를 언급하면 그 사실을 알려 준다. 리뷰는 stage당 3회, gate 없는 finish는 off에서 종료(`finish_early`), 진척 없는 턴 3회면 `stalled`. 아래는 그 전(최종 실행까지)의 규칙이다.
   - QUESTION: question file 형식 검사를 통과하면 simulator가 `answer_question`으로 답한다. 형식은 파일 이름으로 정해지는 세 종류다(질문 파일 `## Question N`, plan `*-plan.md`의 질문 절 안 `### Question N`, follow-up `*-clarification-questions.md`의 Contradiction/Ambiguity 절 안 `### Clarification Question N`; 2026-11-20부터, 그 전에는 `Question N` heading만 level 2-4로 받았다). 답은 host가 파일의 `[Answer]:` 줄에 쓰고, agent에게는 "I've filled in the answers in ..."를 보낸다.
   - APPROVAL: G1(Reverse Engineering)은 스크립트가 `codebase-analysis.md`의 절을 검사한다(2026-11-20부터; 그 전에는 필수 파일 7개의 존재). 나머지는 simulator가 `submit_review`로 검토한다. G8, G9에는 코드 diff가 함께 간다.
   - VIOLATION: 고정 문구로 돌려보낸다(채팅 질문, 형식 오류, agent가 채운 답 칸, 이른 finish 1회).
   - UNKNOWN: 메시지에 검토 경로가 있으면 그 gate의 APPROVAL로 본다. 없으면 Claude 분류기가 정한다.
   - UAT(C6): Build & Test 승인 뒤 finish하면 UAT runner가 깨끗한 컨테이너에서 v2 `test.sh`를 돌린다. 실패하면 피드백을 보내고 G8, G9 승인을 되돌린다(Code Generation으로 복귀). 2026-11-29부터는 workflow를 다시 열지 않는다: 에이전트는 코드를 고치고 `acceptance-round-[N].md`를 쓴 뒤 finish로 제출하며, 그 밖의 `aidlc-docs/` 변경은 되돌린다. gate, 질문, simulator가 없다(`docs/design/router-redesign.md` 7.4절). 같은 날부터 Code Generation은 질문하지 않는다(질문 파일은 RA, AD, FD의 6개).
4. 끝나면 `aidlc-docs/`를 host로 복사하고 저장소에서 지운다. 그다음 rLLM verifier가 코드만 채점한다.

## 4. 설계 문서와 달라진 점

| 항목 | 설계 | 구현 | 이유 |
| --- | --- | --- | --- |
| simulator harness | Claude Code headless(`claude -p`) + MCP 서버 | Claude Messages API + client 쪽 tool loop. 세션 = 태스크별 message history | 사용자 지정(Claude API). 도구 검증과 ledger를 같은 프로세스에서 처리하고, 실험 중 CLI 프로세스와 MCP 서버 수백 개를 띄우지 않는다. read-only 도구는 sandbox에서 읽기 명령만 실행하므로 코드 수정이 구조적으로 불가능하다는 성질은 같다 |
| simulator 모델 | top-tier(Claude 또는 GPT) | Claude Sonnet 5.5, adaptive thinking, effort high | 규칙 준수와 근거 대조 작업이고 모든 답이 도구 검증을 거친다. Opus보다 빠르고 저렴해 동시 실행에 유리하다. 품질은 ledger 자동 검사로 확인한다 |
| C5 | 별도 조건 | 따로 돌리지 않는다(harness에도 없음). C6 rollout의 UAT 0회차(첫 finish 시점) 판정 = resolve@0 | 설계상 C6의 resolve@0은 C5와 같아야 한다. 같은 궤적을 두 번 돌리지 않는다 |
| G1 검사 | 스크립트 형식 검사: 필수 파일과 절(section) | 필수 파일 7개가 있고 각각 40자 이상인지만 본다(`router.check_reverse_engineering`). 절은 검사하지 않는다 | 구현 누락. 최종 실행에서 G1 반려는 270개 중 1건이다. 최종 실행 뒤(2026-11-20) RE 문서를 `codebase-analysis.md` 하나로 바꾸고 절 검사를 넣었다: 9개 절이 모두 있는가(제목은 대소문자, 번호, `&`, 복수형을 무시하고 느슨하게 맞춘다), 내용이 꼭 있어야 하는 5개 절이 비었거나 템플릿 그대로인가. 경로 존재, 상위 디렉터리, 테스트 명령, backtick은 오탐으로 turn을 낭비할 위험이 커서 검사하지 않는다 |
| 추론 가능 여부(불완전화) | 보이는 atom만으로 추론 가능한가, 저장소는 보지 않음 | 설계대로 | 설계의 한계로 드러났다: hidden atom의 상당수를 저장소와 관례로 알아낼 수 있었다(`results.md` 2.6절) |
| 검증 모델(불완전화) | 다른 계열 모델 | Qwen3.8-Flash-Next(agent 모델) | 사용 가능한 다른 계열 모델. leak 판정은 agent 모델이 직접 복원할 수 있는지를 묻는 셈이라 목적에도 맞다 |
| 검증 실패 처리 | 계속 실패하면 태스크 제외 | 재작성 2회 후에도 새는 hidden atom은 visible로 되돌린다. rewrite에서 사라진 visible atom은 hidden(`lost_in_rewrite`)으로 표시한다. 회수율은 hiding rule이 고른 atom(`selected_hidden`)만 센다 | 태스크 수를 줄이지 않고 라벨을 실제 agent spec과 맞춘다 |
| identifier 소유 | 명시 없음 | atom마다 `own_identifiers`(그 atom이 정의하는 이름) | 공유되는 이름(예: visible 설정 키)을 leak으로 잘못 잡지 않는다 |
| 질문 파일 | `*-questions.md` | `aidlc-docs/` 아래 `[Answer]:` 줄이 있는 모든 md | v1의 Application Design, Functional Design은 질문을 plan 파일에 넣는다 |
| 답 표기 | `[Answer]: C — text` | `[Answer]: C - text` | 문서 규칙(em dash 금지) |
| G7 완료 메시지 | `# … Complete` 마커 | `# 📝 Code Generation Plan Complete - main`을 규칙에 추가 | v1의 Part 1에는 고정 완료 메시지가 없다 |
| 검토 반복 상한 | 미정 | gate마다 4회. 넘으면 자동 승인하고 기록(2026-11-22부터 stage마다 3회, 자동 승인은 준수 지표의 승인으로 세지 않음) | 무한 반복 방지 |
| 예산 | 같은 step, 시간 예산(v2 기본 50분) | 모든 조건: 250 step(`recipe/eval/config/openhands-sdk.yaml`과 같음, 구속 조건), agent 시간 4시간(simulator·UAT 시간 제외, 폭주 방지용), condenser 없음(context를 넘기면 그 시점에 끝내고 실패로 채점), sampling은 `recipe/eval/config/qwen3_8-flash-next.yaml`(`reasoning_effort: xhigh`, thinking on, `max_tokens` 없음) | 공유 vLLM 서버의 처리량은 동시 실행 수와 무관하게 약 0.9 step/s로 포화된다. 동시 60개에서 AI-DLC step 하나가 약 75초(가벼운 부하에서는 8~10초)라, 3600초 상한이면 workflow rollout 대부분이 부하 때문에 시간 초과가 된다(첫 본실행을 이 이유로 중단). 그래서 부하와 무관한 step 예산을 구속 조건으로 둔다. condenser는 끈다: 요약이 workflow 규칙과 이전 답을 지워 결과를 흐리게 하므로, 모델 context(서버 설정)를 넘긴 rollout은 그 시점의 패치를 기록만 하고 저장소를 base로 되돌려 실패로 채점한다(`context_exceeded`). 이 서버는 SDK 기본값 `high`를 거부한다(`low/medium/xhigh`); 서버 기본값 `xhigh`로 고정한 공용 설정을 쓴다 |
| C1 | plain OpenHands | 같은 harness의 `c1` 모드(한 턴, workflow 없음) | runner, 도구, condenser를 조건 간에 같게 둔다 |
| gate에서의 finish | FinishAction은 규칙 1~2로만 처리(Build & Test 전이면 premature, 두 번째에 종료) | finish 메시지가 gate를 제시하면(완료 메시지, question file, 분류기가 승인 요청으로 판정) 그 gate로 처리하고 `finish_at_gate` 위반으로 기록한다. gate가 없는 finish만 premature로 센다 | smoke test에서 agent가 모든 gate를 FinishTool로 끝냈다(SDK의 FinishTool 설명이 "정보가 필요하면 finish"라고 한다. 설계 6장이 예상한 충돌). 규칙대로면 두 번째 gate에서 코드 없이 끝나, tax가 workflow가 아니라 도구 설명을 재게 된다. 첫 smoke에서는 premature nudge("continue") 뒤 agent가 남은 단계를 gate 없이 한 턴에 몰아서 끝냈다. 2026-11-22부터(`router-redesign.md`): gate를 제시한 finish는 그 gate로 처리하고 on에서만 warning을 붙인다. gate 없는 finish는 off에서 종료, on에서 fallback(강제 종료 없음, 횟수 기록) |

## 5. 실행 인프라에서 겪은 문제와 대응

| 문제 | 대응 |
| --- | --- |
| 세 조건을 같은 초에 띄우면 rLLM 결과 디렉터리(`<dataset>_<model>_<시각>`)가 겹쳐 episode 파일(태스크 index로 이름 붙음)이 서로 덮어써진다 | 조건마다 4초 간격으로 띄운다. 판정은 조건별 로그의 `Rollout completed. Rewards:` 줄에서 읽는다(`analyze.py`) |
| 중단한 실행의 rLLM 프로세스가 살아남아 실험이 두 벌 돌았고(모델 요청 177개 동시), 서버 연결이 끊겨 rollout이 끝났다 | 프로세스를 PID로 정리하고 다시 시작했다 |
| 부하가 높으면 SDK가 300초에 요청을 포기하고 다시 보내, 버려진 요청이 서버에 쌓인다 | 모든 조건에서 LLM timeout 900초. proxy는 클라이언트가 끊으면 upstream 요청도 닫고(`handler_cancellation`), 응답 전에 끊긴 keep-alive 연결은 새 연결로 다시 보낸다 |
| SDK 재시도를 넘긴 일시적 서버 오류(502, 연결 끊김)가 rollout을 끝냈다 | runner가 같은 턴을 최대 3회 이어서 돌린다(대화 상태 유지). 턴 기록의 `infra_retries`에 남는다 |
| 동시 rollout 72개에서 step당 75~150초 | 동시성을 낮췄다. 긴 대화(100-260K 토큰)는 서버 KV cache(약 770K 토큰)에 서버당 약 4개만 들어가, 동시성 10을 넘으면 prefix cache가 서로를 밀어내고 step마다 전체를 다시 prefill한다. 최종 실행은 C1 2 + C2 3 + C6-L2 3 = 8(prefix-cache hit 98%) |
| 대화의 step이 두 서버를 오가며 prefix cache를 잃음 | proxy에 대화 단위 session affinity, in-flight 차이가 3 이상이면 대화를 옮김(`iterations.md`, proxy 절) |

## 6. FinishTool 설명 (선택 옵션)

- openhands-sdk의 FinishTool 설명은 "정보가 부족하면 finish하고 후속 질문을 finish 메시지에 넣어라"라고 한다. AI-DLC의 gate(도구 호출 없는 메시지로 턴을 끝내고 사용자 답을 기다림)와 충돌하고, iteration 1에서 rollout의 40~60%가 gate를 finish로 끝냈다.
- `--agent-kwargs finish_tool=neutral`(또는 config의 `finish_tool: neutral`)은 같은 도구(이름 `finish`, `FinishAction`)의 설명만 `runner.NEUTRAL_FINISH_DESCRIPTION`으로 바꾼다: "요청받은 일 전체가 끝났을 때만 호출(승인 단계가 있는 workflow라면 마지막 단계가 승인된 뒤), 질문·검토·승인 요청·답 기다리기에는 쓰지 말고 도구 없는 메시지를 보낼 것, 호출 뒤에도 사용자가 (예: 인수 피드백으로) 답할 수 있음". core-workflow의 Finish Rule과 같은 기준이다. 기본값 `sdk`는 원래 설명이다.
- 쓰려면 C1을 포함한 모든 조건에 같이 적용한다(설계 6장의 ablation 후보). Gate Router의 `finish_at_gate` 처리는 그대로 남아 위반을 기록한다.

## 7. 과거 reasoning

- 과거 assistant 턴의 reasoning은 모델과 관계없이 항상 서버로 보낸다(rLLM runner의 `reasoning_replay_llm`, 커밋 `5e923fb1`: openhands-sdk는 원래 일부 모델에만 보냈고, Qwen 템플릿은 빠진 reasoning을 빈 `<think>`로 렌더링해 모델이 생각을 멈췄다). 남길지 버릴지는 서버의 chat template이 sampling kwargs로 정한다(예: `chat_template_kwargs.preserve_thinking`, `config/qwen3_8-flash-next-nopreserve.yaml`).
- iteration 2의 C2 qutebrowser 마지막 prompt(vLLM `/tokenize`): 그대로 257,574 tokens, 과거 reasoning을 모두 빼면 209,938, 마지막 user message 이후 턴의 reasoning만 남기면 210,036.
- 2026-11-14에 client 쪽에서 reasoning을 빼는 harness 옵션(`reasoning_replay: since_last_user`)을 만들었으나 서버 쪽 `preserve_thinking`으로 대신했고 실행에 쓴 적이 없어 2026-12-02에 지웠다.
