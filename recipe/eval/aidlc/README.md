# AI-DLC 벤치마크

AI-DLC workflow를 따르는 coding agent(openhands-sdk)를 평가하고 학습하는 환경이다. agent는 stage별로 문서를 쓰고,
질문 파일과 승인 gate에서 사용자의 답과 승인을 받은 뒤 코드를 쓴다. 사용자 역할은 user-simulator(Claude)가 맡고,
Gate Router가 매 turn을 관찰해 workflow 준수를 기록하고 필요하면 개입한다. 채점은 태스크의 숨은 테스트로 한다.

- 설계(조건, hidden atom, simulator, UAT, 지표): [`docs/design.md`](docs/design.md)
- Gate Router 규칙(상태, 이탈, 회신, 준수 항목, 종료): [`docs/gate-router.md`](docs/gate-router.md)
- 평가 세트 선정: [`docs/subset-selection.md`](docs/subset-selection.md)
- AI-DLC v1.0.1에서 바꾼 규칙: [`rules/CHANGES-FROM-V1.md`](rules/CHANGES-FROM-V1.md)

## 조건

| 조건 | agent가 받는 spec | workflow, user-simulator | 비고 |
| --- | --- | --- | --- |
| C1 | 원래 spec | 없음 | 기준선 |
| C2 | 원래 spec | 있음 | simulator는 모든 atom을 visible로 본다 |
| C6 | hidden atom을 지운 spec | 있음 | 지운 정보는 질문해야 얻는다. `uat: on`이면 마지막에 UAT(숨은 테스트, 실패 피드백 L0-L3), `off`면 G9 승인 뒤 finish로 끝난다 |

C2와 C6에는 `intervention: on/off`(Gate Router가 workflow 상태를 agent에게 알려 주는지)가 있다.

## 태스크 세트

| 세트 | rLLM dataset | 태스크 | atom (`data/`) | 용도 |
| --- | --- | --- | --- | --- |
| SWE-bench Pro V2 Feature subset | `swebenchpro_v2_feat/test` (`../swebench-pro-v2/prepare_swebenchpro_v2.py`) | 135개 | `swebench_pro_feat/`: C6 106, C2 29 | 평가 |
| swe-feature 384 | `swe_feature_384/train` (`pipeline swe_feature_384 register`) | feat-py 162, feat-go 109, bugfix 113 | `swe_feature_384/`: C6 206, C2 178 | 학습 |

태스크마다 `data/<세트>/<task id>/`에 `atoms.json`, `original_spec.md`, `agent_spec.md`가 있고, 세트마다
`c6-indices.txt`, `c2-indices.txt`(rLLM task index)가 있다. bugfix와 hidden atom이 남지 않은 feat 태스크는 C2다.

## 디렉터리

| 경로 | 내용 |
| --- | --- |
| `aidlc_exp/` | rLLM harness(`harness.py`)와 sandbox runner(`runner.py`), Gate Router(`router.py`, `workflow.py`, `judge.py`, `qfile.py`, `compliance.py`), user-simulator(`simulator.py`), UAT runner(`uat.py`), 공용 경로(`common.py`), 이벤트 보기(`show.py`) |
| `atoms/` | hidden atom 파이프라인(`aidlc_exp.atoms`): `labels.py` → `probe.py` → `finalize.py`, CLI `pipeline.py`, 태스크 세트 `tasks.py`, probe 설정 `config/`(agent kwargs, sampling, Claude용 LiteLLM proxy) |
| `analysis/` | 집계(`analyze.py`) |
| `selection/` | 평가 세트(SWE-bench Pro V2 Feature subset) 선정 스크립트와 판정 결과, 목록 `subset-ids-feat.txt` (`docs/subset-selection.md`) |
| `rules/` | agent가 따르는 AI-DLC SWE 규칙 |
| `config/` | 실행 입력: 조건별 agent kwargs(`aidlc-c1/c2/c6.yaml`), user-simulator 요청 설정(`sim-*.yaml`), instruction prefix |
| `scripts/` | `run_condition.sh`(조건 하나), `run_pro_feat.sh`(평가: C1, C2, C6), `run_swe_feature_384.sh`(학습 세트: C2, C6) |
| `data/` | 태스크별 atom과 spec |
| `tests/` | harness, Gate Router, simulator, UAT, 분석 테스트 |
| `out/` | git 제외: rollout(`runs/<run>/`), atom 파이프라인 상태(`atoms/<세트>/`), probe rollout(`probe-runs/<세트>/`) |
| `.env`, `.cache/` | git 제외: `ANTHROPIC_API_KEY`, HF 메타데이터와 저장소 clone |

## 설치

rllm 환경(`recipe/grpo/qwen3_5` 가이드)에 editable로 설치한다. 패키지가 옆의 `rules/`, `config/`, `data/`를 경로로
찾으므로 editable이어야 한다.

```bash
uv pip install -e recipe/eval/aidlc                # selection extra: 평가 세트 선정의 tree-sitter
bash recipe/eval/scripts/apply_litellm_patches.sh  # user-simulator on Claude 5.x (LiteLLM 1.83.0 patch, --check로 확인)
```

user-simulator는 rLLM처럼 `litellm.completion`으로 모델을 부른다. 모델은 harness의 `sim_model`(기본
`anthropic/claude-sonnet-5-5`, vLLM이면 `hosted_vllm/<served name>`), 요청 설정은 `sim_sampling` 파일이다. rLLM은
LiteLLM을 1.83.0에 고정하므로 Claude 5.x 지원(adaptive thinking과 effort, structured output, thinking 블록 순서
보존)은 `recipe/eval/patches/litellm-1.83.0-claude-5.patch`로 넣는다. LiteLLM을 다시 설치하면 patch를 다시 적용한다
(simulator는 patch가 없으면 시작하지 않는다).

## 실행

rllm 저장소 루트에서 `RLLM_HOME`을 설정하고 실행한다. agent 모델은 OpenAI 호환 endpoint(`AIDLC_BASE_URL`,
`AIDLC_MODEL`, `AIDLC_SAMPLING`), judge는 `config/aidlc-*.yaml`의 `judge_base_url`, user-simulator는 `.env`의
`ANTHROPIC_API_KEY`를 쓴다. 환경 변수는 각 스크립트 머리말에 있다.

```bash
export RLLM_HOME=<rllm home>
A=recipe/eval/aidlc

# 조건 하나 (평가 세트 C6)
AIDLC_BASE_URL=http://127.0.0.1:18001/v1 AIDLC_MODEL=qwen3_5-9b-base AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
  $A/scripts/run_condition.sh c6 8 my-run --task-indices "$(cat $A/data/swebench_pro_feat/c6-indices.txt)"

# 평가 세트 C1, C2, C6 (AIDLC_UAT, AIDLC_UAT_LEVEL, AIDLC_INTERVENTION)
$A/scripts/run_pro_feat.sh my-eval

# 학습 세트 C2, C6 (기본 UAT off; AIDLC_UAT=on으로 켬)
$A/scripts/run_swe_feature_384.sh my-384 8

# 집계
python -m aidlc_exp.analysis.analyze my-eval --md $A/out/runs/my-eval/report.md

# 테스트
python -m pytest -q $A/tests
```

## Hidden atom 만들기

`python -m aidlc_exp.atoms.pipeline <swebench_pro_feat | swe_feature_384> all`이 labels, probe 회차, finalize,
검사를 차례로 돌리고 결과를 `data/<세트>/`에 쓴다. 단계마다 끝난 태스크는 건너뛰므로 중단해도 같은 명령으로
이어서 돈다. probe는 태스크 컨테이너에서 Claude Sonnet을 LiteLLM proxy(:18100)로 부른다.

```bash
(cd $A && set -a && . ./.env && set +a && \
  litellm --config atoms/config/probe-litellm.yaml --host 127.0.0.1 --port 18100 > out/litellm.log 2>&1 &)
python -m aidlc_exp.atoms.pipeline swebench_pro_feat all

# swe-feature 384: 데이터셋 사본 위치를 알려 주고 rLLM dataset을 등록한 뒤
export AIDLC_384_DATASET=<local copy of the swe-feature 384 dataset>
python -m aidlc_exp.atoms.pipeline swe_feature_384 register
python -m aidlc_exp.atoms.pipeline swe_feature_384 all
```

단계별 명령(`labels`, `rounds`, `prepare/probe/grade --round r`, `finalize`, `check`, `status`)은
`python -m aidlc_exp.atoms.pipeline --help`에 있다.
