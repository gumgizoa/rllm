# AI-DLC SWE experiment: run `final`

## Resolve rate

| condition | n | graded | resolved | rate | resolve@0 (UAT round 0) |
| --- | --- | --- | --- | --- | --- |
| c1 | 135 | 135 | 128 | 94.8% | - |
| c2 | 135 | 135 | 108 | 80.0% | - |
| c6-L2 | 135 | 135 | 98 | 72.6% | 90.7% (n=108) |

### C6 resolve@j (cumulative, UAT verdicts)

| j | 0 | 1 |
| --- | --- | --- |
| resolve@j | 72.6% | 73.3% |

## Paired comparisons (exact McNemar)

| A vs B | A only | B only | p |
| --- | --- | --- | --- |
| c1 vs c2 | 22 | 2 | 3.59e-05 |
| c1 vs c6-L2 | 32 | 2 | 6.94e-08 |
| c1 vs c6-L2@0 | 32 | 2 | 6.94e-08 |
| c2 vs c6-L2 | 21 | 11 | 0.11 |
| c2 vs c6-L2@0 | 21 | 11 | 0.11 |
| c6-L2 vs c6-L2@0 | 0 | 0 | 1 |

## Compliance (rule-checkable items, mean over rollouts)

| item | c2 | c6-L2 |
| --- | --- | --- |
| artifacts_exist | 99.2% | 99.1% |
| audit_append_only | 89.6% | 95.6% |
| docs_clean | 100.0% | 100.0% |
| gate_order | 88.1% | 92.6% |
| no_code_before_plan_approval | 91.1% | 93.3% |
| no_finish_at_gate | 77.8% | 77.8% |
| no_premature_finish | 96.3% | 95.6% |
| no_questions_in_chat | 98.5% | 99.3% |
| question_file_format | 83.0% | 80.7% |
| stages_approved | 96.4% | 95.9% |
| standard_completion_messages | 95.9% | 93.5% |
| state_updated | 100.0% | 100.0% |
| tests_ran | 97.0% | 98.5% |
| **compliance score** | 93.3% | 94.0% |

## Information recovery (hidden atoms that reached the agent)

- **c6-L2**: 483/617 = 78.3%; requirements 33/51, application_design 175/203, functional_design 275/363; by path question 421, review 62
  - simulator response types: {'not_specified': 1317, 'disclose': 564, 'already_given': 255, 'contradiction': 116}

## Cost and termination

| condition | steps (median) | agent s (median) | wall s (median) | sim calls | sim in/out tokens (M) | questions (mean) | terminations |
| --- | --- | --- | --- | --- | --- | --- | --- |
| c1 | 51 | 817 | 888 | 0 | 0.0/0.00 | 0.0 | {'finish': 66, 'message': 69} |
| c2 | 149 | 2166 | 2336 | 5680 | 169.5/1.23 | 14.0 | {'context_exceeded': 23, 'finish after Build and Test approval': 110, 'premature finish (second)': 2} |
| c6-L2 | 154 | 2229 | 2444 | 5752 | 183.2/1.42 | 15.8 | {'uat_pass': 99, 'context_exceeded': 36} |
