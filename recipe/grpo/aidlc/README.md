# AI-DLC GRPO

AI-DLC workflow를 따르는 coding agent를 GRPO로 학습하는 레시피다. 학습 설정은 [`recipe/grpo/qwen3_5`](../qwen3_5/README.md)와
같고(Qwen3.5-9B, openhands-sdk, RLOO, cumulative token mode와 `preserve_thinking`, 데이터 길이, sampling, timeout, 보상 감쇠),
agent 실행만 AI-DLC 평가 벤치마크 [`recipe/eval/aidlc`](../../eval/aidlc/README.md)의 harness가 담당한다. agent는 태스크
sandbox 안에서 AI-DLC workflow를 따르고, host의 Gate Router, user-simulator, stage judge가 사용자 역할로 응답한다. 방법은
[`docs/design.md`](../../eval/aidlc/docs/design.md)에 정리되어 있다.

학습 데이터는 특정 세트로 고정되어 있지 않다. harbor 형식의 SWE 태스크 세트라면 hidden atom을 생성해 학습에 사용할 수
있다("데이터 준비"). 예시는 SWE-bench Pro V2다.

## 구성

| 경로 | 내용 |
| --- | --- |
| `prepare_dataset.py` | 등록된 rLLM dataset(harbor SWE 태스크)의 hidden atom을 생성한다. SWE-bench Pro V2가 예시다 |
| `train.py` | 학습 진입점. qwen3_5의 `train.py`(trainer 구성, 데이터 로딩, 보상 감쇠)를 그대로 불러 쓰고, agent flow만 `aidlc_exp.harness.AidlcOpenHandsHarness`로 바꾼다 |
| `config/config.yaml` | qwen3_5의 `rllm_grpo`, `verl_trainer` config group을 사용하고, qwen3_5 `config.yaml`의 `recipe.*` 블록을 복사해 AI-DLC 설정(`recipe.aidlc`)과 바뀐 값을 더한다 |
| `train_verl.sh` | qwen3_5의 `train_verl.sh`를 복사해 이 레시피의 `train.py`를 실행한다. 환경 파일은 qwen3_5의 `.env`를 사용한다 |
| `data/<세트>/` | 세트별 hidden atom과 spec, C6/C2 task index |

## 데이터 준비

### 1. 태스크 세트

다음을 만족하는 세트면 된다.

- harbor 형식의 태스크 디렉터리: `instruction.md`, `task.toml`, `environment/Dockerfile`, `tests/test.sh`(verifier가
  `/logs/verifier/reward.txt`에 0 또는 1을 기록한다).
- rLLM dataset으로 등록되어 있을 것: 행마다 `task_path`(태스크 디렉터리)와 rLLM task 이름(`id`)을 가진다
  (`rllm.data.dataset.DatasetRegistry.register_dataset`). 학습은 등록된 dataset 전체를 사용하므로, 학습할 태스크만 하나의
  dataset으로 등록한다.
- 태스크마다 다음을 얻을 수 있을 것:
  - spec: `instruction.md`의 `<pr_description>`이나 `<task_description>` 블록, 없으면 지시문 전체
  - test patch: 숨은 테스트의 patch(기본 `tests/test_patch.patch`, `--test-patch`로 변경)
  - 채점 테스트: `tests/config.json`의 `fail_to_pass`, `pass_to_pass`(또는 `test_files`)

SWE-bench Pro V2는 이 형식을 그대로 만족한다. AI-DLC 평가 세트(`recipe/eval/aidlc/selection/subset-ids-feat.txt`)를 뺀
태스크를 subset으로 등록한다.

```bash
export RLLM_HOME=<rllm home>
python recipe/eval/swebench-pro-v2/prepare_swebenchpro_v2.py --ids train-ids.txt --name swebenchpro_v2_train
```

### 2. hidden atom 생성

`prepare_dataset.py`가 hidden atom 파이프라인(`aidlc_exp.atoms.pipeline`)을 실행한다(방법은 `docs/design.md` 4절).

| 단계 | 내용 | 모델 |
| --- | --- | --- |
| labels | spec을 atom으로 나누고 stage label, 식별자, core purpose, test-coupled 여부(test patch 기준), inferable 여부를 붙인다 | Claude Opus |
| probe 회차 | test-coupled이면서 core purpose, harness 지시, inferable이 아닌 atom이 후보다. coding agent가 후보를 지운 spec과 질문을 받아 태스크 컨테이너에서 저장소를 읽고 답한다. 근거와 함께 정확히 맞힌 atom은 spec에 돌려놓고, 남은 atom을 다시 probe한다(새로 맞힌 atom이 없거나 5회차까지) | 질문·채점: Claude Opus, probe agent: Claude Sonnet |
| finalize | 끝까지 남은 atom이 hidden(일부만 맞힌 atom은 partial), 1회차에 맞힌 atom의 15%가 대조군(derivable)이다. 남은 atom이 있으면 C6, 없으면 C2 파일을 쓴다 | Claude Opus |

필요한 것은 `ANTHROPIC_API_KEY`(`recipe/eval/aidlc/.env`), 태스크 이미지, probe agent가 사용하는 LiteLLM proxy다.

```bash
mkdir -p $RLLM_HOME/aidlc
(cd recipe/eval/aidlc && set -a && . ./.env && set +a && \
  litellm --config atoms/config/probe-litellm.yaml --host 127.0.0.1 --port 18100 > $RLLM_HOME/aidlc/litellm.log 2>&1 &)

P="python recipe/grpo/aidlc/prepare_dataset.py --dataset swebenchpro_v2_train --split test"
$P all       # labels, probe 회차, finalize, 검사
$P status    # 태스크별 후보, derivable, hidden, 회차
$P --help    # 단계별 명령(labels, rounds, prepare/probe/grade --round r, finalize, check)
```

| 옵션 | 내용 |
| --- | --- |
| `--dataset`, `--split` | 등록된 rLLM dataset |
| `--name` | atom 세트 이름(`data/<name>/`), 기본은 dataset 이름 |
| `--kind` | `feature`(기본), `bugfix`(requirements나 interface 절이 없는 issue: atom은 simulator용으로만 만들고 숨기지 않는다, C2) |
| `--test-patch` | 태스크 디렉터리 안의 test patch 경로 |
| `--restored-images` | 빌드 캐시 없이 registry에서 복원한 태스크 이미지(`RLLM_SKIP_BUILD_IF_EXISTS=1`로 probe 실행) |
| `--concurrency`, `--probe-concurrency`, `--only` | Claude 단계 동시성, probe rollout 동시성, 일부 태스크만 |

- 결과: `data/<name>/<task id>/`의 `atoms.json`, `original_spec.md`, `agent_spec.md`, 세트의 `c6-indices.txt`, `c2-indices.txt`.
- 작업 상태와 probe rollout은 `$RLLM_HOME/aidlc/atoms/<name>/`, `$RLLM_HOME/aidlc/probe-runs/<name>/`에 저장된다. 각 단계는
  완료된 태스크를 건너뛰므로 중단된 경우 같은 명령으로 이어서 실행한다.
- `check`는 최종 파일의 일관성(원래 spec, core purpose, C6의 agent spec에 hidden atom 식별자가 남지 않았는지 등)을 검사한다.
- spec이나 test patch를 다른 방식으로 얻어야 하는 세트는 `aidlc_exp.atoms.tasks.TaskSet`을 상속한 클래스를 작성하고,
  `aidlc_exp.atoms.pipeline`의 `parser`와 `run`으로 같은 명령을 제공한다(`prepare_dataset.py`의 `HarborTaskSet`이 예다).

## 학습

`recipe.train_dataset`과 `recipe.aidlc.atoms_dir`에 준비한 세트를 지정한다. qwen3_5와 같은 사전 준비(환경, verl patch,
`recipe/grpo/qwen3_5/.env`)가 필요하다.

```bash
bash recipe/grpo/aidlc/train_verl.sh \
    recipe.train_dataset=swebenchpro_v2_train recipe.train_split=test \
    recipe.aidlc.atoms_dir=recipe/grpo/aidlc/data/swebenchpro_v2_train \
    rllm.trainer.experiment_name=my-run
```

### AI-DLC 설정 (`recipe.aidlc`)

harness의 agent kwargs다. 여기 없는 harness key도 추가할 수 있다(`recipe/eval/aidlc/README.md`의 "agent kwargs").

| key | 값 | 내용 |
| --- | --- | --- |
| `config` | `config/aidlc-c6.yaml` | 기본 agent kwargs 파일(`recipe/eval/aidlc` 기준): finish tool 설명, user-simulator, stage judge |
| `condition` | `auto` | 학습용으로 추가한 조건. 태스크마다 `atoms.json`의 조건을 따른다: hidden atom이 있으면 C6, 없으면 C2. 같은 태스크의 rollout은 같은 조건이므로 GRPO 그룹이 섞이지 않는다 |
| `atoms_dir` | `data/<세트>/` | hidden atom 디렉터리. rllm 저장소 기준 상대 경로 또는 절대 경로 |
| `uat` | `off` | UAT 없이 G9 승인 뒤 finish로 끝낸다. `on`이면 UAT를 포함한다(ablation) |
| `intervention` | `on` | Gate Router의 workflow 개입 |
| `instruction_prefix` | `stage_by_stage` | 9B 평가와 같은 prefix: Code Generation 전에는 저장소를 고치지 말고 Workspace Detection과 Reverse Engineering부터 수행한다 |
| `context_overflow` | `grade` | 학습용으로 추가한 옵션. context를 넘긴 rollout을 그 시점의 저장소로 채점한다(평가 기본값 `fail`은 base로 되돌려 실패 처리) |
| `run_dir` | `<episode log dir>/aidlc` | harness 기록(turn 기록, simulator와 ledger, aidlc-docs) |

step 상한(250), SDK 도구(`FinishTool`), `strict_tool_calls`(`true`)는 `recipe.agent_step_limit`,
`openhands_default_tools`, `openhands_strict_tool_calls`를 사용한다. 평가는 `strict_tool_calls: false`(agent kwargs 파일)다.

### qwen3_5와 다른 값

| 항목 | 값 | 이유 |
| --- | --- | --- |
| agent flow | `AidlcOpenHandsHarness` | AI-DLC workflow, Gate Router, user-simulator |
| 동시성 | 8 (`recipe.sandbox_concurrency`, `rllm.workflow.n_parallel_tasks`) | rollout마다 simulator와 judge 호출이 있고 대화가 길다 |
| 검증 | 없음 (`val_dataset: null`, `val_before_train: false`, `test_freq: -1`) | 학습 시간 단축 |

### 종료 사유와 보상

harness는 종료 사유를 rLLM 종료 사유로 넘긴다. 처리는 qwen3_5의 규칙(`BUDGET_EXHAUSTED`, `compact_filtering`)과 같다.

| harness 종료 | rLLM 종료 사유 | 처리 |
| --- | --- | --- |
| step 상한 | `MAX_TURNS_EXCEEDED` | 채점, 보상 0.5배 |
| context 초과 | `MAX_PROMPT_LENGTH_EXCEEDED` | 채점, 보상 0.5배 |
| agent 시간 초과 | `AGENT_TIMEOUT` | 채점, 보상 0.5배 |
| harness 또는 runner 오류 | `ERROR` | episode 제외 |
| 그 외(completed, stalled, finish_early) | `ENV_DONE` | 채점 |

### 학습 로그의 workflow 지표

harness는 rollout마다 workflow 지표를 episode metrics로 넘기고, trainer는 batch 평균을 `batch/aidlc/*`로 기록한다(async
학습은 `episode/aidlc/*`, 검증은 `val/<data source>/aidlc/*`). 판정이 필요한 지표는 verifier가 끝난 뒤 engine이 harness의
`verified_metrics`를 불러 더한다. 정의는 평가 집계(`aidlc_exp.analysis.analyze`의 `process_measures`, `verified_measures`)와
같고, `analyze` 리포트의 "Process and resolve" 표가 같은 값을 보여 준다.

workflow 준수와 resolve가 함께 개선되는지는 아래 순서로 본다.

| 묶음 | 지표 | 내용 |
| --- | --- | --- |
| 헤드라인 | `clean_and_resolved` | 모든 stage가 clean이면서 resolve된 rollout 비율. 둘이 함께 오를 때만 오른다 |
| | `all_clean`, `clean_share` | 모든 stage가 clean인 rollout 비율, clean stage 비율(도달하지 못한 stage는 clean이 아님) |
| | `clean_share_reached`, `stages_reached` | 도달한 stage 중 clean 비율(준수 품질), 도달한 stage 비율(진행). `clean_share`를 이 둘로 나눠 본다 |
| | `resolved_if_all_clean`, `resolved_if_not_all_clean` | 모든 stage가 clean인 rollout과 나머지 rollout의 resolve 비율. 해당 rollout에만 기록되므로 batch 평균이 조건부 비율이다. 둘의 차이가 양수로 유지되어야 준수와 resolve가 연결되어 있다고 본다 |
| | `clean_share_if_resolved`, `clean_share_if_unresolved` | resolve된 rollout과 아닌 rollout의 `clean_share`(위 비교의 연속값 버전) |
| 메커니즘 | `recovery` | C6에서 hidden atom 중 agent에 전달된 비율 |
| | `first_round_approval` | 리뷰를 받은 stage 중 첫 리뷰에서 승인된 비율 |
| | `auto_approved` | 리뷰 라운드 한도로 자동 승인된 stage 비율 |
| | `code_before_design` | Code Generation 전 stage에서 코드를 바꾼 rollout 비율 |
| 지름길(낮을수록 좋음) | `premature_finish` | Build and Test 승인 전에 finish를 부른 rollout 비율 |
| | `merged_or_skipped` | `merged` 또는 `skipped` 이탈 stage 비율 |
| | `multi_stage_turn` | 한 turn에 여러 stage에서 활동한 turn 비율 |
| 비용 | `review_rounds` | rollout의 리뷰 라운드 수 |
| 기타 | `c6` | C6 rollout 비율 |
| | `compliance` | 준수 항목 평균(`docs/gate-router.md` 5절) |
| | `stages_approved` | 리뷰나 스크립트로 승인된 stage 비율 |
| | `deviations` | 이탈한 stage 수 |
| | `questions` | 질문 파일로 답한 질문 수 |

학습 batch는 태스크 구성이 매번 달라 값이 흔들린다. 추세는 고정된 검증 세트(`recipe.val_dataset`)의 `val/<data source>/aidlc/*`로 보고,
같은 태스크 안의 비교(`analyze` 리포트의 within-task gap)로 태스크 난이도의 영향을 뺀다.

## 학습 없이 rollout 실행

학습 전에 같은 설정의 rollout을 `rllm eval`로 확인할 수 있다. agent kwargs와 결과 위치는 `recipe/eval/aidlc/README.md`의
"실행"과 같다(`$RLLM_HOME/eval_results/aidlc/<run>/<condition>/`).

```bash
export RLLM_HOME=<rllm home>
RUN=$RLLM_HOME/eval_results/aidlc/my-train-check
KW="config=config/aidlc-c6.yaml,condition=auto,uat=off,intervention=on,instruction_prefix=stage_by_stage"
KW="$KW,strict_tool_calls=true,atoms_dir=$PWD/recipe/grpo/aidlc/data/swebenchpro_v2_train"

mkdir -p $RUN/train-like
rllm eval swebenchpro_v2_train --split test \
    --agent aidlc_exp.harness:AidlcOpenHandsHarness --agent-image auto \
    --agent-kwargs "$KW,run_dir=$RUN/train-like" --episodes-dir $RUN/train-like \
    --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.5-9B \
    --sampling-params @recipe/eval/config/qwen3_5.yaml \
    --concurrency 8 --sandbox-concurrency 8 \
    --hide-git-history --no-agent-network --verify-network --sandbox-backend docker --no-ui \
    > $RUN/train-like/rllm.log 2>&1 &

python -m aidlc_exp.analysis.analyze my-train-check
```
