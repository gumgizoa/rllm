# agentos_bugfix 인수인계

Agentic Intelligence Lab  
1 12월, 2026

agentos_bugfix의 지침 문서와 rubric을 이어서 작업할 사람을 위한 문서.

- 변경 이력과 근거 수치는 [CHANGES.md](CHANGES.md)에 날짜순으로 있음. 여기에는 어디를 고치고 무엇으로 확인하는지만 적음
- 기준: 커밋 71c30fdc + rubric 고정(12-01, 커밋 전)

## 1 개요

- agentos_v2(Agent OS v2.1.1)에서 버그 수정에 필요 없는 단계를 뺀 wf
- 과정: overview.md → shape-spec(requirements.md 작성) → write-spec(spec.md 작성) → create-tasks(tasks.md 작성) → implement-tasks(코드 수정 → 검증 → 보고서)
- 산출물 위치: `/tmp/agent-os/specs/<YYYY-MM-DD>-<name>/` (저장소 밖)
- agentos_v2와 다른 점은 CHANGES.md 앞부분의 표에 있음
  - B1~B9: 뺀 것
  - T1~T12: 바꾼 것
  - G: 데이터셋 한 가지에 맞춰져 있던 문구 일반화
- reward: `0.7 * verifier * (0.7 + 0.3 * compliance) + 0.3 * penalty`
  - 설정 파일: `config/variant/openhands_9b_agentos_bugfix_swegym_reward_floor_pen03_fmtcut.yaml`

## 2 rubric

`reward/rubric.yaml`, 172개 항목

| 종류 | 수 | 비고 |
| --- | --- | --- |
| 검사가 있는 항목 | 140 | compliance에 들어감 |
| 감점 항목 | 10 | compliance에 안 들어감. penalty 신호로 따로 나감 |
| 검사 없는 문장 | 22 | 문서에는 있지만 채점하지 않음. 이유는 항목 메모에 있음 |

- 가중치: must 1.0, should 0.25
- compliance: 순서, 과정, 단계별 신호의 평균
  - 단계 점수 = 구조 점수 × 내용 점수. 보고서가 없으면 구현 단계가 0점이 됨
- penalty: 다섯 묶음(`plan_files`, `phase2_run`, `phase2_fail`, `phase3_run`, `phase3_fail`)의 평균

## 3 파일

| 경로 | 내용 | 고치는 법 |
| --- | --- | --- |
| `docs/commands/` | 명령 문서 4개 | 직접 고치지 않음. `build.py` 를 고치고 빌드 |
| `docs/overview.md`, `instruction.md`, `system-prompt.j2` | 진입 문서, 과제에 붙는 지시, system prompt | 직접 |
| `build.py` | agentos_v2 렌더 + 이 wf의 삭제·변경 | 직접 |
| `reward/rubric.yaml` | 채점 항목. 이 파일이 원본임 | 직접. 고친 뒤 `check_rubric.py` 실행 |
| `check_rubric.py` | 인용 줄 번호·문서 해시 맞춤, 자가 검증 | 직접 |
| `reward/penalty.py`, `penalty_tests.py` | 감점 항목 코드 | 직접 |
| `selftest_golden.py` | 모범 합성 실행과 악용 변형 | 직접 |
| `../agentos_v2/reward/checks.py` | 보고서·tasks.md 검사 | 직접. agentos_v2에도 적용됨 |
| `../../workflow_rubric/` | 채점 엔진 | 직접. 모든 wf에 적용됨 |
| `../../tests/test_agentos_bugfix.py` | 테스트 | 직접 |

## 4 rubric 고치는 법

12-01부터 `reward/rubric.yaml` 을 직접 고침. 그 전에는 agentos_v2 rubric에서 매번 유도했음 (`derive_rubric.py`, `review_steps.py`. 삭제함).

1. `rubric.yaml` 의 항목을 고침
2. `check_rubric.py` 실행
   - 항목의 인용문(`sources[].quote`)을 문서에서 다시 찾아 줄 번호(`lines`)를 맞춤
   - 문서의 sha256을 맞춤
   - 모범 실행과 변형을 채점해 `generated.selftest` 에 기록
3. 테스트 실행

주의할 것

- 문서 문장을 바꾸면 그 문장을 인용하던 항목이 "quote not found"로 나옴. 인용문을 새 문장에 맞게 고치거나 출처를 뺌
- `modality_evidence` 안의 줄 번호는 맞춰 주지 않음. 채점에는 쓰이지 않지만, 유도되는 wf의 derive가 이 번호를 읽음. 문서의 줄 수가 바뀌면 손으로 옮겨야 그쪽 테스트가 통과함 (CHANGES.md 12-02 절)
- 판정이 wf와 무관하게 틀린 것은 공용 검사의 기본 동작으로 고침. 문서 문장에 근거한 것은 항목의 파라미터로 둠
- 이 rubric에서 유도되는 wf가 있음. rubric이나 감점 코드를 바꾸면 그쪽 derive를 다시 돌리고 `tests/` 전체를 확인
- agentos_v2 rubric이 바뀌어도 자동으로 따라오지 않음. 필요한 변경은 손으로 옮김
- 예전 유도 과정에서 무엇을 왜 바꿨는지는 CHANGES.md와 git 이력(`derive_rubric.py`, 71c30fdc)에 있음

## 5 수정 후 확인

- python: `/home/ubuntu/rllm/.venv/bin/python` (`python` 은 PATH에 없음)
- 저장소 루트에서 실행

```bash
# 문서를 고쳤을 때. upstream agent-os v2.1.1 worktree 필요
python -m recipe.grpo.qwen3_5.workflows.agentos_bugfix.build --upstream <v2.1.1 worktree>

# rubric을 고쳤거나 문서를 고쳤을 때. --check 를 붙이면 쓰지 않고 검사만
python -m recipe.grpo.qwen3_5.workflows.agentos_bugfix.check_rubric

# 테스트
python -m pytest recipe/grpo/qwen3_5/tests/test_agentos_bugfix.py -q
python -m pytest recipe/grpo/qwen3_5/tests -q

# 저장된 실행 재채점
python recipe/grpo/qwen3_5/scripts/rescore_compliance.py <episodes_dir> --workflow agentos_bugfix --compare
```

- 통과 기준: selftest `passed`, golden 1.0, 악용 변형이 각 한도 아래
- 재채점 대상: step27 평가 499건 (`/opt/dlami/nvme/rllm-home/eval_results/wfvar/agentos_bugfix__step27_x1`)
  - 지금보다 앞선 문서로 돌린 실행임. 그 뒤 넣은 문장(T10, T11, T12, `| tail`)은 받지 않음
- 끝나면 CHANGES.md 끝에 절 추가: 무엇을 왜 바꿨는지, 재채점에서 바뀐 판정 수, 확인한 명령

## 6 지금까지 한 것

| 날짜 | 내용 | CHANGES.md |
| --- | --- | --- |
| 11-13 ~ 11-14 | 채점기 1차, 평가 | 60행, 170행 |
| 11-19 ~ 11-20 | 감점 항목 통일, 자체 점검 미달 해결 | 187행 ~ 224행 |
| 11-21 | 보상 검토 반영 (단계 구간·순서, tasks.md 계획과 체크, 테스트 실패 다루기) | 239행 ~ 717행. 요약은 717행 |
| 11-26 | 문서의 이모지 제거(T12). 한 가지 행동이 한 항목만 깎이게 수정 | 904행 |
| 11-27 | rubric 검토 A~K 그룹 | 933행 ~ 1110행 |
| 12-01 | 판정 오류 수정을 공용 동작으로. 11-27 검토를 이 wf에 적용 | 1121행, 1163행 |
| 12-01 | rubric.yaml을 원본으로 고정. derive 삭제 | 끝에서 네 번째 절 |
| 12-02 | implement-tasks PHASE 2의 테스트 불릿 2개를 6개로 나눔 (문장은 그대로) | 끝에서 세 번째 절 |
| 12-02 | 마지막 하위 task를 체크하는 시점을 한 곳에서 말하게 함 (32행에 한 문장) | 끝에서 두 번째 절 |

### 6.1 11-27 rubric 검토

- create-tasks, implement-tasks 항목을 저장 실행 600건의 원본 명령·산출물과 대조함
- 파생 rubric에서 먼저 하고 12-01에 이 wf에 적용함
- **shape-spec, write-spec 항목은 검토하지 않음**
- 적용 결과 (499건 재채점)

| | 적용 전 | 공용 동작 수정 후 | 검토 전체 적용 후 |
| --- | --- | --- | --- |
| 항목 수 | 173 | 173 | 172 |
| compliance | 0.8602 | 0.8675 | **0.8789** |
| penalty | 0.7347 | 0.6946 | **0.6827** |

- 문서 변경은 implement-tasks.md 세 줄
  - 19행: "tasks.md를 다시 읽고" 삭제
  - 39행, 133행: 테스트 출력은 `| tail` 로 줄이고 요약 줄이 보이게 함
- 검토 문서: `/home/ubuntu/agentos_bugfix_s7-rubric-검토/` (저장소 밖. 이 장비에만 있음)
  - **`00-요약.md` 의 "검토와 계획만 했다"는 낡은 내용임.** 대부분 구현됨. 실제 상태는 아래 표와 CHANGES.md
  - 문서 안의 항목 수와 통과율은 검토 대상 rubric의 값이라 이 wf와 다름

### 6.2 검토에서 결정이 필요했던 것

| 번호 | 내용 | 결과 |
| --- | --- | --- |
| A-2, A-3 | 단계 점수를 곱셈에서 가중 평균으로 | **보류** |
| E-5 | 순서 신호를 과정 신호에 넣을지 | 그대로 둠 |
| I-1 | 감점 신호를 묶음 평균으로 | 구현 |
| G-2 | `suite_run` 을 마지막 코드 수정 뒤의 실행으로 | 구현 (공용) |
| D-2 | 비교할 실행이 없으면 보고서 항목 해당 없음 | 구현 (공용) |
| G-1 | 테스트 요약 줄이 보이게 하라는 문장 | 구현 (문서) |
| A-5 | spec 폴더를 지우지 말라는 문장 | **미반영으로 보임.** CHANGES.md에 기록 없음 |
| E-1 | `read.tasks` 를 기록만 | 문서 문장과 항목을 모두 삭제 |
| F-1 | `later_edits` 가 task 줄만 보게 | 구현 |
| C-4 | Verifier 고정 문구를 기록만 | 구현 |
| J-2 | 저장소의 새 테스트 파일 감점 | 그대로 둠 |
| X-1, X-2 | 자기 테스트가 실패인데 `All Passing`, 검사를 덜어내 통과시킨 테스트 | 구현 |

## 7 남은 것

- 집계 방식(A-2, A-3) 결정
- A-5 문장을 넣을지 결정
- shape-spec, write-spec 항목 검토
- 지금 문서로 돌린 실행이 없음. 문서 문장을 바꾼 효과는 재지 못함 (T3, T7, T8, T10, T11 포함)
- 검토가 실패 사례 위주임. 통과하면 안 되는데 통과한 사례는 보지 않음. 감점 항목의 판정 근거도 원문과 대조하지 않음
- 예전 기록에는 `related_tests` 가 없어 `suite_run` 이 재채점에서 판정 불가로 나옴 (499건 중 94건). 새로 저장되는 실행에는 없는 문제
- 12-01 변경 후 implement-tasks 전에 코드를 고친 실행의 감점이 줄어듦. `repo_write` 가 없어지고 순서 항목만 남는데, 사슬이 9쌍이라 한 쌍의 몫이 작음 (합성 실행 기준 compliance 0.95 미만 → 0.979)
