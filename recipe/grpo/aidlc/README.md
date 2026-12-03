# AI-DLC 학습 세트

AI-DLC workflow를 따르는 agent를 GRPO로 학습하기 위한 태스크 세트(swe-feature 384)와 rollout 설정이다. harness, Gate
Router, user-simulator, UAT, hidden atom 파이프라인은 평가 벤치마크 [`recipe/eval/aidlc`](../../eval/aidlc/README.md)의
`aidlc_exp` 패키지를 그대로 사용한다(설치도 해당 README를 따른다). 방법은
[`docs/design.md`](../../eval/aidlc/docs/design.md)에 정리되어 있다.

## 태스크 세트

| split | 태스크 | spec | 조건 |
| --- | --- | --- | --- |
| feat-py | 162 | `instruction.md`의 `<task_description>` | hidden atom이 있으면 C6, 없으면 C2 |
| feat-go | 109 | 동일 | 동일 |
| bugfix | 113 | GitHub issue(`instruction.md` 전체) | C2 (atom은 simulator용으로만 생성하고 숨기지 않는다) |

- 출처: `<dataset source>`. 태스크 이미지는
  registry에서 복원해 빌드 캐시가 없으므로 rollout은 `RLLM_SKIP_BUILD_IF_EXISTS=1`로 실행한다.
- `data/swe_feature_384/<task id>/`: `atoms.json`, `original_spec.md`, `agent_spec.md`. `c6-indices.txt`(206개),
  `c2-indices.txt`(178개)는 rLLM task index이고, `dataset-index.json`은 task id와 index의 대응이다.
- `swe_feature_384.py`: dataset 등록과 hidden atom 파이프라인(`aidlc_exp.atoms.pipeline`)의 이 세트용 진입점.
- 실행 결과는 `$RLLM_HOME`에 저장된다: rollout은 `eval_results/aidlc/<run>/`, atom 파이프라인 작업 상태와 probe rollout은
  `aidlc/`.

## 준비

```bash
export RLLM_HOME=<rllm home>
export AIDLC_384_DATASET=<local copy of the dataset>   # task_ids.txt, feat-py/, feat-go/, bugfix/
python recipe/grpo/aidlc/swe_feature_384.py register   # rLLM dataset swe_feature_384/train, data/swe_feature_384/dataset-index.json
```

hidden atom을 다시 생성하는 경우(평가 세트와 같은 방법이며 LiteLLM proxy :18100이 필요하다; `recipe/eval/aidlc/README.md`):

```bash
python recipe/grpo/aidlc/swe_feature_384.py all      # labels, probe 회차, finalize, 검사 -> data/swe_feature_384/
python recipe/grpo/aidlc/swe_feature_384.py --help   # 단계별 명령
```

## Rollout

C2와 C6를 각각 `rllm eval`로 실행한다. 학습 기본값은 UAT 없음(`uat=off`), 개입 켬(`intervention=on`)이다. 첫 turn에 바로
코드를 작성하는 모델(예: Qwen3.5-9B)에는 `instruction_prefix=stage_by_stage`를 지정한다. UAT는 ablation으로
`uat=on`(피드백 `uat_level`)을 지정해 켠다. agent kwargs와 `--model`은 `recipe/eval/aidlc/README.md`의 "실행"과
같고, 결과도 같은 위치(`$RLLM_HOME/eval_results/aidlc/<run>/<condition>/`)에 저장된다.

timeout은 rLLM의 계층(`recipe/eval/aidlc/README.md`의 "timeout")을 따른다. 이 세트의 `task.toml`은 split마다 값이 다르다.

| split | agent | verifier |
| --- | --- | --- |
| feat-py | 3000초 | 1200초 |
| feat-go | 1800초 | 3600초 |
| bugfix | 1800초 | 5400초 |

- 학습은 `rllm.timeouts`(rollout, agent, verifier)가 `task.toml`보다 우선하므로 학습 설정에서 한 번에 정한다(예:
  `recipe/grpo/qwen3_5`의 4800 / 3600 / 1000).
- `rllm eval`로 rollout을 만들 때는 `task.toml` 값이 그대로 적용된다. `RLLM_ROLLOUT_TIMEOUT_S`는 verifier 상한보다 커야
  하므로(bugfix 5400초), 설정한다면 그보다 큰 값을 준다.

```bash
export RLLM_HOME=<rllm home> RLLM_SKIP_BUILD_IF_EXISTS=1
G=recipe/grpo/aidlc
RUN=$RLLM_HOME/eval_results/aidlc/my-384
COMMON="atoms_dir=$PWD/$G/data/swe_feature_384,intervention=on,instruction_prefix=stage_by_stage"

aidlc_train() {   # <condition dir> <condition> [agent kwargs]
  mkdir -p $RUN/$1
  rllm eval swe_feature_384 --split train \
      --agent aidlc_exp.harness:AidlcOpenHandsHarness --agent-image auto \
      --agent-kwargs "config=config/aidlc-$2.yaml,$COMMON,run_dir=$RUN/$1${3:+,$3}" --episodes-dir $RUN/$1 \
      --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.5-9B \
      --sampling-params @recipe/eval/config/qwen3_5.yaml \
      --concurrency 8 --sandbox-concurrency 8 \
      --hide-git-history --no-agent-network --verify-network --sandbox-backend docker --no-ui \
      --task-indices "$(cat $G/data/swe_feature_384/$2-indices.txt)" > $RUN/$1/rllm.log 2>&1 &
}
aidlc_train c2 c2
aidlc_train c6-nouat c6 uat=off

# ablation: UAT 켜기
#   aidlc_train c6-L2 c6 uat=on,uat_level=L2

# 집계
python -m aidlc_exp.analysis.analyze my-384
```
