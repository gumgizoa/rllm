# AI-DLC 벤치마크

AI-DLC workflow를 따르는 coding agent(openhands-sdk)를 평가한다. agent는 단계별로 문서를 쓰고 질문 파일과 gate로 사용자의 답과 승인을 받은 뒤 코드를 쓴다. 사용자 역할은 user-simulator(Claude)가 맡고, Gate Router가 매 turn을 관찰해 workflow 준수를 기록하고 필요하면 개입한다. 채점은 태스크의 숨은 테스트로 한다.

## 조건

| 조건 | agent가 받는 spec | workflow, user-simulator | 비고 |
| --- | --- | --- | --- |
| C1 | 원래 spec | 없음 (일반 OpenHands) | 기준선 |
| C2 | 원래 spec | 있음 | simulator는 모든 atom을 visible로 본다 |
| C6 | hidden atom을 지운 spec | 있음 | 지운 정보는 질문해야 얻는다. `uat: on`이면 마지막에 UAT(숨은 테스트, 실패 피드백 L0-L3) |

spec의 정보 단위를 atom이라 하고, 저장소와 남은 spec으로 알아낼 수 없는 atom만 숨긴다(`atoms/build_atoms_v3.py`의 probe로 판정).

## 태스크 세트

| 세트 | rLLM dataset | 태스크 | atom | 용도 |
| --- | --- | --- | --- | --- |
| SWE-bench Pro V2 Feature subset | `swebenchpro_v2_feat` (`../swebench-pro-v2/prepare_swebenchpro_v2.py`) | 135개, C6는 hidden atom이 있는 106개 | `data/atoms-v3` (이전 실행은 `data/atoms-v2`) | 평가 |
| swe-feature 384 | `swe_feature_384/train` (`atoms/build_atoms_384.py register`) | feat-py 162, feat-go 109, bugfix 113 | `data/atoms-384` (C6 206, C2 178) | GRPO 학습, 추론 |

- Feature subset을 고른 방법은 `docs/subset-selection.md`.
- 384 세트의 bugfix와 hidden atom이 남지 않은 feat 태스크는 C2로, 나머지는 C6로 쓴다. 태스크 이미지는 S3 registry에서 복원했으므로 `RLLM_SKIP_BUILD_IF_EXISTS=1`로 실행한다.

## 디렉터리

| 경로 | 내용 |
| --- | --- |
| `aidlc_exp/` | rLLM harness(`harness.py`), sandbox runner, Gate Router(`router.py`, `workflow.py`, `judge.py`, `qfile.py`, `compliance.py`), user-simulator(`simulator.py`, LiteLLM), UAT runner, 모델 proxy, 공용 경로(`common.py`) |
| `rules/` | agent가 따르는 AI-DLC SWE 규칙. 바꾼 점은 `rules/CHANGES-FROM-V1.md` |
| `config/` | 조건별 agent kwargs(`aidlc-c1/c2/c6.yaml`), user-simulator의 LiteLLM 호출 설정(`sim-*.yaml`), instruction prefix, atom probe, Claude용 LiteLLM proxy와 sampling |
| `scripts/` | `run_condition.sh`(조건 하나), `run_full.sh`(Feature subset C1/C2/C6), `run_384.sh`(384 세트 C2/C6) |
| `datasets/swebench_pro_feat/` | subset 선정 스크립트(`feature_prefilter.py`, `feature_judge.py`, `judge_prompt.py`), 판정 결과, `subset-ids-feat.txt` |
| `datasets/swe_feature_384/` | 384 세트의 C6/C2 task index 목록 |
| `atoms/` | hidden atom 파이프라인: `build_atoms.py`(atoms-v2: 추출, 라벨), `build_atoms_v3.py`(probe로 hidden 판정), `build_atoms_384.py`(384 세트), `atom_audit.py`, 384 실행 스크립트 |
| `analysis/` | 집계와 사후 분석: `analyze.py`, `context_breakdown.py`, `triage_failures.py`, `audit_simulator.py`, `posthoc_overflow.py` |
| `data/` | atom 세트(`atoms-v2`, `atoms-v3`, `atoms-384`, `atoms-384-v2`): 태스크별 `atoms.json`, `original_spec.md`, `agent_spec.md`, probe 상태 |
| `results/` | 실행별 분석 보고서와 그때 쓴 일회성 스크립트, 조건별 판정 로그(`runs/`), 2026-11-17 workflow의 기록(`archive-workflow-2026-11-17/`) |
| `docs/` | 설계(`design/`), 실험 방법(`experiment.md`), 반복 기록(`iterations.md`), 결과(`results.md`), 다음 작업 |
| `tests/` | harness, Gate Router, simulator, 분석 테스트 |
| `archive/` | 지금 실행 경로에 필요하지 않은 도구: `lb_proxy.py`(여러 vLLM 서버 앞의 대화 고정 로드밸런서, 테스트 포함) |
| `out/` | git 제외: rollout(`runs/<run>/`), atom probe rollout(`probe-runs/<atom 세트>/`), 서비스 로그(`logs/`) |
| `.env`, `.cache/` | git 제외: Claude API key, HF 메타데이터와 저장소 clone |

## 설치

`aidlc_exp`는 rllm 환경에 editable로 설치한다. 패키지가 옆의 `rules/`, `config/`, `data/`를 경로로 찾으므로 editable이어야 한다. rLLM(`--agent aidlc_exp.harness:AidlcOpenHandsHarness`)과 학습 코드가 이 패키지를 import한다.

```bash
uv pip install -e recipe/eval/aidlc                # selection extra: tree-sitter (태스크 선별), proxy extra: aiohttp (archive/lb_proxy.py)
bash recipe/eval/scripts/apply_litellm_patches.sh  # user-simulator on Claude 5.x (LiteLLM 1.83.0 patch, --check로 확인)
```

user-simulator는 rLLM처럼 `litellm.completion`으로 모델을 부른다. 모델은 harness의 `sim_model`(LiteLLM 모델 문자열, 기본 `anthropic/claude-sonnet-5-5`, vLLM이면 `hosted_vllm/<served name>`), 요청 설정은 `sim_sampling` 파일(`config/sim-claude-sonnet-5-5.yaml`: effort, prompt caching, server-side fallback; `config/sim-qwen3_8-flash-next.yaml`: api_base, sampling)이다. rLLM은 LiteLLM을 1.83.0에 고정하므로 Claude 5.x 지원(adaptive thinking과 effort, structured output, `extra_body`, thinking 블록 순서 보존)은 `recipe/eval/patches/litellm-1.83.0-claude-5.patch`로 넣는다. 설치나 `uv sync`로 LiteLLM을 다시 깔면 patch가 빠지므로 다시 적용한다(simulator는 patch가 없으면 시작하지 않는다).

## 실행

rllm 저장소 루트에서 실행한다. agent 모델은 OpenAI 호환 endpoint(`AIDLC_BASE_URL`, 여러 vLLM 서버를 하나로 묶으려면 `archive/lb_proxy.py`), judge는 `config/aidlc-*.yaml`의 `judge_base_url`, user-simulator는 `.env`의 `ANTHROPIC_API_KEY`를 쓴다.

```bash
# Feature subset, 조건 하나 (C6, atoms-v3)
AIDLC_BASE_URL=http://127.0.0.1:18001/v1 AIDLC_MODEL=qwen3_5-9b-base \
  AIDLC_SAMPLING=recipe/eval/config/qwen3_5.yaml \
  recipe/eval/aidlc/scripts/run_condition.sh c6 8 my-run --task-indices "$(cat recipe/eval/aidlc/data/atoms-v3/c6-task-indices.txt)"

# 384 세트 전체 (C6 206 + C2 178, UAT 없음)
recipe/eval/aidlc/scripts/run_384.sh my-384-run 8

# 집계
python recipe/eval/aidlc/analysis/analyze.py my-run

# 테스트
python -m pytest -q recipe/eval/aidlc/tests
```

자세한 실행 방법과 환경 변수는 `docs/experiment.md` 2장과 각 스크립트의 머리말에 있다. 코드의 "design doc section N"은 `docs/design/experiment-design-v0.md`의 장이다.

## 결과

2026-11-17 최종 실행(Qwen3.8-Flash-Next, Feature subset, atoms-v2): C1 94.8%, C2 80.0%, C6-L2 72.6%. AI-DLC 조건의 실패는 거의 모두 context 초과였다. 이후 실행과 해석은 `docs/results.md`와 `results/`에 있다.
