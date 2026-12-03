# AI-DLC GRPO

AI-DLC workflow를 따르는 coding agent를 GRPO로 학습하는 레시피다. 학습 설정은 [`recipe/grpo/qwen3_5`](../qwen3_5/README.md)를
그대로 사용하고(Qwen3.5-9B, openhands-sdk, RLOO, cumulative token mode와 `preserve_thinking`, 데이터 길이, sampling, timeout,
보상 감쇠), agent 실행만 AI-DLC 평가 벤치마크 [`recipe/eval/aidlc`](../../eval/aidlc/README.md)의 harness가 담당한다. agent는
태스크 sandbox 안에서 AI-DLC workflow를 따르고, host의 Gate Router, user-simulator, stage judge가 사용자 역할로 응답한다.
방법은 [`docs/design.md`](../../eval/aidlc/docs/design.md)에 정리되어 있다.

학습 데이터는 특정 세트로 고정되어 있지 않다. harbor 형식의 SWE 태스크 세트라면 hidden atom을 생성해 사용할 수 있다
("데이터 준비"). `data/swe_feature_384/`는 그렇게 만든 세트의 예다("예: swe-feature 384").

## 구성

| 경로 | 내용 |
| --- | --- |
| `train.py` | 학습 진입점. qwen3_5의 `train.py`(데이터 로딩, 보상 감쇠)와 trainer 구성을 그대로 쓰고, agent flow만 `aidlc_exp.harness.AidlcOpenHandsHarness`로 바꾼다 |
| `config/config.yaml` | qwen3_5의 config group(`recipe_defaults`, `rllm_grpo`, `verl_trainer`)을 불러오고 다른 값만 덮어쓴다 |
| `train_verl.sh` | qwen3_5의 `train_verl.sh`를 이 레시피의 `train.py`로 실행한다(환경 변수와 사전 준비가 같다) |
| `swe_feature_384.py` | swe-feature 384 세트의 TaskSet(데이터 준비의 예) |
| `data/<세트>/` | 세트별 hidden atom과 spec, C6/C2 task index |

## 데이터 준비

### 1. 태스크 세트

다음을 만족하는 세트면 된다.

- harbor 형식의 태스크 디렉터리: `instruction.md`, `task.toml`, `environment/Dockerfile`, `tests/test.sh`(verifier가
  `/logs/verifier/reward.txt`에 0 또는 1을 기록한다).
- rLLM dataset으로 등록되어 있을 것: 행마다 `task_path`(태스크 디렉터리)와 rLLM task 이름(`id`)을 가진다
  (`rllm.data.dataset.DatasetRegistry.register_dataset`). harness는 task 이름의 마지막 부분을 task id로 사용한다.
- 태스크마다 다음을 얻을 수 있을 것: agent가 읽는 spec(지시문 전체 또는 그 안의 `<task_description>`,
  `<pr_description>` 블록), 숨은 테스트의 test patch, 채점 테스트(fail-to-pass/pass-to-pass 목록 또는 채점 테스트
  파일).

### 2. TaskSet 작성

세트마다 `aidlc_exp.atoms.tasks.TaskSet`을 상속한 클래스를 하나 작성한다(예: `swe_feature_384.py`).

| 항목 | 내용 |
| --- | --- |
| `name` | 세트 이름. hidden atom은 `<root>/data/<name>/`에 저장된다 |
| `rllm_dataset`, `rllm_split` | probe rollout이 사용하는 rLLM dataset |
| `root` | `data/`를 둘 디렉터리(이 레시피는 `recipe/grpo/aidlc`) |
| `restored_images` | 빌드 캐시 없이 registry에서 복원한 태스크 이미지면 `True`(`RLLM_SKIP_BUILD_IF_EXISTS=1`로 실행) |
| `tasks()` | 태스크마다 `AtomTask`: `id`, `kind`(`feature` 또는 `bugfix`), `spec`, `instruction`, `test_patch`, `f2p`/`p2p`(feature) 또는 `test_files`(bugfix) |
| `index()` | task id → rLLM dataset의 행 index(`--task-indices`용) |

`kind`는 hidden atom을 숨길지를 정한다. `feature`는 아래 파이프라인으로 숨길 atom을 고르고, `bugfix`(requirements나 interface
절이 없는 issue)는 atom을 simulator용으로만 만들고 숨기지 않는다(C2).

### 3. hidden atom 생성

`aidlc_exp.atoms.pipeline`이 세 단계를 실행한다(방법은 `docs/design.md` 4절).

| 단계 | 내용 | 모델 |
| --- | --- | --- |
| labels | spec을 atom으로 나누고 stage label, 식별자, core purpose, test-coupled 여부(test patch 기준), inferable 여부를 붙인다 | Claude Opus |
| probe 회차 | test-coupled이면서 core purpose, harness 지시, inferable이 아닌 atom이 후보다. coding agent가 후보를 지운 spec과 질문을 받아 태스크 컨테이너에서 저장소를 읽고 답한다. 근거와 함께 정확히 맞힌 atom은 spec에 돌려놓고, 남은 atom을 다시 probe한다(새로 맞힌 atom이 없거나 5회차까지) | 질문·채점: Claude Opus, probe agent: Claude Sonnet |
| finalize | 끝까지 남은 atom이 hidden(일부만 맞힌 atom은 partial), 1회차에 맞힌 atom의 15%가 대조군(derivable)이다. 남은 atom이 있으면 C6, 없거나 bugfix면 C2 파일을 쓴다 | Claude Opus |

필요한 것은 `ANTHROPIC_API_KEY`(`recipe/eval/aidlc/.env`), 태스크 이미지, probe agent가 사용하는 LiteLLM proxy다.

```bash
export RLLM_HOME=<rllm home>
mkdir -p $RLLM_HOME/aidlc
(cd recipe/eval/aidlc && set -a && . ./.env && set +a && \
  litellm --config atoms/config/probe-litellm.yaml --host 127.0.0.1 --port 18100 > $RLLM_HOME/aidlc/litellm.log 2>&1 &)
```

TaskSet이 있는 스크립트에서 `aidlc_exp.atoms.pipeline`의 `parser`와 `run`을 호출하면 같은 명령을 사용할 수 있다
(`swe_feature_384.py`의 `main`).

```bash
python recipe/grpo/aidlc/swe_feature_384.py all      # labels, probe 회차, finalize, 검사
python recipe/grpo/aidlc/swe_feature_384.py status   # 태스크별 후보, derivable, hidden, 회차
python recipe/grpo/aidlc/swe_feature_384.py --help   # 단계별 명령(labels, rounds, prepare/probe/grade --round r, finalize, check)
```

- 결과: `data/<세트>/<task id>/`의 `atoms.json`, `original_spec.md`, `agent_spec.md`, 세트의 `c6-indices.txt`, `c2-indices.txt`.
- 작업 상태와 probe rollout은 `$RLLM_HOME/aidlc/atoms/<세트>/`, `$RLLM_HOME/aidlc/probe-runs/<세트>/`에 저장된다. 각 단계는
  완료된 태스크를 건너뛰므로 중단된 경우 같은 명령으로 이어서 실행한다.
- `check`는 최종 파일의 일관성(원래 spec, core purpose, C6의 agent spec에 hidden atom 식별자가 남지 않았는지 등)을 검사한다.

## 학습

`config/config.yaml`의 `recipe.train_dataset`과 `recipe.aidlc.atoms_dir`에 준비한 세트를 지정한다. qwen3_5와 같은 사전
준비(환경, verl patch, `.env`)가 필요하고, 같은 `.env`(`recipe/grpo/qwen3_5/.env`)를 사용한다.

```bash
bash recipe/grpo/aidlc/train_verl.sh \
    recipe.train_dataset=swe_feature_384 \
    recipe.aidlc.atoms_dir=recipe/grpo/aidlc/data/swe_feature_384 \
    rllm.trainer.experiment_name=my-run
```

qwen3_5와 다른 점:

| 항목 | 값 | 이유 |
| --- | --- | --- |
| agent flow | `AidlcOpenHandsHarness` (`recipe.aidlc`: agent kwargs 파일, `condition: auto`, `uat: off`, `intervention: on`, `instruction_prefix: stage_by_stage`) | 태스크마다 `atoms.json`의 조건을 따른다(hidden atom이 있으면 C6, 없으면 C2). step 상한, SDK 도구, `strict_tool_calls`는 qwen3_5의 `recipe.*`를 사용한다 |
| context 초과 | `context_overflow: grade` | 평가와 달리 그 시점의 저장소를 채점하고, qwen3_5의 예산 초과 감쇠(0.5배)를 적용한다 |
| 동시성 | 8 (`rllm.workflow.n_parallel_tasks`, `recipe.sandbox_concurrency`) | rollout마다 simulator와 judge 호출이 있고 대화가 길다 |
| 검증 | 없음 (`val_before_train: false`, `test_freq: -1`) | 학습 시간 단축 |
| harness 기록 | `<episode log dir>/aidlc/rollouts/` | turn 기록, simulator와 ledger, aidlc-docs |

종료 사유와 보상(qwen3_5의 `BUDGET_EXHAUSTED`, `compact_filtering`과 같은 규칙):

| harness 종료 | rLLM 종료 사유 | 처리 |
| --- | --- | --- |
| step 상한 | `MAX_TURNS_EXCEEDED` | 채점, 보상 0.5배 |
| context 초과 | `MAX_PROMPT_LENGTH_EXCEEDED` | 채점, 보상 0.5배 |
| agent 시간 초과 | `AGENT_TIMEOUT` | 채점, 보상 0.5배 |
| harness 또는 runner 오류 | `ERROR` | episode 제외 |
| 그 외(completed, stalled, finish_early) | `ENV_DONE` | 채점 |

harness는 rollout마다 workflow 지표를 episode metrics로 넘기고, trainer는 이를 `batch/aidlc/*`로 기록한다: `c6`(C6 비율),
`compliance`, `stages_approved`, `clean_share`, `all_clean`, `deviations`, `questions`, `recovery`(C6). 정의는 평가 집계
(`aidlc_exp.analysis.analyze`)와 같다.

## 예: swe-feature 384

`data/swe_feature_384/`는 swe-feature 384 세트(`swe_feature_384.py`)로 만든 hidden atom이다.

| split | 태스크 | spec | 조건 |
| --- | --- | --- | --- |
| feat-py | 162 | `instruction.md`의 `<task_description>` | hidden atom이 있으면 C6, 없으면 C2 |
| feat-go | 109 | 동일 | 동일 |
| bugfix | 113 | GitHub issue(`instruction.md` 전체) | C2 |

- C6 206개, C2 178개(`c6-indices.txt`, `c2-indices.txt`), `dataset-index.json`은 task id와 index의 대응이다.
- 출처: `<dataset source>`. 태스크 이미지는
  registry에서 복원해 빌드 캐시가 없으므로 `RLLM_SKIP_BUILD_IF_EXISTS=1`로 실행한다.
- `task.toml`의 timeout은 split마다 다르다(feat-py agent 3000초·verifier 1200초, feat-go 1800초·3600초, bugfix 1800초·5400초).
  학습은 `rllm.timeouts`가 우선하므로 학습 설정에서 정한다.

```bash
export RLLM_HOME=<rllm home>
export AIDLC_384_DATASET=<local copy of the dataset>   # task_ids.txt, feat-py/, feat-go/, bugfix/
python recipe/grpo/aidlc/swe_feature_384.py register   # rLLM dataset swe_feature_384/train, data/swe_feature_384/dataset-index.json
```

## 학습 없이 rollout 실행

학습 전에 같은 설정의 rollout을 `rllm eval`로 확인할 수 있다. agent kwargs와 결과 위치는 `recipe/eval/aidlc/README.md`의
"실행"과 같다(`$RLLM_HOME/eval_results/aidlc/<run>/<condition>/`).

```bash
export RLLM_HOME=<rllm home> RLLM_SKIP_BUILD_IF_EXISTS=1
G=recipe/grpo/aidlc
RUN=$RLLM_HOME/eval_results/aidlc/my-384
COMMON="config=config/aidlc-c6.yaml,condition=auto,uat=off,intervention=on,instruction_prefix=stage_by_stage,atoms_dir=$PWD/$G/data/swe_feature_384"

mkdir -p $RUN/train-like
rllm eval swe_feature_384 --split train \
    --agent aidlc_exp.harness:AidlcOpenHandsHarness --agent-image auto \
    --agent-kwargs "$COMMON,run_dir=$RUN/train-like" --episodes-dir $RUN/train-like \
    --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.5-9B \
    --sampling-params @recipe/eval/config/qwen3_5.yaml \
    --concurrency 8 --sandbox-concurrency 8 \
    --hide-git-history --no-agent-network --verify-network --sandbox-backend docker --no-ui \
    > $RUN/train-like/rllm.log 2>&1 &

python -m aidlc_exp.analysis.analyze my-384
```
