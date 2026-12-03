# AI-DLC 벤치마크

AI-DLC workflow를 따르는 coding agent(openhands-sdk)를 평가하는 환경이다. agent는 stage별로 문서를 작성하고, 질문
파일과 승인 gate에서 사용자의 답변과 승인을 받은 뒤 코드를 작성한다. 사용자 역할은 user-simulator(default: Claude)가
담당하고, Gate Router가 매 turn을 관찰해 workflow 준수를 기록하며 필요하면 개입한다. 채점은 태스크의 숨은 테스트로
수행한다.

- 설계(조건, hidden atom, simulator, UAT, 지표): [`docs/design.md`](docs/design.md)
- Gate Router 규칙(상태, 이탈, 회신, 준수 항목, 종료): [`docs/gate-router.md`](docs/gate-router.md)
- 평가 세트 선정: [`docs/subset-selection.md`](docs/subset-selection.md)
- AI-DLC v1.0.1에서 변경한 규칙: [`rules/CHANGES-FROM-V1.md`](rules/CHANGES-FROM-V1.md)

## 조건

| 조건 | agent가 받는 spec | workflow, user-simulator | 비고 |
| --- | --- | --- | --- |
| C1 | 원래 spec | 없음 | 기준선 |
| C2 | 원래 spec | 있음 | simulator는 모든 atom을 visible로 취급한다 |
| C6 | hidden atom을 제거한 spec | 있음 | 제거한 정보는 질문해야 얻을 수 있다. `uat: on`이면 마지막에 UAT(숨은 테스트, 실패 피드백 L0-L3)를 수행하고, `off`면 G9 승인 뒤 finish로 종료한다 |

C2와 C6에는 `intervention: on/off`(Gate Router가 workflow 상태를 agent에게 알려 주는지 여부)가 있다.

## 태스크 세트

평가 세트는 SWE-bench Pro V2 Feature subset 135개다(`swebenchpro_v2_feat/test`, `docs/subset-selection.md`). 태스크마다
`data/swebench_pro_feat/<task id>/`에 `atoms.json`, `original_spec.md`, `agent_spec.md`가 있다. hidden atom이 있는 106개가
C6 대상(`c6-indices.txt`)이고, 나머지 29개는 C2 파일만 있다(`c2-indices.txt`). 세 조건의 비교는 모두 106개로 수행한다.

학습 세트와 학습용 rollout은 [`recipe/grpo/aidlc`](../../grpo/aidlc/README.md)에 있으며, 같은 harness와 atom 파이프라인을
사용한다.

## 디렉터리

| 경로 | 내용 |
| --- | --- |
| `aidlc_exp/` | rLLM harness(`harness.py`)와 sandbox runner(`runner.py`), Gate Router(`router.py`, `workflow.py`, `judge.py`, `qfile.py`, `compliance.py`), user-simulator(`simulator.py`), UAT runner(`uat.py`), 공용 경로(`common.py`), 이벤트 보기(`show.py`) |
| `atoms/` | hidden atom 파이프라인(`aidlc_exp.atoms`): `labels.py` → `probe.py` → `finalize.py`, CLI `pipeline.py`, 태스크 세트 `tasks.py`, probe 설정 `config/`(agent kwargs, sampling, Claude용 LiteLLM proxy) |
| `analysis/` | 집계(`analyze.py`) |
| `selection/` | 평가 세트 선정 스크립트와 판정 결과, 목록 `subset-ids-feat.txt` (`docs/subset-selection.md`) |
| `rules/` | agent가 따르는 AI-DLC SWE 규칙 |
| `config/` | 실행 입력: 조건별 agent kwargs(`aidlc-c1/c2/c6.yaml`), user-simulator와 stage judge의 request 설정(`sim-*.yaml`, `judge-*.yaml`) |
| `data/swebench_pro_feat/` | 태스크별 atom과 spec, C6/C2 task index |
| `tests/` | harness, Gate Router, simulator, judge, UAT, 분석 테스트 |
| `.env`, `.cache/` | git 제외: `ANTHROPIC_API_KEY`, HF 메타데이터와 저장소 clone |

## 설치

rllm 환경(`recipe/grpo/qwen3_5` 가이드)에 editable로 설치한다. 패키지가 옆의 `rules/`, `config/`, `data/`를 경로로 찾기
때문에 editable 설치가 필요하다.

```bash
uv pip install -e recipe/eval/aidlc                # selection extra: 평가 세트 선정의 tree-sitter
bash recipe/eval/scripts/apply_litellm_patches.sh  # Claude 5.x용 LiteLLM 1.83.0 patch (--check로 확인)
```

user-simulator와 stage judge는 rLLM과 같이 `litellm.completion`으로 모델을 호출한다. 모델은 LiteLLM 모델 문자열(Claude는
`anthropic/claude-sonnet-5-5`, vLLM은 `hosted_vllm/<served-model-name>`)로, request 설정은 yaml 파일(`sim_sampling`,
`judge_sampling`)로 지정한다. rLLM은 LiteLLM을 1.83.0에 고정하므로 Claude 5.x 지원(adaptive thinking과 effort,
structured output, thinking 블록 순서 보존)은 `recipe/eval/patches/litellm-1.83.0-claude-5.patch`로 추가한다. LiteLLM을
다시 설치하면 patch를 다시 적용해야 한다(Claude 모델을 지정했는데 patch가 없으면 harness가 시작하지 않는다).

## 실행

rllm 저장소 루트에서 실행하며, 조건마다 `rllm eval` 프로세스 하나를 실행한다.

### agent 모델

`--base-url`, `--model`, `--sampling-params`로 지정한다. `--model`은 서버의 `served-model-name`과 정확히 같아야 한다.

```bash
vllm serve Qwen/Qwen3.5-9B --port 8000 --served-model-name Qwen/Qwen3.5-9B --max-model-len 262144 \
    --reasoning-parser qwen3 --enable-auto-tool-choice --tool-call-parser qwen3_xml --enable-prefix-caching
```

### agent kwargs

`config=config/aidlc-<조건>.yaml`(benchmark 기준 경로)의 값을 기본으로 사용하고, 뒤에 적은 key가 그 값을 덮어쓴다.

| key | 값 | 기본 |
| --- | --- | --- |
| `condition` | `c1`, `c2`, `c6`, `auto`. `auto`는 학습용으로, 태스크마다 `atoms.json`의 조건(hidden atom이 있으면 `c6`, 없으면 `c2`)을 따른다 | config 파일의 값 |
| `run_dir` | 조건 디렉터리. `--episodes-dir`과 같은 경로를 주며, harness 기록은 그 아래 `rollouts/`에 저장된다 | `$RLLM_HOME/eval_results/aidlc/default/<조건>` |
| `uat` | `on`, `off` (C6) | `on` |
| `uat_level` | `L0`-`L3` (C6) | `L2` |
| `intervention` | `on`, `off` (C2, C6) | `off` |
| `instruction_prefix` | `plain`, `stage_by_stage` (C2, C6, `docs/design.md` 5절) | `plain` |
| `context_overflow` | `fail`(context를 넘긴 rollout을 base로 되돌려 실패 처리), `grade`(그 시점의 저장소를 채점, 학습용) | `fail` |
| `sim_model`, `sim_sampling` | user-simulator 모델과 request 설정 파일 | `anthropic/claude-sonnet-5-5`, `config/sim-claude-sonnet-5-5.yaml` |
| `judge_model`, `judge_sampling` | stage judge 모델과 request 설정 파일. Claude는 `anthropic/claude-sonnet-5-5`, `config/judge-claude-sonnet-5-5.yaml` | `hosted_vllm/Qwen3.8-Flash-Next`, `config/judge-qwen3_8-flash-next.yaml` |

Claude를 사용하는 경우 `ANTHROPIC_API_KEY`가 필요하다(환경 변수 또는 `recipe/eval/aidlc/.env`).

### timeout

rLLM의 timeout 계층(`rllm/timeouts.py`, `../README.md` 1.3)을 그대로 따른다. 각 상한은 아래 순서에서 처음 설정된 값을
사용한다.

| 상한 | 범위 | eval (`rllm eval`) | train | 기본 |
| --- | --- | --- | --- | --- |
| rollout | agent + verifier | `RLLM_ROLLOUT_TIMEOUT_S` | `rllm.timeouts.rollout` → env | 없음 |
| agent | harness 실행 전체 | `task.toml [agent].timeout_sec` → `RLLM_HARNESS_RUN_TIMEOUT_S` | `rllm.timeouts.agent` → task.toml → env | 1800초 |
| verifier | `tests/test.sh` | `task.toml [verifier].timeout_sec` → `RLLM_VERIFIER_TIMEOUT_S` | `rllm.timeouts.verifier` → task.toml → env | 600초 |

- agent 상한은 `min(agent, rollout - verifier)`이고, harness는 이 값을 agent turn, user-simulator, judge, UAT를 모두 포함한
  실행 전체의 상한으로 사용한다. 넘기면 `AGENT_TIMEOUT`으로 끝나고, verifier가 그 시점의 저장소를 채점한다.
- 평가 세트 사본(`swebenchpro_v2_feat`)의 `task.toml`에는 다른 SWE-bench 평가와 같은 agent 3600초, verifier 1000초가
  있다(`../swebench-pro-v2/prepare_swebenchpro_v2.py --agent-timeout 3600 --verifier-timeout 1000`). 여기에
  `RLLM_ROLLOUT_TIMEOUT_S=4800`을 주면 agent는 `min(3600, 4800 - 1000) = 3600`초, verifier는 1000초를 받는다. 학습
  레시피(`recipe/grpo/qwen3_5`의 `rllm.timeouts`: 4800 / 3600 / 1000)와 같은 값이다.
- step 상한(250)은 harness 설정(`max_iterations`)이다.

### 결과와 동시성

실행 결과는 모두 `$RLLM_HOME` 아래에 저장된다. run 하나는 `$RLLM_HOME/eval_results/aidlc/<run>/`이고, 조건마다
디렉터리 하나를 둔다. 조건 디렉터리 이름(예: `c1`, `c6-L2`)이 집계의 조건 이름이 되므로, 같은 조건을 다른 설정으로 실행할
때는 디렉터리 이름으로 구분한다.

```text
$RLLM_HOME/eval_results/aidlc/<run>/<condition>/
  meta.json, results.json, episodes/   rLLM (--episodes-dir): 태스크별 episode와 공식 판정(is_correct)
  rollouts/<task id>/<session>/        harness (run_dir): turn 기록, simulator와 ledger, aidlc-docs, patch, UAT, summary.json
```

- AI-DLC 대화는 100-250K 토큰이어서, 동시 rollout의 context 합이 서버 KV cache를 넘으면 prefix cache가 서로를 밀어내 step마다
  전체를 다시 prefill한다. 조건들의 동시성 합을 cache 크기에 맞춘다(예: 770K 토큰 cache 서버 두 대면 합 8 정도).

### 명령

```bash
export RLLM_HOME=<rllm home>
export RLLM_ROLLOUT_TIMEOUT_S=4800
# task.toml에 timeout이 없는 태스크에만 쓰인다(평가 세트 사본에는 항상 있다)
export RLLM_HARNESS_RUN_TIMEOUT_S=3600 RLLM_VERIFIER_TIMEOUT_S=1000
A=recipe/eval/aidlc
RUN=$RLLM_HOME/eval_results/aidlc/my-eval
IDX=$(cat $A/data/swebench_pro_feat/c6-indices.txt)   # 106개: 세 조건 짝 비교

aidlc_eval() {   # <condition dir> <agent kwargs>: 조건 하나를 background로 실행
  mkdir -p $RUN/$1
  rllm eval swebenchpro_v2_feat --split test \
      --agent aidlc_exp.harness:AidlcOpenHandsHarness --agent-image auto \
      --agent-kwargs "$2,run_dir=$RUN/$1" --episodes-dir $RUN/$1 \
      --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.5-9B \
      --sampling-params @recipe/eval/config/qwen3_5.yaml \
      --concurrency 3 --sandbox-concurrency 3 \
      --hide-git-history --no-agent-network --verify-network --sandbox-backend docker --no-ui \
      --task-indices "$IDX" > $RUN/$1/rllm.log 2>&1 &
}
aidlc_eval c1 config=config/aidlc-c1.yaml
aidlc_eval c2 config=config/aidlc-c2.yaml
aidlc_eval c6-L2 config=config/aidlc-c6.yaml

# 변형 예: UAT 없이, 개입을 켜고
aidlc_eval c6-nouat-on config=config/aidlc-c6.yaml,uat=off,intervention=on

# 집계 (resolve rate, 조건 간 짝 비교, 정보 회수율, 준수, 비용): run 이름 또는 run 디렉터리
python -m aidlc_exp.analysis.analyze my-eval --md $RUN/report.md

# rollout 이벤트 보기
python -m aidlc_exp.show $RUN/c6-L2/rollouts/<task id>

# 테스트
python -m pytest -q $A/tests
```

## Hidden atom 생성

`python -m aidlc_exp.atoms.pipeline all`은 평가 세트에 대해 labels, probe 회차, finalize, 검사를 차례로 실행하고 결과를
`data/swebench_pro_feat/`에 저장한다(방법은 `docs/design.md` 4절). 작업 상태와 probe rollout은
`$RLLM_HOME/aidlc/atoms/`, `$RLLM_HOME/aidlc/probe-runs/`에 저장된다. 각 단계는 완료된 태스크를 건너뛰므로 중단된 경우 같은
명령으로 이어서 실행할 수 있다. probe는 태스크 컨테이너에서 Claude Sonnet을 LiteLLM proxy(:18100, `atoms/config/`)를 통해
호출한다.

```bash
mkdir -p $RLLM_HOME/aidlc
(cd $A && set -a && . ./.env && set +a && \
  litellm --config atoms/config/probe-litellm.yaml --host 127.0.0.1 --port 18100 > $RLLM_HOME/aidlc/litellm.log 2>&1 &)
python -m aidlc_exp.atoms.pipeline all
```

단계별 명령(`labels`, `rounds`, `prepare/probe/grade --round r`, `finalize`, `check`, `status`)은
`python -m aidlc_exp.atoms.pipeline --help`로 확인한다.
