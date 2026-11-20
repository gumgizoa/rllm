# AI-DLC SWE 실험 (SWE-bench Pro V2 Feature subset)

AI-DLC workflow를 따르는 coding agent(openhands-sdk)를 SWE-bench Pro V2의 기능 개발 태스크 135개에서 평가한다. user-simulator(Claude)가 사용자 역할로 질문에 답하고 gate를 승인한다. 조건은 셋이다.

- **C1**: 원래 spec, workflow 없음(일반 OpenHands).
- **C2**: 원래 spec, AI-DLC workflow와 user-simulator.
- **C6-L2**: 일부 정보(hidden atom)를 지운 spec, AI-DLC workflow와 user-simulator, 마지막에 UAT(숨은 테스트, 실패하면 L2 피드백). 최종 실행은 atoms-v2를 썼다. 저장소로 알아낼 수 없는 정보만 감춘 atoms-v3(106개 태스크)를 다음 실행에 쓴다.

최종 실행 결과(2026-11-17): C1 94.8%, C2 80.0%, C6-L2 72.6%. AI-DLC 조건의 실패는 거의 모두 context 초과다. 자세한 내용은 `docs/results.md`.

## 문서

| 문서 | 내용 |
| --- | --- |
| `docs/subset-selection.md` | 642개에서 Feature 개발 135개를 고른 방법과 결과 |
| `docs/design/` | 설계 당시 문서: 설계 결정(`experiment-design-v0.md`), simulator prompt 초안, task brief 예시 |
| `docs/experiment.md` | 구현, 실행 방법, 설계와 달라진 점, 인프라 문제 |
| `docs/iterations.md` | 반복 실험(iteration 1-10c), 최종 실행, overflow 재실행의 기록 |
| `docs/results.md` | 최종 실행 결과와 해석, 설정 결함 점검, hidden atom 감사 |
| `docs/next-steps.md` | 다음 작업: hidden atom 재구성, workflow 간소화, gate 정적 검사 |
| `aidlc-swe-rules/CHANGES-FROM-V1.md` | AI-DLC v1.0.1 규칙에서 바꾼 점 |

## 파일

| 경로 | 내용 |
| --- | --- |
| `common.py` | 공용 경로와 로딩(태스크, HF 메타데이터, 조건별 판정 로그, `.env`) |
| `feature_prefilter.py`, `feature_judge.py`, `judge_prompt.py` | subset 선정 1단계(새 컴포넌트 비율), 2단계(LLM 의도 분류) |
| `subset-ids-feat.txt` | subset 135개 id |
| `build_atoms.py` | spec 불완전화 atoms-v2(atom 추출, 라벨, hidden 선택, agent spec 작성, 검증). 결과 `out/atoms/` |
| `build_atoms_v3.py` | hidden atom 재구성 atoms-v3: 태스크 컨테이너에서 Sonnet이 저장소를 보고 답할 수 있는지 probe, C6용 atom 작성. 결과 `out/atoms-v3/`, probe 실행은 `out/atoms-v3/runs/` |
| `aidlc-swe-rules/` | agent가 따르는 AI-DLC SWE 규칙 |
| `aidlc_exp/` | rLLM harness, sandbox runner, Gate Router, question file, user-simulator, UAT runner, 모델 proxy |
| `config/` | 조건별 agent kwargs(c2/c6는 기본으로 atoms-v3를 쓴다), atom probe(`atom-probe.yaml`), Claude용 LiteLLM proxy와 sampling |
| `run_condition.sh`, `run_full.sh` | 조건 하나 / 세 조건 실행(`run_full.sh`는 atoms-v3의 106개 태스크) |
| `analyze.py`, `posthoc_overflow.py`, `context_breakdown.py`, `triage_failures.py`, `audit_simulator.py`, `atom_audit.py` | 집계와 사후 분석. rollout마다 `summary.json`의 `atoms_dir`로 그 rollout이 쓴 atom을 읽는다 |
| `out/` | 산출물. subset 판정(`*.jsonl`), atom(`atoms/`), 실행별 요약(`runs/<run>/`). rollout 원본은 git에 넣지 않는다 |
| `.env`, `.cache/` | Claude API key, HF 메타데이터와 저장소 clone (git 제외) |

실행 방법은 `docs/experiment.md` 2장에 있다. 스크립트는 rllm 저장소 루트나 이 디렉터리에서 실행하고, 의존성은 PEP 723 헤더(`uv run --script`)나 rllm 환경(`aidlc_exp`)을 쓴다. 코드의 "design doc section N"은 `docs/design/experiment-design-v0.md`의 장이다.
