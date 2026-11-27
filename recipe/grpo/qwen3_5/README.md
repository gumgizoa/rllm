# Qwen3.5-9B Native SWE GRPO (verl)

GRPO training for a **native rLLM** SWE agent — `AgentFlowEngine`, not the Harbor runtime.

|                       | `examples/harbor_swe`             | This recipe                                                        |
| --------------------- | --------------------------------- | ------------------------------------------------------------------ |
| Engine                | `RemoteAgentFlowEngine`           | `AgentFlowEngine`                                                    |
| Sandbox / agent / verifier | Harbor `Trial.run()`         | `SandboxTaskHooks` + `OpenHandsSdkHarness` + `ShellScriptEvaluator`  |
| Backend               | tinker                            | **verl**                                                             |
| Model                 | -                                 | Qwen/Qwen3.5-9B, 256K context, 8 x H200                               |
| Train data            | `harbor:swesmith`                 | `swe_mix_train` (182 swe_feat + 539 SWE-RL v3 tasks, 721 in all)      |
| Val data              | `harbor:swebench-verified`        | `swebenchpro_v2_strat50` (50 SWE-bench Pro V2 tasks)                  |

`rllm.remote_runtime.enabled=false` throughout. Harbor task trees (SWE-bench Pro V2, and
SWE-bench Verified for the 4B-era datasets) are used **only as a source of task directories**
(`task.toml` + `environment/Dockerfile` + `tests/test.sh`); the Harbor runtime, Harbor agent
scaffolds and Harbor's agent packages are not involved.

Rollout path per task:

```
SandboxTaskHooks       docker run <task image> (+ agent-image mount, .git hidden)
OpenHandsSdkHarness    openhands-sdk runner *inside* the sandbox (recipe.harness, default)
MiniSweAgentHarness    mini-swe-agent CLI *inside* the sandbox   (recipe.harness=mini-swe-agent)
  └─ litellm ────────► rLLM model gateway (host.docker.internal) ──► vLLM (verl rollout)
GatewayManager         captures prompt/completion token ids + logprobs
ShellScriptEvaluator   /tests/test.sh → /logs/verifier/reward.txt → reward
```

## Setup

### 1. Base environment

Once per machine or container. See `LEARN.md` for the reasoning behind each step.

```bash
apt-get update && apt-get install -y git curl
# Harbor tasks and this recipe's sandboxes both talk to a Docker daemon.
apt-get install -y docker.io docker-compose-v2

curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.12

cd /workspace/rllm
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[verl,harbor]"
```

**`uv pip install`, never `uv sync` / `uv run` / `uv add`.** The repo gitignores
`uv.lock` on purpose (cuda-version-specific packages), so the declarative half of
uv has no lockfile to work from: a bare `uv run` sees no record that the `verl` and
`harbor` extras are in use and offers to uninstall 177 packages. Run things with
`source .venv/bin/activate && python ...`, or `uv run --no-sync`. Even
`uv sync --extra verl --extra harbor` is wrong here - the lock solves 17 extras
across python 3.10-3.15 at once, which drags real packages *down* (ray 2.58.0 ->
2.55.1, tensordict 0.10.0 -> 0.8.3 against torch 2.11).

**If the repo is on network storage, put the venv elsewhere.** uv hardlinks from
its cache, and a cache and venv on different filesystems fall back to full copies
(`Failed to hardlink files; falling back to full copy` - a performance warning, not
an error; measured at 23 s per package). Build the venv on local disk and symlink
it in:

```bash
uv venv --python 3.12 /root/venvs/rllm
source /root/venvs/rllm/bin/activate
cd /workspace/rllm && uv pip install -e ".[verl,harbor]"
ln -s /root/venvs/rllm /workspace/rllm/.venv
```

The symlink is what makes the two ways uv finds an environment agree: `VIRTUAL_ENV`
when you have activated, and `./.venv` when you have not. Both then land on
`/root/venvs/rllm`. Note that a venv on the container's writable layer does not
survive recreating the container, while the symlink on network storage does - a
new container starts from this step again.

**Host driver older than the CUDA stack.** `.[verl]` resolves to a CUDA 13 stack
(torch 2.11.0+cu130, the vLLM 0.22.1 CUDA-13 wheel), which needs a driver API of
13000. A host on an R550 driver (`nvidia-smi` says CUDA 12.4, e.g. H200-9) reports
12040 and torch fails at CUDA init with "NVIDIA driver too old". The fix stays
inside the container: NVIDIA's forward-compatibility package ships a user-space
`libcuda` that runs on the older kernel driver.

```bash
apt-get update && apt-get install -y cuda-compat-13-0
export LD_LIBRARY_PATH=/usr/local/cuda-13.0/compat:${LD_LIBRARY_PATH:-}
# Verify: 13000 expected (12040 = the host driver is still being used)
python -c "import ctypes; l=ctypes.CDLL('libcuda.so.1'); v=ctypes.c_int(); l.cuInit(0); l.cuDriverGetVersion(ctypes.byref(v)); print(v.value)"
```

Put the `LD_LIBRARY_PATH` line in `recipe/grpo/qwen3_5/.env` as well (step 2):
`train_verl.sh` exports the file, and every Ray worker and vLLM server inherits it.
A shell-only export reaches the launcher and nothing else. Two caveats: mounting
the compat directory at `/usr/local/cuda/compat` and relying on the container
toolkit hook did *not* pick it up here, only the explicit `LD_LIBRARY_PATH` did;
and NVIDIA's compatibility table lists R535/R570 for `cuda-compat-13-0`, not R550,
so on R550 this is measured-to-work rather than supported (bf16 matmul and
allocation checked on H200-9). `cuda-compat-12-9` is not enough for this stack:
it lifts the API to 12090, which only a cu129-pinned install would accept.

### 2. Recipe environment

```bash
cp recipe/grpo/qwen3_5/.env.example recipe/grpo/qwen3_5/.env
$EDITOR recipe/grpo/qwen3_5/.env          # RLLM_HOME, HF_HOME at minimum

# train_verl.sh sources this file itself, but the setup steps below run in your
# own shell and need the same values.
set -a && source recipe/grpo/qwen3_5/.env && set +a
```

`.env` is gitignored; `.env.example` documents what each variable is for and what
actually constrains it. Two things worth knowing before picking paths:

* **`RLLM_HOME` is the only one that may need to be a host path.** Harbor
  bind-mounts `$RLLM_HOME/harbor_trials/<trial>/verifier` into the task container
  and the *host* docker daemon resolves that string, so a container-only path
  leaves `reward.txt` on the host and every task ends in `RewardFileNotFoundError`.
  That is Harbor evaluation (`recipe/eval`). **This recipe does not need it**: the
  native path never bind-mounts - `tests/` go in as a tar stream, the verifier runs
  in the same sandbox, and its reward comes back over `sandbox.exec("cat ...")`.
* **Capacity is the other constraint, and it is separate.** The model snapshot is
  19.3 GB, each FSDP checkpoint ~130 GB (`RLLM_CKPT_DIR`, see Run), and the SWE task
  images run to hundreds of GB. In a container the default
  locations (`~/.cache/huggingface`, `~/.rllm`) sit on the writable layer, which is
  usually the small filesystem and is shared with every other container on that
  disk. Check any path with `findmnt -no SOURCE,FSTYPE -T <path>`.

`train_verl.sh` refuses to launch if `RLLM_HOME`, `HF_HOME` or `VIRTUAL_ENV` is
unset, because the failure it prevents is silent: a `rllm dataset pull` that ran
under a different `RLLM_HOME` does not produce "dataset not found", it produces
training on a *different* dataset.

### 3. Recipe packages, patches and data

```bash
# Fused kernels for Qwen3.5's linear-attention layers -- not optional, see below.
uv pip install flash-linear-attention==0.5.2

# Backport verl PR #6660 (in v0.9.0; rLLM pins verl==0.8.0). Fixes Qwen3.5 linear
# attention under sequence packing and Ulysses SP. Idempotent; --revert undoes it.
bash recipe/grpo/qwen3_5/scripts/apply_verl_patches.sh
```

The datasets `config/config.yaml` names are registered under `$RLLM_HOME/datasets` with the
eval recipe's SWE-bench Pro V2 builder (`recipe/eval/swebench-pro-v2/prepare_swebenchpro_v2.py
--ids <id list> --name <name>`, which declares `[environment] workdir = "/app"` so
`hide_git_history` can find the repo) and the native task-per-directory layout for the rest.

Validation is `swebenchpro_v2_strat50`: 50 SWE-bench Pro V2 tasks, stratified by repository
and by how the base model did on them, so the val score has headroom in both directions.

The training split `recipe.train_dataset=swe_mix_train` is two sets registered as one:

* **182 swe_feat tasks** - swe_feat is a set of Python feature-implementation tasks in the
  native sandbox layout. Every task was rolled out 4 times with Qwen3.5-9B under this harness
  (`rllm eval --agent openhands-sdk --hide-git-history`), and the 0/4 tasks got 4 more
  attempts. The split keeps the 158 tasks solved 1-3 times in the first 4 attempts plus the 24
  solved only in the extra attempts. Tasks solved 4/4 are out (every group would score 1.0, so
  the leave-one-out estimator gives them zero advantage), and so are tasks never solved in 8
  attempts. Every task's image has to exist locally under the tag `task.toml` names before
  training starts; a missing image fails at setup and not mid-run.
* **539 SWE-RL v3 tasks** - the 540 tasks of its 1-7/8 training lists, minus one whose tests
  need a multicast-capable network interface rLLM's isolated sandbox network does not have.
  The installed copies were adapted to load in stock Harbor and to pass their oracle with the
  history hidden; each dataset's `RLLM_LOCAL_CHANGES.md` records the edits.

Both are picked the same way: **tasks the starting policy solves sometimes**. A task the
policy always solves or never solves gives a GRPO group with zero reward spread, which is a
zero gradient (see [What a healthy step looks like](#what-a-healthy-step-looks-like)).

`prepare_datasets.py` is the 4B-era builder and still works; it registers two small
benchmarks under `$RLLM_HOME/datasets` from `harbor:swebench-verified` and SWE-smith
(`rllm dataset pull harbor:swebench-verified`, then
`python recipe/grpo/qwen3_5/scripts/prepare_datasets.py --train-limit 24`):

* **`swebench_verified_local/test`** — every SWE-bench Verified task whose
  `swebench/sweb.eval.x86_64.*` base image is already in the local Docker daemon. The full
  500-task set needs ~2 TB of images, so validation is pinned to what is pre-pulled. Task dirs
  are copied out of the Harbor cache so this recipe owns their timeouts.

  Pin the split with `--val-ids` (a file of task ids, or a comma-separated list). Without a pin
  the split is *whatever is currently pulled*, so landing one more base image silently changes
  what the val numbers mean; with one, a missing image is a hard error instead of a quietly
  smaller set. `recipe/grpo/qwen3_5/val_tasks_swebenchverified_30.txt` is the pinned set.

  **Pick for headroom, not for scorability.** The first ten were the smallest-test-scope
  instance per repo out of the `<15 min fix` bucket -- chosen to avoid unscorable tasks, but
  that filter selects the easiest of the easy, and the *untrained* 4B policy scored 8/10 on
  them. A val set at 0.8 before training measures nothing: RL has two points of headroom and
  six steps to show them. The pinned list rebalances across `difficulty` and still
  oracle-screens clean.

  `--val-name` builds a variant side by side. Rebuilding a name deletes and recopies its task
  dirs, which pulls them out from under a run already pointing at them -- the val twin of the
  same warning on `--train-name`.
* **`rllm_swesmith_fn50/train`** — a round-robin slice of `kylemontgomery/swesmith-filtered`,
  one task per repo, so a smoke run sees repo diversity without pulling all ~4.7K images.

  **Filter by mutation kind or the run learns nothing.** SWE-smith names tasks
  `<repo>.<sha>.<kind>__<hash>`, and the kind is the only difficulty signal there is -- the
  adapter stamps `difficulty = "hard"` on every task, so `task.toml` cannot separate them. An
  unfiltered round-robin comes out ~47% `combine_file` (several bugs merged into one file). On
  such a 50-task slice the untrained 4B policy scored **0/88**: every GRPO group had reward std
  0, so `advantage/mean`, `actor/pg_loss` and `grad_norm` were all exactly `0.0` and the weights
  never moved, while the oracle scored 50/50 on the same tasks. The default `--train-kinds`
  keeps `func_pm_*` (single-line edits to one function) and `func_basic` (one function
  rewritten). `--train-pool` sets how many task dirs to download before filtering -- the filter
  discards most of the pool, so it wants to be several times `--train-limit`.

**Time limits no longer live in `task.toml`.** `rllm.timeouts` in `rllm_grpo.yaml` sets
them for every task of every dataset (`rllm/timeouts.py`): a **4800 s rollout budget** for
agent + verifier together, an **agent limit of 3600 s** (SWE-Master's
`agent.trajectory_timeout`), and a **verifier limit of 1000 s**. The verifier's time is
reserved out of the budget first, so the agent runs under `min(3600, 4800 - 1000) = 3600 s`
and a rollout that exhausts the agent's share still gets graded. Set in the config, these win
over whatever `[agent]` / `[verifier] timeout_sec` a task ships with; set to `null`, the task's
values apply, then the `RLLM_*_TIMEOUT_S` environment variables. A limit of 0 or less is
rejected rather than read as "no limit". Edit them in the config, not in the task dirs.

### Screen the data with the oracle first

The oracle harness runs `solution/solve.sh` and then the real verifier, with no LLM. It is the
cheapest way to prove that a task's image, verifier and reward file all work before spending
rollouts on it:

```bash
rllm eval swebenchpro_v2_strat50 --agent oracle --sandbox-backend docker --hide-git-history \
    --split test --concurrency 8 --no-ui \
    --base-url http://127.0.0.1:1/v1 --model oracle-dummy
```

Run it with `--hide-git-history`, because that is how training runs: a `solve.sh` that does
`git checkout <base>` passes with the history in place and fails without it (the SWE-RL v3
copies needed exactly that edit). A task that scores 0 here can never be solved by a policy
either. `prepare_datasets.py` drops the ones found that way for its own datasets - see
`UNSCORABLE` (`astropy__astropy-7606`, whose `PASS_TO_PASS` list names
`test_compose_roundtrip[]`, a pytest param id that never appears in the classic-style output
the SWE-bench log parser reads).

Note the `--base-url`/`--model` flags: the oracle never calls an LLM, but `rllm eval` still
refuses to start without a configured provider, so point it at a dead port.

## Run

```bash
# 1 batch, 2 tasks x 4 rollouts -- "does it run?"
bash recipe/grpo/qwen3_5/smoke_test.sh

# the defaults: 721 tasks / 32 per step = 22 steps per epoch, 3 epochs,
# validating before training and every 3 steps, a checkpoint every 3 steps
bash recipe/grpo/qwen3_5/train_verl.sh
```

Checkpoints go under `RLLM_CKPT_DIR` (`.env`; default `$RLLM_HOME/checkpoints`), not verl's
cwd-relative default, because the repo may sit on network storage. One FSDP checkpoint is
bf16 weights plus fp32 Adam state over 9.41B parameters, on the order of 130 GB;
`max_actor_ckpt_to_keep=5` bounds the volume.

**Every run gets its own episode directory.** `train_verl.sh` stamps `RLLM_RUN_ID`
(`train.py` sets one too, so a bare `python train.py` is covered) and
`episode_log_dir` interpolates it. Without it the path stopped at
`<project>/<experiment>`, which is stable across runs: a second run of the same
experiment merged its episodes into the first run's `train_step_N_epoch_0`, and
for steps where both runs drew the same tasks in the same order the episode
filenames collided and the earlier run's files were **overwritten**. The
transcript under `logs/` carries the same id, so a log and its episodes pair up.

**Where the knobs live.** All of them are in `config/`; `train_verl.sh` only sets up the
environment, opens a transcript and execs. The split across the three YAML files is by
*owner* (recipe / rLLM / verl). One decision spans owners and has to be kept consistent by
hand: `max_prompt_length + max_response_length` (`rllm_grpo.yaml`) must equal
`max_model_len` (`verl_trainer.yaml`). Those two set the padded width of every training row
and `rllm/trainer/verl/transform.py:38` truncates an overrun *silently*, so a stale value
here does not fail — it quietly drops the tail of every long episode.

**Harness.** `recipe.harness` picks the agent that runs inside the sandbox:
`openhands-sdk` (default) or `mini-swe-agent`, the same two the native `rllm eval` path
runs. `recipe.agent_step_limit` is the turn budget for either (openhands-sdk
`max_iteration_per_run`, mini-swe-agent `agent.step_limit`); for openhands-sdk,
`recipe.openhands_default_tools` is `rllm eval`'s `include_default_tools` and
`recipe.openhands_strict_tool_calls` its `strict_tool_calls`. Both harnesses
expose `step_limit`, which is what lets the engine stamp `max_turns_exceeded` and
`budget_reward_scale` apply: the agent stops on its cap without reporting it (openhands-sdk
logs an error internally and exits 0), so the engine counts gateway traces against the
budget. Two things differ for openhands-sdk. Its system prompt and tool specs are ~7.2K
tokens before the issue statement, which is why `max_prompt_length` is 16384 (the padded
prompt is cut from the *left* when it overruns, so an 8K width would have dropped the head
of the system prompt). And observations come back as `role=tool` messages rather than user
messages, so Qwen3.5's stock template already keeps every turn's `<think>` block for it;
`preserve_thinking` below is still what keeps the prefix chain intact if the SDK ever
injects a user message (its stuck-detector nudge).

**Strict tool calls.** openhands-sdk repairs a wrong tool call before running it:
`str_replace` / `str_replace_editor` become `file_editor`, `bash` / `command` become
`terminal`, a missing `file_editor` `command` is inferred, JSON-string lists are decoded, and
so on (`openhands.sdk.agent.utils`). The call then succeeds while the model's next prompt
still holds the call as it sampled it, so a policy trained on such rollouts is rewarded for
the wrong call: 24% of the file edits in the first 9B run were `str_replace` calls.
`recipe.openhands_strict_tool_calls=true` (the default here) makes the runner execute calls
as written, so the SDK's own error comes back instead - `Tool 'str_replace' not found.
Available: ['terminal', 'file_editor', 'task_tracker', 'finish']` - and the model gets to
correct itself (`rllm/harnesses/tools/openhands_sdk_runner.py`). Measured on 8 SWE-bench
Pro V2 tasks with the base model: 14 `str_replace` calls, 13 of which were followed by a
`file_editor` call. `rllm eval`'s default stays `false` so earlier eval numbers remain
comparable.

```bash
bash recipe/grpo/qwen3_5/train_verl.sh recipe.harness=mini-swe-agent   # the other harness
```

**Batch shape.** `rllm.data.train_batch_size=32` (tasks per step; verl's `sync_config`
mirrors it to `data.train_batch_size`) times `rollout.n=8` gives 256 trajectories per step.
`ppo_mini_batch_size=8` is counted in prompts, so one optimizer update sees 8 x 8 = 64
trajectories and each step makes **4 updates**; only the first is strictly on-policy. With
`ulysses_sequence_parallel_size=2` the 8 GPUs form 4 data-parallel ranks, so an update is 16
rows per rank against `ppo_micro_batch_size_per_gpu=1`, i.e. gradient accumulation of 16
(see [Scaling from 4B to 9B](#scaling-from-4b-to-9b) for why that matters on an untied model).

**Concurrency.** `rllm.workflow.n_parallel_tasks=8` and `recipe.sandbox_concurrency=8` are
one knob kept equal: one Docker sandbox per in-flight rollout, and - since the agent makes one
LLM call at a time - also the number of sequences the 8 vLLM servers hold at once (one per
GPU at `gpu_memory_utilization=0.5`). Raise both together when the node has the CPU, RAM and
KV cache for it: at 0.70 a GPU's KV cache holds ~10 sequences at the full 256K context, and
the config for a 192-core / 2 TB node ran 48 in flight at 0.70. The first 9B run used 16.

Any Hydra override passes through:

```bash
bash recipe/grpo/qwen3_5/train_verl.sh \
    rllm.rollout.n=16 \
    rllm.trainer.logger="['console','wandb']" \
    recipe.val_limit=2
```

Env knobs: `ENV_FILE` (dotenv path, default `<recipe>/.env`), `RLLM_HOME` and
`HF_HOME` (both required, see Setup), `RLLM_CKPT_DIR` (checkpoints), `SANDBOX_BACKEND`
(default `docker`), `RLLM_AGENT_IMAGE` (`auto` | `skip` | `repo:tag`), `MODEL_PATH`
(default `Qwen/Qwen3.5-9B`), `RLLM_RUN_DIR`, `HF_HUB_OFFLINE`, `WANDB_API_KEY`
(`rllm.trainer.logger` includes `wandb`).

## Variants: openhands-sdk and AI-DLC

The harness is a config choice. `recipe.harness` picks it and `recipe.workflow.name` layers a
workflow (`aidlc`) on the openhands-sdk harness; `config/variant/` holds the presets, applied
*after* `config.yaml` so their values win:

```bash
bash recipe/grpo/qwen3_5/train_verl.sh                              # default: 9B + openhands-sdk, SDK's own workflow (recipe.harness=mini-swe-agent for the other harness)
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b         # 9B + openhands-sdk, SDK's own workflow, the variant's 80-turn budget
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc   # 9B + openhands-sdk + AI-DLC
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc_reward   # ... + compliance in the reward
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc_swegym   # 9B + openhands-sdk + AI-DLC, trained on SWE-Gym (below)
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc_swegym_reward   # ... on SWE-Gym, compliance in the reward
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc_swegym_v2       # SWE-Gym, prompt v2: no six-step procedure (swegym293_aidlc), AI-DLC instruction first
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc_swegym_v2_reward   # ... + compliance in the reward
```

| `recipe.harness` | `recipe.workflow.name` | harness | where |
| --- | --- | --- | --- |
| `mini-swe-agent` | `null` | `StepLimitedMiniSweAgent` | `train.py` |
| `openhands-sdk` | `null` | `OpenHandsSdkWorkflow` (plain: the SDK's own prompt and workflow) | `workflow_harness.py` |
| `openhands-sdk` | `aidlc_v4` | `OpenHandsSdkWorkflow` with `workflows/aidlc_v4/` | `workflow_harness.py` |
| `openhands-sdk` | `aidlc_v4_eval` | `OpenHandsSdkWorkflow` with `workflows/aidlc_v4_eval/` (the evaluation verifier: aidlc_v4's documents copied and fixed; `reward/ruleset.yaml` holds the workflow's atomic rules (document lines -> rules -> scoring methods, each placed by kind and stage) and `reward/rubric.yaml` is generated from it and the code (`reward/ruleset.py sync`; `check` runs in the tests), scored on the common rubric engine (`workflow_rubric`, `kind_matrix` aggregate, a kind = the mean of its rule judgments) into the headline `aidlc/score`, `aidlc/kind/<kind>` and the diagnostic cells `aidlc/cat/<kind><stage>`; every scored method has a breaking and a keeping case (`tests/test_aidlc_v4_eval_cases.py`) and `scripts/aidlc_v4_eval_snapshot.py check` diffs the verdicts on 600 saved runs before a scorer change is committed; every item is also reported (`aidlc/check/*`, `aidlc/rule/*`, `aidlc/atom/*`, `aidlc/form/*`, `aidlc/proc/*`, `aidlc/run/*`, `aidlc/judge/*` when an LLM judge is configured); the milestone-1 signals `aidlc/compliance` / `aidlc/rubric` come from `legacy/` beside it; same fingerprint as aidlc_v4, so `rescore_compliance.py --workflow aidlc_v4_eval` rescores aidlc_v4 runs) | `workflow_harness.py` |
| `openhands-sdk` | `speckit_bug` | `OpenHandsSdkWorkflow` with `workflows/speckit_bug/` (Spec Kit assess → fix → test; no scorer yet) | `workflow_harness.py` |
| `openhands-sdk` | `openspec_ff` | `OpenHandsSdkWorkflow` with `workflows/openspec_ff/` (OpenSpec explore → ff → apply → verify → archive, real `openspec` CLI in its own agent image; no scorer yet) | `workflow_harness.py` |
| `openhands-sdk` | `speckit_sdd` | `OpenHandsSdkWorkflow` with `workflows/speckit_sdd/` (Spec Kit specify → plan → tasks → implement ⇄ converge, upstream `.specify/` scripts run from `/tmp/speckit-sdd`; feature tasks; no scorer yet) | `workflow_harness.py` |
| `openhands-sdk` | `agentos_v2` | `OpenHandsSdkWorkflow` with `workflows/agentos_v2/` (Agent OS v2.1.1 shape-spec → write-spec → create-tasks → implement-tasks, rendered by upstream's own installer, standards inlined; no scorer yet) | `workflow_harness.py` |
| `mini-swe-agent` | `aidlc_v4` | refused at startup (no system-prompt seam) | — |

The workflow itself (documents, instruction, per-harness system prompt and compliance scorer) is
registered by name in `workflows/` (one package per workflow, e.g. `workflows/aidlc_v4/`);
`WorkflowMixin` reads it, so another workflow is one more package there and another harness is
one `WorkflowMixin` subclass plus a branch in `train.py`'s
`make_agent_flow`. Training and `rllm eval` install the same scorer -- the harness's
`evaluation_policy` -- so compliance is measured the same way in both. For `rllm eval`, select it with
`--agent recipe.grpo.qwen3_5.workflow_harness:OpenHandsSdkWorkflow --agent-kwargs workflow=aidlc_v4`
(`workflow=none` is the plain harness); the harness hands its scorer to the eval hooks, so the
AI-DLC signals are reported beside resolve rate (`recipe/eval/README.md`).

**Adding a workflow or a harness:** step-by-step guides are in
[`docs/guides/workflows/adding-a-workflow.md`](../../../docs/guides/workflows/adding-a-workflow.md)
(documents, instruction, system prompt, compliance scorer, registration, checks) and
[`docs/guides/workflows/adding-a-harness.md`](../../../docs/guides/workflows/adding-a-harness.md)
(system-prompt seam, turn budget, `train.py` branch, tool-call front end for scoring).

The openhands-sdk harness reads `recipe.agent_step_limit` into `OPENHANDS_MAX_ITERATIONS`, and
the engine reads the same attribute to stamp `MAX_TURNS_EXCEEDED`, so the SWE-Master budget
scaling (`budget_reward_scale`) applies to the SDK exactly as it does to mini-swe-agent. The
agent-image mount works for both (`rllm/sandbox/agent_image.py` has an openhands-sdk bake
recipe); with or without a workflow it is the same class and install script, hence one image tag.

### What AI-DLC puts in the sandbox

Three layers, each a field of the `aidlc_v4` spec (`workflows/aidlc_v4/__init__.py`), mirroring the Harbor experiment
(`harbor-extension/experiments/aidlc`) that first made openhands-sdk follow the workflow. Only
`recipe.workflow.instruction_position` (or `--agent-kwargs instruction_position=`) is a run knob;
the files come from the spec only:

| layer | spec field | in the sandbox |
| --- | --- | --- |
| workflow documents | `docs_dir` → `container_dir` | `/ai-dlc/core-workflow.md`, `/ai-dlc/rule-details/0[1-5]-*.md`, uploaded per task and counted (6 `.md` or the rollout fails) |
| instruction | `instruction_file` (+ `instruction_position`) | joined to the task instruction — `suffix` (after the task text; the code and recipe default, as in Harbor) or `prefix` (before it; the recipe default from run 2 to 2026-10-19): "Follow the workflow defined in /ai-dlc/core-workflow.md ..." |
| system prompt | `system_prompt_file` | `/opt/openhands-sdk-system-prompt.j2`, handed to `Agent(system_prompt_filename=...)` via `OPENHANDS_SDK_SYSTEM_PROMPT_PATH` |

**The system prompt is the layer that matters.** openhands-sdk's default prompt carries a
`<PROBLEM_SOLVING_WORKFLOW>` section prescribing its own procedure (exploration → analysis →
testing → implementation → verification), and it outranks anything appended to the user
message — the Harbor run without the override ignored the instruction outright. The shipped
`workflows/aidlc_v4/system-prompt.j2` is the SDK **1.42.1** default with that one section rewritten and the
other fifteen untouched, so tool conventions survive. Bumping `SDK_VERSION` means re-extracting
it; a stale template silently reverts the run to the SDK's own workflow.

The documents live outside the repository so that `git diff` cannot pick them up and the stage
artifacts (`/tmp/swe-bench-pro/NN-*.md`, per `core-workflow.md`) cannot either. With AI-DLC on,
workflow compliance is scored on every rollout and logged as `aidlc/*` metrics; it enters the
reward only in `variant=openhands_9b_aidlc_reward` — see [Compliance reward](#compliance-reward).
`variant=openhands_9b_aidlc` keeps the verifier's reward alone, as in the SkyRL port.

**Provenance.** `workflows/aidlc_v4/docs/` (`core-workflow.md`, `rule-details/`) is a copy of
`harbor-extension/ai-dlc` (commit `ea8a5f65`, 2026-08-26); `workflows/aidlc_v4/instruction.md` is
`experiments/aidlc/variants/ai-dlc.md` and `workflows/aidlc_v4/system-prompt.j2` is
`experiments/aidlc/system-prompts/openhands-sdk-aidlc.j2` from the same tree. They are copied
rather than referenced because the three name each other by absolute path and by what a stage
produces; a set that moves independently of the recipe lets one drift from the other two. This
set is the third generation — SkyRL's `aidlc-v1` (print a report per stage) and `aidlc-v4`
(artifacts under `/tmp/stage-artifacts`) differ in both text and paths — so do not mix its
documents with either of those instructions.

### Compliance reward

`workflows/aidlc_v4/reward/` scores how closely a rollout followed the workflow, as six signals in [0, 1]:

| signal | what it measures | how |
| --- | --- | --- |
| `aidlc/order` | stages taken in order, each finished before the next begins | order_v6: ⅔ × read/write chain (9 adjacent pairs of r1 < w1 < r2 < … < w5) + ⅓ × read prefix (first reads starting at 01 and running consecutively). One command reading several stage docs earns nothing for them |
| `aidlc/s1` … `aidlc/s5` | each stage's artifact against its skeleton | the offline rubric's v4 bands 8/5/2/0 → 1, 4/7, 2/7, 0; frontmatter must be valid; s1/s5 capped at 4/7 when no real test suite ran |

and the reward, with `recipe.workflow.compliance_reward.enable`, folds in the workflow's `reward_signal`
(`aidlc/compliance`, the mean of the six):

```
reward = verifier * (floor + (1 - floor) * compliance) * budget_reward_scale  # mode: mul (default), floor default 0
reward = (verifier + lam * compliance) * budget_reward_scale                  # mode: add, lam default 0.2
reward = ((1 - weight) * verifier + weight * compliance) * budget_reward_scale  # mode: wsum, weight default 0.3
                                                                              # budget scale only when the budget ran out
```

`wsum` is a weighted sum in [0, 1]: an unsolved rollout earns up to `weight` for following the
workflow, a solved one at least `1 - weight` (every solve above every failure while weight < 0.5).
It is not `add` rescaled: RLOO here does not divide by the group std, so `add` with the same ratio
(lam = weight / (1 - weight)) has advantages 1 / (1 - weight) times larger. A rollout whose
compliance scoring failed counts as compliance 0 under `wsum` (`mul` / `add` keep the verifier
reward), logged as `rollout/compliance_missing`; a mix with a `none` route is refused at startup,
since its rollouts carry no signal by design.

Under `mul` an unsolved rollout earns 0 however well it followed the workflow, and a solved one
earns only its compliance: solving is necessary, following the workflow decides how much of the 1
it is worth. That removes the one way `add` can pay for form alone — a group in which every
rollout fails still has reward spread under `add`, all of it from compliance — at the price of
more zeros and a smaller mean. On the harbor v4 run below: mean reward 0.56 (verifier) → 0.28
(`mul`) vs 0.64 (`add`, lam 0.2); rewards at 0 go from 44% to 50%, because 11% of solved
rollouts have compliance 0 (and 30% under 0.2).

`floor` (`recipe.workflow.compliance_reward.floor`, `mul` only) is the least a solved rollout
earns. At the default 0 a solved rollout with low compliance scores about like an unsolved one. On
the wf-tcx training rollouts (27 steps, RLOO without std normalisation) a solved rollout with
compliance under 0.5 in a group of mixed verdicts had a mean advantage of −0.06 where the verifier
alone gives +0.45, and in groups where every rollout solved -- two thirds of all groups -- the whole
advantage orders rollouts by compliance, 36% of the batch's |advantage|. On those rollouts
`floor=0.3` turns that −0.06 into +0.09 (38 of the 653 solved rollouts in mixed groups still end
below their group mean) and cuts the compliance-only share to 27%; `floor=0.7` gives +0.30, no
solve below any failure, and 12%. The lower the floor, the more of the 1 compliance still decides;
the `rollout/solved_below_group_mean` metric shows how many solved rollouts a step still pushes
against.

The budget scale applies last: reading documents cannot buy back what running out of turns costs.
`is_correct` and `val/accuracy` are the verifier's alone; `val/reward_*` carries the compliance
term, since the same grouping hook runs on validation.

**Where it runs.** `train.py` installs the harness's `evaluation_policy` -- for `aidlc` on
openhands-sdk, `workflows/aidlc_v4/reward/evaluator.py`'s `AidlcEvaluation`, registered in `workflows/aidlc_v4/__init__.py` -- as the
sandbox hooks' evaluation policy whenever `recipe.workflow.name=aidlc_v4`; `rllm eval` installs the
same one. `recipe.workflow.compliance_reward.enable` with `recipe.workflow.name: null` is ignored (the run trains
on the verifier reward, with a warning); with a workflow that has no scorer for the harness it stops
at startup. It resolves the task's verifier
as the default policy does and wraps it: the artifacts are read out of the live sandbox *before*
the verifier runs, the verifier's reward / `is_correct` / `metadata` pass through untouched, and
the signals are appended. The grouping hook in `train.py` folds them into the reward. So
`variant=openhands_9b_aidlc` logs the same `aidlc/*` curves as the rewarded arm and is its
control. Diagnostic signals ride along: `aidlc/order_chain`, `aidlc/order_prefix`,
`aidlc/docs_read`, `aidlc/artifacts_written`, `aidlc/ran_real_test`.

**Same numbers as the offline scorer.** `workflows/aidlc_v4/reward/rubric/` is the offline adherence rubric
(aidlc-swebenchpro-evalv1, commit `c4130b0`) vendored byte-identical — edit the source and
re-copy, never the copy; pre-commit excludes it from ruff for that reason. `workflows/aidlc_v4/reward/episode.py`
turns the episode into the rubric's `Run`: one LLM call is one step, tool calls come off the raw
response message and are paired with their `role: "tool"` results from later requests. Checked
against the 499 SWE-bench Verified trajectories of the harbor v4 run (Qwen3.5-9B, openhands-sdk
1.42.1) replayed in gateway form: every fact matches the offline scorer's except one test run in
a final turn (the last call's results are never sent back, so the adapter cannot see them), and
the stage-band distribution reproduces the offline one exactly. On that run the mean compliance
is 0.42 (median 0.33), point-biserial correlation with `resolved` +0.22.

Two deliberate differences from offline scoring, both because the sandbox's files are available:
a stage whose artifact is not in the sandbox at the end scores 0 (the rubric would otherwise grade
text it reconstructs from the writes, which survives deletions it does not recognise), and `w_k`
for order is the first write of a file that still exists at the end.

If scoring fails the episode keeps the verifier's reward — no `aidlc/compliance`, so it is neither
multiplied (a scoring failure must not zero a solved task) nor given a bonus.

```bash
pytest recipe/grpo/qwen3_5/tests/test_aidlc_reward.py
```

### Turn budget under openhands-sdk

`variant/openhands_9b.yaml` sets `agent_step_limit: 80`, not 150. An SDK step's observation is
a file view or a terminal result rather than one bash line, and the AI-DLC arm spends its first
turns reading ~600 lines of workflow documents, so tokens per turn run higher than the ~1,100
measured for mini-swe-agent. Treat 80 as a starting point: read `response_length/max` and the
`termination_reason/*` histogram off the smoke run and re-pair it with `max_model_len` using the
rule in [Picking `agent_step_limit` and `max_model_len` together](#picking-agent_step_limit-and-max_model_len-together).

### SWE-Gym data: `variant=openhands_9b_aidlc_swegym`

The third preset keeps the 9B + openhands-sdk + AI-DLC arm and swaps the data for **SWE-Gym**,
the 293-instance `SkyRL-v0-293-data` subset (train) and its 23 SWE-bench-style validation
instances, graded by the same `swegym` eval script SkyRL-v0 graded with. It also fixes two
9B-specific verl choices `openhands_9b` only leaves as notes (FSDP1 and one on-policy update
per step; see the bottom of the variant file) and sizes the sandbox pool for a 224-core H200
node. Turn budget and context window are inherited (80 turns, 131072).

```bash
python recipe/grpo/qwen3_5/scripts/prepare_swegym.py --parquet-dir /path/to/SkyRL-v0-293-data
# -> $RLLM_HOME/datasets/swegym293/ (train, 293) and swegym_val23/ (test, 23), registered under those names
xargs -a "$RLLM_HOME/datasets/swegym293/images.txt" -P 4 -I{} docker pull {}     # only if `docker images` lacks them
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc_swegym
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_swegym          # control arm: same data, no AI-DLC
```

**Task directories.** `prepare_swegym.py` unpacks each parquet row's `instance` struct into a
Harbor-shaped directory. There is no `environment/Dockerfile`: `[environment] docker_image`
names the pre-built SWE-Gym instance image OpenHands and SkyRL used
(`xingyaoww/sweb.eval.x86_64.<owner>_s_<repo>-<n>:latest`; `/testbed` at `base_commit`, the
conda env at `/opt/miniconda3/envs/testbed`, root, `ENTRYPOINT []`), and the docker backend
runs it as-is (`rllm/eval/_resolution.py::_resolve_image`), so no per-task build happens.
`workdir = "/testbed"` is set explicitly because both the harness and the verifier `cd` only
when it is; the SDK runner passes its cwd as the `Conversation` workspace, so the agent's tools
run in `/testbed`. `cpus = 4` / `memory_mb = 16384` are applied as `nano_cpus` / `mem_limit`,
which is why the variant caps `sandbox_concurrency` at 32. `instruction.md` is the prompt
SkyRL-v0 trained with (`get_instruction` in `verl/workers/agentic/utils.py` at SkyRL commit
`a0d50c48`), which SkyRL took byte-for-byte from OpenHands' SWE-bench evaluation
(`evaluation/benchmarks/swe_bench/run_infer.py` in the OpenHands application repo — PyPI
`openhands-ai` 0.15 – 0.30 at least, not the `openhands-sdk` 1.x library this recipe runs; the parquet's
`prompt` column is the bare problem statement), with `/workspace/<repo>` rewritten to
`/testbed`; the harness joins the AI-DLC instruction to it (`recipe.workflow.instruction_position`)
as for any other dataset.

**`--instruction aidlc`.** That prompt ends in a six-step procedure
(EXPLORATION → ANALYSIS → TEST CREATION → IMPLEMENTATION → VERIFICATION → FINAL REVIEW) that
OpenHands wrote for its own agent, a second workflow for the same job as AI-DLC's five stages. In run 2 (2026-09-29) the model
followed it: 86% of rollouts never opened `/ai-dlc/core-workflow.md`, and of the ones that did,
70% first looked for it *inside* `/testbed` (`reports/2026-09-30_aidlc_swegym_compliance.md`).
`prepare_swegym.py --instruction aidlc` builds the same tasks with that procedure (and the
base-commit sha of step 6) removed, keeping only what describes the task — repo location,
environment ready, minimal change — under the names `swegym293_aidlc` / `swegym_val23_aidlc`,
so the control arm's `swegym293` is untouched. The two statements about tests ("I've already
taken care of all changes to any of the test files", "non-test files") are removed as well:
the grading tests are added after the agent finishes, and whether the agent may write or edit
test files is each workflow's own rule:

```bash
python recipe/grpo/qwen3_5/scripts/prepare_swegym.py --parquet-dir /path/to/SkyRL-v0-293-data --instruction aidlc
bash recipe/grpo/qwen3_5/train_verl.sh variant=openhands_9b_aidlc_swegym \
    recipe.train_dataset=swegym293_aidlc recipe.val_dataset=swegym_val23_aidlc
```

`scripts/aidlc_entry_probe.py` samples the first turn of the SDK conversation against any
OpenAI-compatible endpoint and reports how often the first tool call opens the workflow
document, for each prompt arrangement — a cheap check before a full run.

```
$RLLM_HOME/datasets/swegym293/<instance_id>/
├── task.toml            # [environment] docker_image, workdir=/testbed, cpus, memory_mb; [agent]/[verifier] timeout_sec
├── instruction.md
├── tests/
│   ├── test.sh          # verifier entry: rm of the files the test patch creates -> eval.sh -> grade.py -> /logs/verifier/reward.json (+ eval_output.log, report.json)
│   ├── eval.sh          # swegym eval_script for this instance (restores the gold test files, applies the test patch, runs the tests)
│   ├── grade.py         # swegym grading, stdlib only, run with the image's /opt/miniconda3/bin/python
│   └── instance.json    # FAIL_TO_PASS / PASS_TO_PASS / log parser
└── solution/
    ├── gold.patch
    └── solve.sh         # `rllm eval swegym293 --agent oracle`
```

**Verifier parity with swegym.** SkyRL-v0 scored a rollout by running
`swegym.harness.test_spec.make_test_spec(instance).eval_script` and judging it with
`swegym.harness.grading.get_eval_report` (`SWE-Gym/SWE-Bench-Package`, a fork of SWE-bench's
harness). The same rules are reproduced without putting `swegym` and its dependency tree
(datasets, docker, bs4, ghapi, ...) in the training venv:

* `scripts/swegym_specs.json` vendors `MAP_REPO_VERSION_TO_SPECS` / `MAP_REPO_TO_PARSER` for the
  17 repos and 104 (repo, version) pairs this data touches (upstream commit `16dd480`, MIT).
* `scripts/swegym_eval.py` rebuilds the eval script from them — **byte-identical to the
  original for all 316 instances**.
* `scripts/grade.py` (copied into every `tests/`) reproduces the three log parsers this data
  uses (`pytest`, `pytest_options` for pydicom, `pytest_pydantic`) and the resolution rule: a
  test passed iff its status is `PASSED` or `XFAIL`; resolved iff every FAIL_TO_PASS and every
  PASS_TO_PASS test passed; nothing graded (reward 0) if the log lacks git's `applied patch`
  line from the test-patch apply. Reward is binary, written as Harbor-style JSON with per-test
  `signals` (`f2p_success`, `f2p_total`, `p2p_success`, `p2p_total`, `test_patch_applied`).

One difference from SkyRL: SkyRL extracted the agent's `git diff` and applied it in a fresh
container; here `eval.sh` runs in the container the agent worked in (the native path). Because
`eval.sh` itself resets the test files to `base_commit` before applying the test patch, an agent
that edited tests is graded the same way, and "patch failed to apply" cannot occur. That reset
reaches only files `base_commit` has: a file the test patch creates is not among them, and
`git apply` takes nothing from the test patch when the agent left a file at that path. So
`tests/test.sh` removes those paths before it runs `eval.sh` (`render_test_sh` in
`prepare_swegym.py`; 3 of the 23 validation instances have such a file), and `eval.sh` stays as
swegym wrote it. Task directories built before this have no such step: run `prepare_swegym.py`
again to get it. Checked on
two real images (`getmoto__moto-7365`, `pylint-dev__astroid-1978`): gold patch → 1.0, untouched
repo → 0.0. The rest of the pool has not been oracle-screened yet — run
`rllm eval swegym293 --agent oracle --split train ...` as in
[Screen the data with the oracle first](#screen-the-data-with-the-oracle-first) and exclude
any 0.0 instance the way `prepare_datasets.py` does with `UNSCORABLE`.

**Where a run writes.** Four places, two of them chosen so the results outlive the node:

| what | where | knob |
| --- | --- | --- |
| training transcript (all metrics) | `<repo>/outputs/logs/train_<RLLM_RUN_ID>.log` | `RLLM_RUN_DIR`, `TRAIN_LOG` (train_verl.sh) |
| Hydra run dir (composed config, hydra log) | `<repo>/outputs/<date>/<time>/` | `RLLM_RUN_DIR` |
| checkpoints (`global_step_N/`, ~110 GB each for the 9B) | `$RLLM_ARTIFACT_DIR/checkpoints/<project>/<experiment>/<RLLM_RUN_ID>/` | `RLLM_ARTIFACT_DIR` (default `RLLM_HOME`); `trainer.max_actor_ckpt_to_keep` |
| episode logs (one JSON per rollout: task, steps with observation / model response / chat completions, reward, termination reason) | `$RLLM_ARTIFACT_DIR/episodes/<project>/<experiment>/<RLLM_RUN_ID>/episodes/{train,val}_step_N_epoch_E/` | `RLLM_ARTIFACT_DIR`; `rllm.episode_logging.log_episodes` (on) |

Datasets, the HF cache and the model snapshot stay under `RLLM_HOME` / `HF_HOME` / `MODEL_PATH`,
which on the H200 hosts are node-local by design (read at startup by 17 processes).

**What the first smoke run showed (2026-09-23, `variant=openhands_9b_swegym`, 2 tasks × 4, 25 turns,
32K context).** The loop completed: sandboxes from the SWE-Gym images with the agent image
mounted (no per-task install), 15.5 turns per episode on average, verifier graded every
finished rollout (test patch applied, PASS_TO_PASS all passing, FAIL_TO_PASS 0 → reward 0.0
for all six, which at this scale says nothing yet), one `update_actor` in 68 s, 27 GB peak
allocated per card, 13 min for the step. Prefix extension held
(`merge_compression_ratio` == `n_turns`). Two things were wrong and are fixed:

* **First prompts were silently truncated.** The SDK's first turn is ~7.4K tokens before the
  task text (system prompt, three tool schemas, repository/environment info), so the first
  prompts ran 8.7K+ against `max_prompt_length: 8192`. `transform._pad_sequence_batch`
  left-truncates rather than erroring, so every row was trained on a prompt missing its first
  ~500 tokens (`prompt_length/clip_ratio` 1.0) and the actor recomputed log-probs on a
  different context than the rollout saw: `rollout_actor_probs_pearson_corr` 0.9907 instead
  of > 0.999. The SWE-Gym variants now use 16384 + 114688 (instruction.md over the 316
  tasks is 623–5344 tokens, so first prompts stay under ~13K). For the smoke test pass the
  same split explicitly, since `smoke_test.sh` hard-codes 8192:
  `rllm.data.max_prompt_length=16384 rllm.data.max_response_length=16384`.
* **Context overflow ended as ERROR, three times over.** Two of eight rollouts outgrew the
  32K window; vLLM answered 400, litellm retried, and each failed call became a trace with
  empty token ids. For a harness that records no agent steps (every CLI harness) the engine
  did not drop those trailing traces, so `EnrichMismatchError` re-rolled the task from a fresh
  sandbox up to `retry_limit` (3) times and the episode was dropped as `error` — instead of
  being graded and stamped `MAX_PROMPT_LENGTH_EXCEEDED` (the SWE-Master budget case, reward ×
  0.5). The first fix dropped the trailing malformed traces by position; upstream
  (`fix(engine): recognise failed upstream calls by the gateway's marker`) replaced it:
  for step-less harnesses `enrich_episode_with_traces` now drops every trace the gateway
  marked `upstream_error`, wherever it sits, and takes the termination reason from the marker
  (`context_length_exceeded` after the last answered call → `MAX_PROMPT_LENGTH_EXCEEDED`,
  anything else at the end → `ERROR`, a transient error the agent recovered from → nothing).
  Failed calls no longer count as turns.

**Smoke run 2 (same day, no-think, 16K prompt budget, validation on 4 tasks).** Both fixes held:
`prompt_length/clip_ratio` 0 (first prompts 8.7K, budget 16K), `rollout_actor_probs_pearson_corr`
0.9986 with a per-token max diff of 0.12 (run 1: 0.9907 with a max diff of 1.0, i.e. a real
mismatch; what remains is bf16 numerics), no reasoning in any of the 12 episodes, and the one
validation rollout that outgrew 32K came back graded and stamped `max_prompt_length_exceeded`
instead of erroring. Two of eight training rollouts solved `getmoto__moto-4950` (reward 1.0), so
the group had a non-zero advantage and the first real policy gradient step ran (`pg_loss` −177,
`grad_norm` 1846 before clipping). Step time 8.4 min; `update_actor` 28 s. Validation on the four
sqlfluff tasks scored 0/4 at 25 turns; its metrics are keyed `val/unknown/*` (`pass@1` is the
accuracy) because the trainer groups by a `data_source` field these rows do not carry.

**No-think mode (SWE-Gym variants).** The first smoke run sampled with thinking on — Qwen3.5-9B's
template default — and every turn carried 100–350 characters of reasoning. The SWE-Gym variants
now run **without thinking**, from one key: `rllm.gateway.renderer_kwargs.enable_thinking: false`.
`train.py` reads it and hands it to the harness, the harness exports
`OPENHANDS_SDK_ENABLE_THINKING=0`, and the runner passes
`litellm_extra_body={"chat_template_kwargs": {"enable_thinking": false}}` to the SDK's `LLM`, so the
first turn — the one vLLM renders with the chat template from the request body the gateway forwards
verbatim — gets the empty `<think>\n\n</think>\n\n` block; turns 2+ are rendered by the `qwen3.6`
renderer with the same kwarg and emit the same block (checked: renderer output is byte-identical to
`apply_chat_template(..., enable_thinking=False)`). Flip the key to `true` to train with thinking;
both halves follow. `scripts/verify_cumulative.py`'s check A ("prompt opens `<think>`") is written
for thinking-on and will report 0/N on a no-think run — that is expected, not a failure. The SDK's
`reasoning_effort` default is an OpenAI-style parameter and has no effect on vLLM/Qwen.

**Validation.** On by default: `val_before_train: true` and `test_freq: 3` run the 23
`swegym_val23` tasks (`n_val: 1`, temperature 0.6) before step 1 and every third step; watch
`val/accuracy` (from `is_correct`) rather than `val/reward_*`, which the budget scaling also
touches. `rllm.trainer.val_before_train=false rllm.trainer.test_freq=-1` switches it off. The smoke
test disables it; add `rllm.trainer.val_before_train=true recipe.val_limit=4` to exercise the
validation path there.

**Git history is hidden in the SWE-Gym variants.** Run 1 measured the leak (see the report under
`reports/`): 12.6% of training rollouts read the fix commit out of the image's `.git`, and 3 of the
8 validation tasks the base model "solved" came from it. `openhands_9b_aidlc_swegym` and everything
that inherits it therefore set `recipe.hide_git_history: true` — main's mechanism
([Hiding git history](#hiding-git-history)): `.git` is parked on the host while the agent runs and
restored before the verifier, so `eval.sh`'s `git checkout <base_commit> -- <tests>` still works.
Three practicalities: set `TMPDIR` to a large local disk in `.env` (the parked tars are hundreds of
MB each, 32 at a time); watch `time/git_hide_s` on the smoke run for the pandas/mypy tasks; and the
instruction still quotes the base commit sha, which the agent can no longer `git diff` against
(harmless, but expect one failed command in some rollouts). With the AI-DLC hooks
(`AidlcEvaluation`) the flag is forwarded by `train.py`'s `_build_hooks`; AgentTrainer
refuses caller-built hooks that do not carry it.

**The agent image mount on SWE-Gym images.** The SDK is not baked into the 316 task images and
they are not rebuilt: `RLLM_AGENT_IMAGE=auto` bakes one agent image (debian bullseye, uv-managed
Python 3.12, `openhands-sdk==1.42.1` venv; tag = hash of the install script, ~850 MB) and
mounts its `/opt/rllm/agent` read-only into every task container with a Docker `type=image`
mount (Engine 28+). That works for the `docker_image`-only task dirs here as for Dockerfile
tasks. Checked on H200-9 (Docker 29.7): the mounted venv imports on the Ubuntu 22.04 / glibc
2.35 SWE-Gym images, and the harness's import probe passes on one image from each of the 17
repos. One trap was found there: the probes run `python -c 'import openhands.sdk'` from
`/testbed`, and `-c` puts the cwd on `sys.path`, so on the **pydantic** tasks the checked-out
repo shadowed the venv's pydantic, the probe failed, and the harness fell back to a per-task
install whose own final import check failed the same way — every pydantic rollout would have
errored. Fixed on main (PR #5, merged here): every SDK interpreter run uses `python -I` and imports from an
empty temporary cwd, which also covers litellm's own `sys.path.append(cwd)`. No other repo in this
data collides with a top-level module of the venv.

**Hybrid reward (SWE + instruction following): where it plugs in.** Nothing in this variant
rewards the AI-DLC artifacts yet; the reward is the verifier's binary result. The seam for a
combined reward is a per-task Python verifier, and `prepare_swegym.py --evaluate-py <file>`
installs one: the file is copied to every task's `tests/evaluate.py` and selected with
`[verifier] module = "tests.evaluate"` in `task.toml` (explicit config is needed because
auto-detection prefers `tests/test.sh`). On the training path `SandboxTaskHooks.setup`
resolves that evaluator with the **live sandbox** (`PythonModuleEvaluator.sandbox`, handed to
an `evaluate(task, episode, sandbox)` parameter of that name) and tears the sandbox down only
after scoring, so the module can:

1. run the SWE-Gym grader — simplest is to reuse it verbatim,
   `ShellScriptEvaluator(sandbox=sandbox, script_path="tests/test.sh", verifier_timeout=...).evaluate(task, episode)`,
   which uploads `tests/` to `/tests`, runs `test.sh` and returns the binary reward plus signals;
2. read the stage artifacts (`sandbox.exec("cat /tmp/swe-bench-pro/05-build-and-test.md")`
   etc.) and the repo state (`git diff --name-only`) for the instruction-following score;
3. return one `EvalOutput(reward=..., is_correct=<SWE result>, signals=[...])`.

Keeping `is_correct` as the SWE result leaves `val/accuracy`, solve-all/solve-none and the
budget scaling untouched; only `reward` carries the combination. Build the hybrid dataset
under a distinct name (`--train-name swegym293_hybrid --val-name swegym_val23_hybrid`) so a run
pointing at `swegym293` keeps its task dirs, and point the variant at it with
`recipe.train_dataset=... recipe.val_dataset=...`.

### What was verified without a GPU, and what was not

The harness path was exercised end to end on a CPU-only host: a real Docker sandbox from a
SWE-bench Verified image, the baked agent image mounted, the documents uploaded and counted, the
system prompt installed, openhands-sdk 1.42.1 driven through a gateway in **training
configuration** (cumulative token mode, `return_token_ids`, sqlite traces) against a remote vLLM,
and the task's `tests/test.sh` run by `ShellScriptEvaluator`. Both variants completed and
produced a graded episode. Two things came out of it:

* **openhands-sdk sends every message body as a content-part list**
  (`[{"type": "text", "text": ...}]`), and the renderers only render `str` — so in cumulative
  mode every tool result from turn 2 on rendered as an *empty* `<tool_response>`. Prefix
  extension held (which is why `verify_cumulative.py` alone would not have caught it); the
  policy simply never saw its observations. `rllm-model-gateway` now flattens the parts with
  `"\n"`, matching vLLM's own turn-1 rendering. Observation deltas went from a constant 12
  tokens to 18/78/72/64 tokens carrying the real tool output. mini-swe-agent sends plain
  strings and was never affected.
* The SDK accepts an absolute `system_prompt_filename`; the rendered prompt keeps all 16 of the
  default's sections and drops only the default problem-solving procedure.

Still GPU-only, from the smoke test:

* **Loss mask on tool messages.** Run `scripts/verify_cumulative.py` on the smoke run's sqlite
  store as described in
  [Verifying the renderer / cumulative-token path](#verifying-the-renderer--cumulative-token-path):
  with tool-role observations the check that matters is D (mask 0 covers exactly the
  `<tool_response>` bodies, mask 1 the sampled tokens). Note the engine deletes a session's traces
  once the episode is enriched, so that script needs the training run's store, not an eval's.
* **verl #7520.** Qwen3.5-9B has an untied `lm_head`; see the note at the bottom of
  `variant/openhands_9b.yaml` and [Before scaling to a larger model](#before-scaling-to-a-larger-model).
* **Agent image bake.** `RLLM_AGENT_IMAGE=auto` builds from `debian:bullseye-slim`, whose
  security pool was archived on 2026-08-31, so an apt step in the bake 404s. The bake (main, PR #4)
  no longer runs apt at all: `uv` is copied in from `ghcr.io/astral-sh/uv` and brings its own TLS
  roots. If the bake still fails, the fallback is `RLLM_AGENT_IMAGE=skip` (per-task install,
  ~2 min per sandbox); the harness logs a warning when the mount is unused.

## What follows SWE-Master, and what does not

The RL half of this recipe is matched to SWE-Master (arXiv 2602.03411, §3.4) item by item. The
tables say where each item lives; the sections further down say why. Status is as of the tree,
not as of a measured run — the termination histogram of a real run is the check
(`batch/termination_reason/*`).

### §3.4.1 policy optimization

| paper | here | where |
| --- | --- | --- |
| leave-one-out advantage | yes | `rllm_grpo.yaml` `adv_estimator: rloo` (`n/(n-1)·(r − mean)`) |
| no std normalization | yes | `norm_adv_by_std_in_grpo: false` (inert under rloo, pinned so a revert to `grpo` does not bring it back) |
| fixed-constant length normalization (eq. 3) | yes | `loss_agg_mode: seq-mean-token-sum`, same as their scripts |
| clip-higher | yes | `eps_clip_high: 0.28` |
| no KL | yes | `kl_beta: 0.0`; the reference worker is never built |

### §3.4.2 reward design

| paper | here | where |
| --- | --- | --- |
| binary F2P+P2P reward | yes | `ShellScriptEvaluator` reads `reward.txt` |
| forced submission on budget exhaustion | yes, for free | the verifier grades the repo however the agent stopped; the docker in-container `timeout` leaves the sandbox alive |
| reward × γ for TIMEOUT / MAX_STEPS / MAX_TOKENS (eq. 4) | yes, γ = 0.5 | `config.yaml` `budget_reward_scale`; `train.py` `make_budget_scaled_grouping_hook` over `agent_timeout`, `max_turns_exceeded`, `max_prompt_length_exceeded` |
| container failure masked out (eq. 5) | yes | sandbox failure → `error` after retries → `mask_error: true` |
| verifier failure | yes, broader than the paper | `verifier_timeout` and a missing reward file are both removed |
| infrastructure beats budget | yes | `agentflow_engine._finish_episode`: an evaluator failure overwrites the agent-side reason |

The one deliberate difference: the paper's code keeps a masked rollout in the group at reward 0
and zeroes its loss; `compact_filtering` removes it from the group, so the RLOO baseline is
computed over the survivors only. See [Compact filtering](#compact-filtering-removal-not-masking).

### §3.4.3 training tricks

| paper | here | where |
| --- | --- | --- |
| environment response masking | yes, always on | `cumulative_token_mode: true`; observation tokens get mask 0 in `verl/transform.py` |
| budget awareness (steps remaining in each observation) | **no** | needs a mini-swe-agent observation-template variable; not verified for the pinned version |
| `git log` / `git show` blocked | **no** | a PATH-scoped `git` wrapper was built and then removed by decision; nothing in the tree |

### Hyperparameters, against their public RL scripts

| | SWE-Master `examples/swe/*.sh` | here |
| --- | --- | --- |
| group size `n` | 4 | 8 |
| temperature | 1.0 | 1.0 |
| lr | 1e-6 | 1e-6 |
| max prompt / response | 8192 / 122880 | 16384 / 245760 |
| max turns | 150 | 250 |
| agent timeout | 3600 s | 3600 s (`rllm.timeouts.agent`, inside a 4800 s rollout budget) |
| train batch | 32 | 32 |
| `mask_truncated_samples` | False | False |
| truncated-rollout handling | `overlong_filter` (mask infra, halve budget) | `compact_filtering` + `budget_reward_scale` |

## Why the config looks like this

### Qwen3.5 is a hybrid-attention VLM

`Qwen3_5ForConditionalGeneration`: a vision tower plus a text stack that interleaves
`Qwen3_5GatedDeltaNet` **linear-attention** layers with full-attention layers (3:1; the 9B has
8 full-attention layers out of 32, 4 KV heads of 256 dims, so its KV cache is 32 KB per
token). Two consequences:

* **A micro-batch must hold exactly one sequence.** The recurrent layers make sequence packing
  unsafe, which pins `ppo_micro_batch_size_per_gpu=1` and `use_dynamic_bsz=false`. Raising either
  does not crash — it silently decorrelates training from the rollout. This is the one knob most
  worth understanding before tuning throughput, so it has its own section:
  [Batch shape](#batch-shape-why-micro_batch_size_per_gpu-must-stay-1).
* **`flash-linear-attention` must be installed.** 24 of the 32 layers are linear attention, and
  HF's `Qwen3_5GatedDeltaNet` falls back to a pure-PyTorch `torch_chunk_gated_delta_rule` when
  the fused kernels are missing. It is correct but slow, and it dominates the training step.
  Installing it (`uv pip install flash-linear-attention==0.5.2`, triton-only, no CUDA
  toolchain needed) is measured below.

  The companion [`causal-conv1d`](https://github.com/Dao-AILab/causal-conv1d) ships as an sdist
  and needs `nvcc`, which this image does not have — so it stays uninstalled. That is fine:
  the four kernels bind **independently**
  (`self.chunk_gated_delta_rule = chunk_gated_delta_rule or torch_chunk_gated_delta_rule`), so
  the expensive delta-rule op is fused while only the cheap depthwise conv falls back to
  `F.silu(self.conv1d(...))`. **The `"The fast path is not available"` warning still prints**,
  because `is_fast_path_available` is an all-or-nothing `all(...)` over all four — ignore it
  and check `perf/throughput` instead.

verl 0.8.0 does support the architecture (`verl/models/transformers/qwen3_5.py`, plus a
`monkey_patch.py` branch for `model_type in ("qwen3_5", "qwen3_5_moe")`).

#### The vision tower and the MTP head are carried, not trained

The Qwen3.5-9B checkpoint is 9.65B parameters in four groups, and two of them are what this
recipe trains:

| group | params | share | in this run |
| --- | --- | --- | --- |
| `model.language_model` | 7,936,684,544 | 82.2% | trained |
| `lm_head` | 1,017,118,720 | 10.5% | trained (untied; the 4B tied it to the embeddings) |
| `model.visual` | 456,010,480 | 4.7% | carried, never updated |
| `mtp` | 243,290,624 | 2.5% | never instantiated |

**The vision tower is not frozen, and verl's switch for it does nothing.**
`actor.freeze_vision_tower` exists in `verl/trainer/config/actor/actor.yaml:52` (default
`false`) and as a dataclass field at `verl/workers/config/actor.py:160`, but **no code in the
installed packages reads it** — setting it `true` is a no-op in verl 0.8.0. Instantiating
`Qwen3_5ForConditionalGeneration` confirms every `model.visual.*` parameter comes up with
`requires_grad=True`.

It does not matter much here, because SWE tasks carry no images. With no image tokens the
tower is never called, so it stays out of the autograd graph, `p.grad` stays `None`, and
torch's AdamW skips those parameters *and* never allocates their state (the state dict is
populated lazily in `step()`). So the ~3.4 GiB of Adam moments never appear and the weights
do not move. What remains is the bf16 weights themselves: 0.85 GiB, or **0.11 GiB per GPU**
sharded across 8 - noise against the 75-80 GB this run actually peaks at. If you do want it
gone, the flag will not do it; it takes a `model.visual.requires_grad_(False)` after model
construction.

The `mtp` group is different: `Qwen3_5ForConditionalGeneration` does not build it at all, so
those 243M parameters exist in the checkpoint on disk and nowhere in the training graph.
They load as unexpected keys and are dropped. Harmless for training, but worth knowing when
saving and reloading — a checkpoint written from this run carries the MTP head at its
original values while the language model has moved.

### preserve_thinking, and why it is not just a chat template

Qwen3.5 uses **interleaved thinking**: its chat template keeps `<think>` blocks only for turns
after the last user query and strips the rest. `rllm.gateway.cumulative_token_mode=true` avoids
re-tokenizing history by extending the previous turn's raw token ids, and the `renderers` bridge
refuses to do that whenever the policy would have re-rendered — which, under the default
`tool_cycle` retention, is **every new user message**. mini-swe-agent feeds each shell result
back as a user message, so without `preserve_thinking` every single turn falls back to a full
re-render: historical reasoning dropped, prompt growing O(T²), and the prefix-extension chain
broken into one batch row per turn.

```
qwen3.5  {}                            bridge=None (full re-render)
qwen3.6  {}                            bridge=None (full re-render)
qwen3.6  {preserve_thinking: True}     bridge=OK, prefix-extension holds
```

Hence `renderer_family: qwen3.6` + `renderer_kwargs: {preserve_thinking: true}`.
`Qwen36Renderer` subclasses `Qwen35Renderer` and differs only in tool-argument JSON
serialization and this flag, so it is token-identical for this workload. (The Qwen3.6-27B
*Jinja* template likewise differs from Qwen3.5's in exactly two lines — the
`preserve_thinking` gate and the `tojson` change — so shipping it as
`custom_chat_template` buys nothing here and is left out.)

Health check for all of this: `training/rollout_actor_probs_pearson_corr` in the step metrics.
It compares the actor's recomputed log-probs against the ones sampled during rollout, and sits
at **0.9995** on this recipe. A low value means the token stream that reached training is not
the one the policy sampled.

### Tool calling

mini-swe-agent v2 requires the model to answer with a **`bash` tool call** ("Your response MUST
include AT LEAST ONE bash tool call"), and its litellm client always sends `tool_choice="auto"`.
vLLM rejects that unless auto tool choice is on, so the rollout gets
`enable_auto_tool_choice=true` + `tool_call_parser=qwen3_xml` (which matches Qwen3.5's
`<tool_call><function=..><parameter=..>` template markup) alongside `reasoning_parser=qwen3`.

### Batch sizes

verl asserts `data.train_batch_size * rollout.n % n_gpus == 0` (FSDP `minimal_bsz = n_gpus`),
and rLLM multiplies `actor.ppo_mini_batch_size` by `rollout.n` to get the mini-batch of
trajectories. With 8 GPUs:

| | tasks/batch | `rollout.n` | trajectories | `ppo_mini_batch_size` | updates/batch |
|---|---|---|---|---|---|
| `train_verl.sh` | 32 | 8 | 256 | 8 | 4 (the first on-policy) |
| `smoke_test.sh` | 2 | 4 | 8  | 2 | 1 |

### Verifying the renderer / cumulative-token path

The whole multi-turn story rests on three things being simultaneously true, and
none of them fails loudly. `scripts/verify_cumulative.py` checks all three against
*real* rollout tokens rather than a synthetic fixture:

```bash
bash recipe/grpo/qwen3_5/smoke_test.sh \
    rllm.gateway.store=sqlite \
    rllm.gateway.db_path="$RLLM_HOME/traces/verify.db"
python recipe/grpo/qwen3_5/scripts/verify_cumulative.py
```

| check | what it asserts | measured |
| --- | --- | --- |
| `enable_thinking` | the generation prompt opens `<think>` and the completion closes it | 10/10, 8/8, 15/15, 9/9 turns |
| prefix extension | turn N's `prompt_ids` literally begins with turn N-1's `prompt_ids + completion_ids` | 9/9, 7/7, 14/14, 8/8 transitions |
| `preserve_thinking` | earlier turns' `<think>` blocks are still in turn N's prompt | 15-turn session: 15 `<think>` / 14 `</think>` in the final prompt |
| loss mask | replaying `transform.py`'s merge, `mask==1` covers exactly the sampled completions | token **ids** match, not just counts |

`enable_thinking` needs no configuration: Qwen3.5's own template already ends the
generation prompt with `<think>\n`, so the renderer auto-resolves it to `True`. What
does need configuring is `preserve_thinking` — see above.

The loss-mask check is worth reading the output of, because counts alone can agree by
accident. It compares the actual token ids, and prints what each side decodes to:

```
mask=1 head: 'The user wants me to fix an issue where the `exceptions` property of ...'
mask=0 head: '\n<|im_start|>user\n<tool_response>\n{\n  "returncode": 0, ...'
```

Model-generated tokens are trained on; shell output is not.

### Batch shape: why `micro_batch_size_per_gpu` must stay 1

Short version: **1 is not a memory concession you can trade away, it is a correctness
requirement**, and raising it is not even faster.

#### With `use_remove_padding=true` (our config) — runs, silently wrong

verl's packed forward flattens the whole micro-batch into a single row
(`verl/workers/engine/fsdp/transformer_impl.py`):

```python
input_ids_rmpad = input_ids.values().unsqueeze(0)   # (1, total_nnz) -- every sequence concatenated
```

Sequence boundaries then survive only in `position_ids`. Full-attention layers recover them via
`cu_seqlens`; the 24 gated-delta-net layers cannot:

```python
# transformers/models/qwen3_5/modeling_qwen3_5.py
def forward(self, hidden_states, cache_params=None, attention_mask=None):   # no cu_seqlens
    ...
    self.chunk_gated_delta_rule(query, key, value, g=g, beta=beta, ...)     # none passed either
```

fla's `chunk_gated_delta_rule` *does* accept `cu_seqlens` — HF simply never supplies it. So a
recurrent layer carries state straight from the end of one sample into the start of the next.

Measured A/B, one step, identical config apart from the micro-batch:

| | micro=1 | micro=2 |
| --- | --- | --- |
| `training/rollout_actor_probs_pearson_corr` | 0.999761 | **0.969670** |
| `training/rollout_probs_diff_mean` | 0.002748 | **0.016976** |
| `training/rollout_probs_diff_max` | 0.229 | **0.999968** |
| `timing_s/update_actor` | 69.4 s | 55.6 s |
| `perf/throughput` | 193 tok/s | 203 tok/s |

No exception, no warning; the run completes and reports a loss. What breaks is the thing GRPO
depends on: the actor's recomputed log-probs no longer match what the policy actually sampled. A
`probs_diff_max` of ~1.0 means some token's probability is off by the entire range. The payment
for that is ~5% throughput.

The same packing setting is read by all three forwards — old-log-prob, reference, and the actor
update all consume the output of `left_right_2_no_padding`, and `use_remove_padding` lives on the
*model* config shared by every worker (`transformer_impl.py:125`). So
`ref.log_prob_micro_batch_size_per_gpu` and `rollout.log_prob_micro_batch_size_per_gpu` are bound
by the same rule, not just the actor's knob.

#### With `use_remove_padding=false` — safe in principle, unusable in practice

The other branch pads instead of packing:

```python
input_ids = torch.nested.to_padded_tensor(input_ids, ...)        # (B, max_seq_len)
attention_mask = build_attention_mask_from_nested(...)           # real per-row mask
```

Each row is independent, and `apply_mask_to_padding_states()` at the top of the gated-delta-net
forward zeroes the padded positions — so `micro_batch > 1` here would be numerically fine. It
still does not work for this model, for two measured reasons:

1. **It is incompatible with the fused kernels.** `use_remove_padding=false` +
   `use_fused_kernels=true` dies at `verl/workers/utils/padding.py:131` —
   `assert sequence_offsets[-1].item() == values.shape[0]`, i.e. rLLM's `no_padding_2_padding`
   received model output whose leading dimension is not the packed token count. (Observed, not
   traced further — the combination was abandoned rather than debugged.)
2. **Without the fused kernels it OOMs on logits.** Unfused, the head materializes
   `B x T x 248320 x 4 bytes`. At `B=1` and this recipe's sequence lengths that is already a
   single 21.48 GiB allocation that fails on an 80 GB card. `B=2` doubles it, and padding sets
   `T` to the batch maximum for *every* row rather than each row's own length — so the padded
   path is strictly worse than packing at this vocabulary size, before any correctness
   argument.

#### Summary

| config | correct? | works? | note |
| --- | --- | --- | --- |
| `remove_padding=true`, micro=1 | ✅ | ✅ | **what this recipe uses** |
| `remove_padding=true`, micro>1 | ❌ silently | ✅ runs | pearson 0.9998 → 0.9697, for ~5% throughput |
| `remove_padding=false`, micro=1 | ✅ | ❌ | OOM at this recipe's lengths (21.48 GiB logits alloc) |
| `remove_padding=false`, micro>1 | ✅ | ❌ | assert with fused kernels; worse OOM without |

To actually raise the micro-batch you would have to teach HF's `Qwen3_5GatedDeltaNet` to thread
`cu_seqlens` (derivable from `position_ids`) into fla's kernel, which already accepts it. Until
then, throughput comes from `flash-linear-attention` and the fused head, not from batch shape.

### Memory: the vocabulary is the wall

Qwen3.5's vocabulary is **248320 tokens**. Materializing logits for a single merged trajectory
of ~23K tokens in fp32 is one **21 GB** allocation, and with FSDP param/optimizer offload
already in play an 80 GB card still dies with
`torch.OutOfMemory: Tried to allocate 21.48 GiB`. Neither micro-batch size nor offloading helps
— it is one tensor for one sequence.

`actor_rollout_ref.model.use_fused_kernels=true` +
`fused_kernel_options.impl_backend=torch` is the fix: verl's `FusedLinearForPPO` computes
`log_probs` / `entropy` in chunks straight off the hidden states and never builds the logits
tensor (verl has a Qwen3.5-specific `forward_with_torch_backend`). Everything else — sequence
length, `ppo_micro_batch_size_per_gpu`, offload — is a second-order knob next to this one.

The fused path consumes the **packed** layout, so `use_remove_padding=true` comes with it;
without it rLLM's `no_padding_2_padding` fails on
`assert sequence_offsets[-1].item() == values.shape[0]`. That is safe here only because a
micro-batch holds exactly one sequence — see the hybrid-attention note above.

### Long context, sequence parallelism, and FSDP version

These three interact, so they were measured together, on Qwen3.5-4B and 80 GB cards.
Summary: **fsdp2 + a large `max_model_len` got the 4B to 128K on its own. Sequence
parallelism is broken on verl 0.8.0 and repaired by a backported patch; at 4B even repaired
it was not worth enabling. At 9B with 256K rows activation memory is what binds, so this
recipe runs with it on (`ulysses_sequence_parallel_size=2`) - see
[Scaling from 4B to 9B](#scaling-from-4b-to-9b).**

#### fsdp2 is strictly better here — it is the default

`fsdp` (FSDP1, `FSDP(module, ...)`, FlatParameter) vs `fsdp2` (`fully_shard`,
per-parameter DTensor sharding), same config otherwise, one step:

| | fsdp | fsdp2 |
| --- | --- | --- |
| `rollout_actor_probs_pearson_corr` | 0.999662 | **0.999745** |
| `perf/max_memory_allocated_gb` | 27.1 | **22.8** |
| `perf/throughput` | 210 tok/s | **215 tok/s** |
| `timing_s/update_actor` | 62.8 s | **46.9 s** |
| `timing_s/old_log_probs` | 24.9 s | **13.9 s** |
| FSDP1 `state_dict_type` deprecation warnings | many | **none** |

verl also patches this model's vision tower specifically for the fsdp2 cpu-offload
path (`monkey_patch.py`: *"Step 2: patch vision model to fix fsdp2 cpu_offload bug"*),
so fsdp2 is the path upstream expects for Qwen3.5.

#### Context length: 128K fit the 4B without sequence parallelism

Activation memory for one sequence, fwd+bwd, measured on Qwen3.5-4B with
`scripts/mem_scaling.py` (single GPU, params unsharded — the real run shards and
offloads them, so subtract ~8 GB; the script now defaults to the 9B, pass the 4B id to
reproduce):

| seq_len | peak GB | activation GB | GB / 1K tok |
| --- | --- | --- | --- |
| 32768 | 23.7 | 8.0 | 0.251 |
| 65536 | 34.9 | 19.3 | 0.301 |
| 131072 | 60.7 | 45.1 | 0.352 |

End-to-end at `max_model_len=131072`, `max_response_length=122880`,
`agent_step_limit=100`:

```
response_length/max            73542      one merged row of 73.5K tokens
batch/n_turns                  64.7       merge_compression_ratio identical -> still one row
perf/max_memory_allocated_gb   36.2       reserved 40.1, on 80 GB cards
pearson_corr                   0.999707   correctness holds at length
maximum-context 400s           0
termination_reason/error       0.000
```

So 64K is exercised for real and 128K has headroom. Throughput drops (169 vs 215 tok/s)
because the sequences are longer, which is the expected trade rather than a problem.

#### Both of those are fixed by a backported verl patch

verl **v0.9.0** carries [PR #6660](https://github.com/verl-project/verl/pull/6660),
*"[model, fsdp] fix: support Qwen3.5 linear attention under Ulysses SP"* (merged
2026-07-20), whose opening sentence describes exactly the two problems measured below:

> Current Qwen3.5/Qwen3.5-MoE training with FSDP remove-padding + Ulysses SP does not pass
> packed sequence boundaries into linear attention, so packed samples can share
> linear-attention state across sequence boundaries; the Qwen3.5 fused PPO loss can also
> re-slice already SP-sliced labels.

rLLM pins `verl==0.8.0` (upstream `rllm-org/rllm` does too), and v0.9.0 makes the V1 PPO
trainer the default — which collides with the verl internals rLLM imports — so the fix is
**backported** rather than picked up by upgrading:

```bash
bash recipe/grpo/qwen3_5/scripts/apply_verl_patches.sh          # idempotent
bash recipe/grpo/qwen3_5/scripts/apply_verl_patches.sh --check  # report state
bash recipe/grpo/qwen3_5/scripts/apply_verl_patches.sh --revert # undo
```

`patches/verl-pr6660-qwen3_5-ulysses-sp.patch` touches three verl files plus the PR's own
distributed regression test. It stays clear of the PPO trainer, which is why it grafts onto
0.8.0 cleanly.

One adjustment was needed for our stack: the PR was validated against transformers
5.3.0.dev0, where `cache_params.has_previous_state` is a property. In 5.5.3 it is
`has_previous_state(layer_idx)`. Inert during training (`cache_params` is always `None`
under `use_cache=False`) but wrong for a cached forward, so the backport calls it correctly.
The PR is otherwise defensive about version drift — it introspects with
`inspect.signature` before passing new kwargs, which is why the rest applied unchanged.

Verification on this stack (transformers 5.5.3, FLA 0.5.2 — both newer than the PR's):

```
torchrun --nproc_per_node=2 -m pytest tests/special_distributed/ \
    test_qwen35_linear_attention_ulysses_sp.py          ->  2 passed
```

The test compares a full forward against the Ulysses-SP forward on boundary-aligned,
sequence-cut, single-sequence and many-short packed cases, asserting
`grad_err_ratio < 2e-3`. Both the `causal_conv1d_fn` and torch-fallback paths pass.

Note the packing half of the fix is **not** gated on SP —
`if packed_cu_seqlens is not None and pass_packed_cu_seqlens:` in
`transformer_impl.py`, with `use_ulysses_sp` only adjusting the SP padding. So it also
lifts the `ppo_micro_batch_size_per_gpu=1` constraint documented above. The engagement flag
is derived by introspection (`"cu_seqlens" in signature(module.forward).parameters`); all
three `forward_with_*_backend` variants declare it, so it does turn on.

#### What was measured before the patch

Two independent reasons, both measured.

**It crashes.** `ulysses_sp=2` dies in the fused head:

```
flash_attn/ops/triton/cross_entropy.py:171
    assert labels.shape == (n_rows,)
```

`patch_vlm_for_ulysses_input_slicing` slices `inputs_embeds` with
`padding=False`, while verl's `forward_with_torch_backend` pads *then* slices the
labels via `ulysses_pad_and_slice_inputs`. The two disagree whenever `total_nnz` is
not divisible by the SP size.

**And it would be wrong anyway.** Ulysses gives each rank a contiguous slice of the
sequence. Full attention recovers the global view through its all-to-all; the 24
`Qwen3_5GatedDeltaNet` layers cannot, because HF calls
`chunk_gated_delta_rule(..., initial_state=None)` — every rank restarts the recurrence
from zero. Measured on the op directly, two ranks over a 1024-token sequence:

| second chunk computed with | max abs error | relative |
| --- | --- | --- |
| `initial_state=None` (what ulysses gives it) | 0.006767 | **10.9%** |
| `cp_context` from `fla.ops.cp.context.get_cp_cu_seqlens` | 0.000000 | **0.00%** |

The fix is exactly what PR #6660 does: `flash-linear-attention` ships a real
context-parallel gated delta rule, and the patch builds an `FLACPContext` from verl's
ulysses process group (handling the depthwise conv boundary too, via
`conv_kernel_size`) and reconciles the label padding.

> A trap worth recording: constructing `FLACPContext(...)` by hand and passing it is a
> **silent no-op**. fla's CP path only engages in varlen mode, and the per-rank metadata
> has to come from `get_cp_cu_seqlens()`. A first attempt at this reproduced the same
> 10.9% error with `cp_context` supplied, which looks like "the fix doesn't work" rather
> than "the fix wasn't wired".

#### What it looks like after the patch

Same one-step measurement, `ulysses_sequence_parallel_size=2`:

| | sp=1 | sp=2 |
| --- | --- | --- |
| result | ok | **ok** (was: crash) |
| `rollout_actor_probs_pearson_corr` | 0.999745 | **0.999605** |
| `rollout_probs_diff_max` | 0.229 | 0.167 |
| `perf/max_memory_allocated_gb` | 22.8 | **15.9** |
| `perf/throughput` | 215 tok/s | 153 tok/s |
| `timing_s/update_actor` | 46.9 s | 146.5 s |

So SP is now **correct** — and for a 4B model at ~37K sequences, still not worth turning
on: it buys 30% of activation memory for 3.1x the actor update time, and memory is not
the binding constraint here. `train_verl.sh` therefore keeps
`ulysses_sequence_parallel_size=1`. The reason to carry the patch is that the trade
inverts once activation memory *is* the constraint — a larger model, or context past
what one card holds.

`ppo_micro_batch_size_per_gpu=2` is likewise correct now (pearson 0.999412) but slower,
so that default stands too — for a different reason than before. Normalized against token
count (both runs processed ~710K tokens and did identical work: 32 rollouts, 32 mini-batch
rows, one update):

| | µs / token | vs micro=1 |
| --- | --- | --- |
| `ppo_micro_batch_size_per_gpu=1` | 64.0 | — |
| `ppo_micro_batch_size_per_gpu=2` | 128.6 | **2.01x** |
| `ulysses_sequence_parallel_size=2` | 198.2 | 3.10x |

The kernels are **not** the cause. `scripts/pack_cost.py` times the real model's fwd+bwd
under the four layouts that matter and finds no packing penalty at all:

```
B / A  = 1.00x   turning on the varlen path (cu_seqlens=[0,2T]) costs nothing
C / D  = 0.97x   two rows packed is marginally *faster* than two separate passes
A/(2E) = 1.03x   attention is not quadratic across a packed row
```

So the 2x lives somewhere in verl's micro-batch plumbing, not in the model. It was not
isolated further — the knob stays at 1 either way, which is both correct and fastest.

The patch is safe to leave applied. It routes the default path through the packed
kernels too (a single sequence becomes `cu_seqlens=[0, T]`), so the default config was
re-measured for regression — there is none:

| | before patch | after patch |
| --- | --- | --- |
| `rollout_actor_probs_pearson_corr` | 0.999745 | 0.999384 |
| `rollout_probs_diff_max` | 0.229 | 0.174 |
| `perf/max_memory_allocated_gb` | 22.8 | 22.4 |
| `perf/throughput` | 215 tok/s | 220 tok/s |
| `timing_s/update_actor` | 46.9 s | 45.2 s |

All within run-to-run variation across different rollout content.

#### Scaling from 4B to 9B

What changed when the recipe moved from Qwen3.5-4B on 80 GB cards to Qwen3.5-9B on H200s,
and what was checked.

**Context went to 256K** (`max_model_len=262144`, the model's `max_position_embeddings`;
`16384 + 245760`). openhands-sdk episodes at a 250-turn budget run to ~1,200 tokens per
merged turn, and the longest training rows of the first 9B run were 214K-233K tokens, so
128K would have discarded a large share of them as context-length 400s.

**Sequence parallelism is on** (`ulysses_sequence_parallel_size=2`, actor and ref). At 4B it
bought 30% of activation memory for 3.1x the actor update and was left off. A 9B row of 256K
tokens is where activation memory binds, so each sequence is split over 2 GPUs (8 GPUs -> 4
data-parallel ranks). This is what the backported verl patch above makes correct.

**verl [#7520](https://github.com/verl-project/verl/issues/7520)** (open, unassigned):
an **untied** `lm_head` + FSDP2 + `use_fused_kernels=true` + gradient accumulation is
reported to crash with `AttributeError: 'FSDPParam' object has no attribute
'_unsharded_param'` in the backward of a non-final micro-batch. The 4B tied its embeddings
and was unaffected; the 9B is untied (`tie_word_embeddings: false`) and this config does
accumulate gradients (16 micro-batches per update, see Batch shape). The first 9B run's
actor updates completed without that error on verl 0.8.0 with `impl_backend: torch`, so it
has not bitten here; if it does, the fallback is one update per step
(`ppo_mini_batch_size=32`), since fused kernels are not optional at this vocabulary size.

**What a 9B step costs**, from the first run (32 tasks x 8 rollouts, 16 rollouts in flight,
steady-state steps):

| | step 2 | step 3 |
| --- | --- | --- |
| `response_length/max` | 225,330 | 233,088 |
| `response_length/mean` | 99,600 | 108,693 |
| `batch/n_turns` (= merge ratio) | 77.2 | 85.9 |
| `perf/max_memory_allocated_gb` | 74.7 | 81.5 (of 141) |
| `timing_s/old_log_probs` | 1260 s | 1395 s |
| `timing_s/update_actor` | 5561 s | 6269 s |
| `timing_s/step` | 17464 s | 16517 s |
| `rollout_actor_probs_pearson_corr` | 0.99888 | 0.99559 |

Roughly 4.5-5 hours per step, a third of it the actor update. The rollout phase is bounded by
the 4800 s budget, so the agent and the actor update are of the same order; there is no
single phase to shorten.

### Compact filtering: removal, not masking

The config keys are named `mask_*`, but nothing is masked — the episode is dropped
(`rllm/trainer/algorithms/transform.py:120`):

```python
for episode in episodes:
    termination_reason = episode.termination_reason or TerminationReason.UNKNOWN
    if compact_filtering_config and compact_filtering_config.should_mask(termination_reason):
        continue                       # episode never becomes a trajectory
```

This runs *before* `TrajectoryGroup`s are built, which has a consequence worth being explicit
about: **a filtered rollout does not contribute to its GRPO group's mean and std either.** GRPO
normalizes reward within a group, so removing members changes the baseline the survivors are
scored against. At `rollout.n=8` with two rollouts filtered, the remaining six form the group.
That is usually what you want — a timed-out rollout is not evidence about the policy — but it is
not the same thing as "its loss is zeroed".

Token-level loss masking is a **separate**, always-on mechanism
(`rllm/trainer/verl/transform.py:385`):

```python
seg["mask"].extend([0] * len(delta_obs))   # shell output — not the policy's tokens
seg["mask"].extend([1] * len(action))      # what the model generated
```

When the turns of an episode merge into one row, observation tokens get mask 0 and action tokens
get mask 1, regardless of how the episode ended.

#### Which reasons are dropped, and which are kept at half reward (SWE-Master)

SWE-Master (arXiv 2602.03411, §3.4.2 and §6.3) sorts terminations into two families and the
recipe follows it. The split is what `rllm_grpo.yaml`'s `compact_filtering` block and
`config.yaml`'s `budget_reward_scale` encode between them:

| family | reasons | what happens |
| --- | --- | --- |
| budget exhaustion | `max_turns_exceeded`, `max_prompt_length_exceeded`, `agent_timeout` | **kept**. The verifier grades whatever the agent left in the repo (the paper's "forced submission" — free here, because `ShellScriptEvaluator` runs `tests/test.sh` no matter how the agent stopped, and the docker backend's in-container `timeout` leaves the sandbox alive), then `train.py` multiplies the reward by `budget_reward_scale` (0.5, the paper's value). |
| infrastructure | `verifier_timeout`, `error` | **dropped** by `compact_filtering`. The reward is not a measurement of anything. |

The paper's reason for not dropping the first family (§6.3): the DeepSWE recipe of zeroing and
masking truncated rollouts collapsed their training, and it also silently removes the hardest
tasks from the curriculum, since those are the ones that run out of budget.

Two things had to be true for the table to hold on this native path:

* `agent_timeout` needs a producer. `cli_harness.run` used to swallow the sandbox exec timeout
  as a warning and return `None`, so an agent that ran out of its `[agent] timeout_sec` was
  indistinguishable from one that finished — `ENV_DONE`. It now returns an empty Episode
  stamped `AGENT_TIMEOUT`, which enrichment preserves.
* `timeout` had to split. The single `TIMEOUT` reason was produced by the verifier on this path
  (infrastructure) and by the agent/trial clock on the Harbor and Workflow paths (budget), so one
  `mask_timeout` flag could not do the right thing for both. It is now `VERIFIER_TIMEOUT` /
  `AGENT_TIMEOUT`, with `mask_verifier_timeout` / `mask_agent_timeout`.

The engine also orders the stamps as *infrastructure beats budget beats default*: an evaluator
failure overwrites whatever the agent side reported, because an agent that timed out and whose
grader then also timed out has no usable reward, and the filter has to see the failure that
makes it unusable.

#### There are three removal stages, and the first one does most of the work

| stage | where | condition |
| --- | --- | --- |
| 1 | `rllm/engine/agent_workflow_engine.py:262` | `all(len(t.steps) == 0 ...)` → "has no valid trajectories, dropping it from the batch" |
| 2 | `rllm/trainer/algorithms/transform.py:120` | `compact_filtering.should_mask(termination_reason)` → episode dropped |
| 3 | `rllm/trainer/buffer.py:203` | `len(g.trajectories) < min_trajs_per_group` → whole **group** dropped |

**In every run measured here, stage 2 removed nothing.** `num_trajs_before_filter` equalled
`num_trajs_after_filter`, and the termination histogram was all `env_done` plus some `error` —
`max_response_length_exceeded`, `timeout` and `max_turns_exceeded` were **0.000 throughout**. So
the `mask_timeout` / `mask_max_response_length_exceeded` paths were configured but unexercised.
(That was before the reasons were actually produced on the native path and before `timeout` was
split into `agent_timeout` / `verifier_timeout` — see the next section.)

What actually happened to context overruns, traced through `train3` (`max_model_len=32768`,
64 rollouts over 2 steps):

```
44  vLLM HTTP 400 "maximum context length is 32768 tokens"
43  EnrichMismatchError (traces=N agent_steps=0 empty_prompt_ids=1 ...)
25  Attempt 1/2 failed   →  7 recovered on retry
18  Attempt 2/2 failed   →  18 episodes with zero steps
18  "has no valid trajectories, dropping it from the batch"     ← stage 1
    termination_reason/error: 0.125 (step 1) + 0.4375 (step 2) = 18/64 ✓
```

An overrun is **not** a graceful truncation. vLLM rejects the request, litellm's retries all fail
against the same ceiling, the agent produces no usable step, and the episode is discarded whole
before compact filtering is ever consulted. That is why `max_model_len` is sized to the training
row width rather than left to `compact_filtering` to clean up — see
[Turn budget](#turn-budget) and [Lengths](#lengths).

### Picking `agent_step_limit` and `max_model_len` together

These two are one decision. Every mini-swe-agent turn appends its observation and action
to a prompt that is never re-rendered, so the cumulative prompt grows roughly linearly and
the ceiling has to be sized for the *last* turn, not the first.

Measured across runs (`response_length/max` is one merged training row):

| `agent_step_limit` | `max_model_len` | turns reached | longest merged row | 400s |
| --- | --- | --- | --- | --- |
| 25 | 32768 | 25.0 | 18,557 | 0 |
| 40 | **32768** | ~40 | — | **44** ← lost 18 episodes |
| 40 | 49152 | 36–40 | 41,686 | 0 |
| 100 | 131072 | 64.7 | 73,542 | 0 |

About **1,100 tokens per turn** of merged response, so:

```
max_response_length  ≈  1150 × agent_step_limit
max_model_len         =  max_prompt_length + max_response_length
```

Two rules behind that arithmetic:

* **`max_model_len` must be ≥ the training row width.** Going over it is not a graceful
  truncation — vLLM returns HTTP 400 mid-rollout, litellm's retries all hit the same wall,
  and the episode is discarded whole (see the compact-filtering section). Going *under* the
  row width just means compact filtering masks the overflow, which is the survivable
  failure. So err generous.
* **Being generous is cheap.** Activation memory runs 0.25–0.35 GB per 1K tokens, so even
  131072 lands at ~47 GB per 80 GB card. Throughput is what you actually pay: 220 tok/s at
  49152 versus 169 at 131072, because the sequences are longer.

The table is mini-swe-agent on Qwen3.5-4B. openhands-sdk on Qwen3.5-9B lands in the same
place: 99.6K-108.7K mean merged response over 77-86 turns is **1,190-1,270 tokens per
turn**, and the longest row of the first run was 233,088 tokens.

**Defaults in this recipe:** `agent_step_limit=250`, `max_model_len=262144`
(= 16384 + 245760, the model's full window). 250 turns x ~1,200 = 300K would not fit, but
episodes that run the full budget are rare: at 150 turns about 9% of the 9B's swe_feat
rollouts ran out of turns, which is why the budget was raised, and at 250 the first run
stamped `max_turns_exceeded` on 0% and context-length errors on 0% over three steps. A row
that does overrun is masked by compact filtering rather than discarded.

### Turn budget

Upstream mini-swe-agent defaults to `agent.step_limit: 0` (unlimited) and relies on
`cost_limit` instead — which is inert here, since the gateway-routed model has no litellm cost
table and the harness sets `MSWEA_COST_TRACKING=ignore_errors`. Left unbounded, the cumulative
prompt keeps growing until vLLM rejects a turn with *"This model's maximum context length is N
tokens"*; the agent's retries all fail and rLLM discards the episode with an
`EnrichMismatchError` instead of scoring it.

`train.py` therefore wraps the harness in `StepLimitedMiniSweAgent`, which passes
`-c mini.yaml -c agent.step_limit=<recipe.agent_step_limit>` (naming `mini.yaml` again is
required: `-c` *replaces* the default config rather than layering on it). For openhands-sdk
the same value reaches `max_iteration_per_run` through `--agent-kwargs max_iterations`, and
the SDK stops on it by itself. Either way the engine counts gateway traces against the budget
and stamps `max_turns_exceeded`, which `budget_reward_scale` then halves rather than zeroes.

### Lengths

An AgentFlow batch row is one **merged trajectory**: the prompt is turn 1's prompt and the
response accumulates every later turn's observation + action delta. So `max_response_length`
(245760) has to cover a whole episode, while `rllm.rollout.train.max_tokens` (16384) caps a
single turn. Rollouts that end badly rather than finishing are removed by
[compact filtering](#compact-filtering-removal-not-masking).

### HuggingFace rate limits

Eight FSDP workers, eight vLLM servers and the gateway each resolve `Qwen/Qwen3.5-9B` on
startup. Unauthenticated that exceeds the Hub's 500-requests / 300s per-IP budget, and the
throttled process reports it as `OSError: Unable to load vocabulary from file` — a rate-limit
error wearing a corrupted-cache costume. `train_verl.sh` therefore defaults to
`HF_HUB_OFFLINE=1` (the snapshot is already in `$HF_HOME` by launch time). Export `HF_TOKEN`,
or `HF_HUB_OFFLINE=0`, if you actually want the hub consulted.

## What a healthy step looks like

The defaults on 8 x H200: 32 swe_feat tasks x `rollout.n=8`, Qwen3.5-9B with openhands-sdk,
second step of the first 9B run. The metric names carry the harness, so they read
`reward/openhands-sdk/...` here and `reward/mini-swe-agent/...` with the other harness.

**Is the plumbing right?**

| metric | why it matters | observed |
| --- | --- | --- |
| `training/rollout_actor_probs_pearson_corr` | actor's recomputed log-probs vs. what the policy actually sampled. The single best check that cumulative-token mode, `preserve_thinking` and the trace pipeline all line up. | **0.9989** (step 1 of the run read 0.9755, steps 2 and 3 were above 0.995) |
| `batch/merge_compression_ratio` | turns folded into one batch row by prefix extension. Equal to `batch/n_turns` means the whole episode merged; **1.0 means prefix extension is broken** and every turn became its own row. | **77.2** (= `n_turns`) |
| `batch/termination_reason/error` | rollouts that died instead of finishing — usually the context ceiling. | **0.0** |
| `batch/termination_reason/{max_turns_exceeded,agent_timeout}` | rollouts that ran out of budget; graded at half reward, not dropped. | 0.0 / 0.008 |

**Is there a learning signal?**

| metric | why it matters | observed |
| --- | --- | --- |
| `reward/openhands-sdk/{mean,max,std}` | is the verifier reachable at all by the policy? | 0.57 / 1.0 / 0.50 |
| `batch/openhands-sdk/fractions/{too_hard,effective}` | groups with no reward spread vs. groups that carry signal. | 0.06 / **0.75** |
| `advantage/openhands-sdk/std` | non-zero means GRPO has something to push on. | **0.43** |

A mean reward near 0.5 with three quarters of the groups effective is what picking the
training tasks by the policy's own pass counts buys: on an unfiltered SWE-smith slice the
untrained 4B scored 0/88 and every group was `too_hard`. `pg_loss = 0` with `grad_norm = 0`
and `too_hard = 1.0` is **not** a broken optimizer: GRPO normalizes reward within a group, so
a group where every rollout scores 0 contributes exactly zero advantage. The gradient appears
as soon as one rollout in a group solves its task; if it never does, the training set is too
hard for the starting policy rather than misconfigured. (`actor/pg_loss` is large in absolute
terms here, tens either way, because `loss_agg_mode=seq-mean-token-sum` sums over rows of
~100K tokens; its sign flips step to step and that is expected.)

**Is it fast enough?** A clean A/B on Qwen3.5-4B, 80 GB cards — same config, only
`flash-linear-attention` differs (the 9B's own timings are in
[Scaling from 4B to 9B](#scaling-from-4b-to-9b)):

| | torch fallback | with fla | |
| --- | --- | --- | --- |
| `timing_s/update_actor` | 344.3 s over 718K tokens | 62.8 s over 947K tokens | |
| ⤷ per token | 479 µs | **66 µs** | **7.2x** |
| `timing_s/old_log_probs` | 34.3 s | 24.9 s | |
| `perf/throughput` (incl. rollout) | 120 tok/s | **210 tok/s** | 1.75x |
| `perf/max_memory_allocated_gb` | 41.9 | **27.1** | |
| `rollout_actor_probs_pearson_corr` | 0.999602 | **0.999662** | |

Two things worth noting. First, the **first** step after installing fla is slower than steady
state (`update_actor` 145 s) while triton compiles and autotunes the kernels; the cache is on
disk, so it is a one-time cost per machine. Second, the fused path does not just run faster —
it agrees with vLLM's rollout slightly *better* than the torch fallback does. A standalone
forward comparison of the two implementations shows ~0.28 max logit difference on a bf16 model
(different reduction order), which sounds alarming in isolation; the pearson metric is the one
that answers whether it matters, and it moved the right way.

## Agent image mount

`RLLM_AGENT_IMAGE=auto` (the default) bakes the harness's agent (openhands-sdk here) into a
small local image once and mounts it read-only at `/opt/rllm/agent` in every task sandbox
(Docker `type=image` mount), so no rollout pays for a per-task install. Same mechanism as
`rllm eval --agent-image`. The image is Debian based, so a musl (Alpine) task image cannot run
its python; `recipe/eval/swebench-pro-v2/prepare_swebenchpro_v2.py` adds a glibc runtime to
those task images for exactly this reason.

* Docker backend only. `modal` / `daytona` fall back to a per-task install.
* `RLLM_AGENT_IMAGE=skip` forces the per-task install path.
* Building the image needs network on the *host*; the sandbox itself does not install anything.

## Hiding git history

SWE task images ship commits past the base commit. SWE-smith's HEAD is the bug-injection
commit, so `git show HEAD` prints the fix; SWE-rebench / SWE-Gym / R2E-Gym keep the upstream fix
on a branch or tag. In RL that is worse than in eval: a rollout that copies the fix earns reward,
and the policy learns to look. `recipe.hide_git_history=true` turns on the same mechanism as
`rllm eval --hide-git-history`: `SandboxTaskHooks`
moves `<workdir>/.git` to the host after setup, leaves a one-commit repository of the current
tree for the agent, and restores the original before the verifier (`rllm/sandbox/git_history.py`).

* Docker backend only; other backends fail the rollout instead of running with the history in place.
* The workdir comes from `task.toml` `[environment].workdir`, else the Dockerfile `WORKDIR`.
* On in this recipe (`recipe.hide_git_history=true`): the pass counts that picked the training
  tasks were measured with the history hidden, so training sees the same repos. The
  hide/restore time shows up as `time/git_hide_s` in the setup metrics.

## Sandbox network

Docker sandboxes start on `rllm-sandbox-isolated`, a network with no way out except a relay
container (`rllm-egress-relay`) that forwards only the gateway's port to the host: the agent can
call the model and nothing else. With the internet open, a policy can fetch the task's own
upstream release or repository and copy the fix. Implementation: `rllm/sandbox/backends/egress.py`.

| config | CLI | default | effect |
|---|---|---|---|
| `recipe.agent_network` | `rllm eval --agent-network` | `false` | internet while the agent runs |
| `recipe.verify_network` | `rllm eval --verify-network` | `true` | internet for the verifier only, once the agent is done |

Keep `verify_network` on: SWE-bench Verified's `test.sh` runs `uv run parser.py` and SWE-smith's
runs `apt-get install` + `uv add ...`, and some tests download datasets or models. Both switches
join the sandbox to an ordinary bridge (`rllm-sandbox-verify`). Docker backend only.

### A hung verifier used to hang the whole run

`rllm/sandbox/backends/docker.py` accepted `exec(timeout=...)` and dropped it —
the docstring said so ("currently unused by Docker SDK"). So `task.toml`'s
`[verifier] timeout_sec` was a no-op on the docker backend and `exec_run`
blocked forever. One agent patch sent a verifier `pytest` into a loop and the
training run sat for **2h58m** at 63/64 of a rollout step, GPUs at 0%, that
container at **519 GB RSS**. Nothing in the stack could end it.

`exec()` now enforces the timeout in two layers:

1. `timeout --kill-after=15s <sec>` inside the container. Cheap, and the
   container survives, so the episode is simply scored unsolved.
2. A client-side deadline. This is the layer that actually guarantees the
   caller unblocks. In the incident a `timeout` process was already `<defunct>`
   while its *grandchild* pytest kept running — GNU `timeout` signals only its
   direct child. Killing the container is the only thing that reliably reaps
   every descendant, so on expiry that is what happens.

Note the exit codes: GNU `timeout` returns 124 when SIGTERM sufficed but **137**
when it escalated to `--kill-after`'s SIGKILL, and 137 is also what an OOM kill
looks like. Elapsed time separates them, so a real OOM still surfaces as a
command failure rather than a timeout.

Containers were also created with no limits at all, which is why 519 GB was
reachable. `_sandbox_resource_kwargs` now maps them for docker too, mirroring
what Harbor's own compose applies — `deploy.resources.limits` sets `cpus` and
`memory` and nothing else, so this sets `nano_cpus` and `mem_limit` and nothing
else. Values come from the task's `[environment]`, and an undeclared field falls
back to Harbor's `EnvironmentConfig` default (1 cpu, 2048 MB) rather than to
"unlimited", so rLLM and Harbor run the same task under the same budget.

Two wrinkles in reading those values:

* **Both spellings exist.** Harbor canonicalizes on `memory_mb` / `storage_mb`
  and keeps `memory` / `storage` as deprecated string fields. swesmith and
  swebench-pro task dirs write `memory_mb = 4096`; swebench-verified writes
  `memory = '4G'`. `_parse_size_mb` reads the string form with the same units
  Harbor accepts (G/M/K) and, like Harbor, raises on anything else instead of
  guessing — a size written wrong should be visible. This fixed the remote
  backends too: daytona previously read only `memory_mb`/`storage_mb`, so every
  swebench-verified task silently got no memory or disk limit.
* **`storage_mb` is not applied to docker.** It would need `--storage-opt size=`,
  i.e. overlay2 on xfs with pquota, unavailable under the containerd snapshotter.

Note that `cpus` is a CFS quota, not a core mask: a single-process pytest is
unaffected, a parallel test run is slowed to the declared budget. That is the
budget Harbor already runs these tasks under.

## Fixes this recipe required in rLLM

Each of these was a hard failure of the native training path, not a tuning choice:

1. **`rllm/trainer/unified_trainer.py`** — the training warm queue created sandboxes without the
   agent-image mount while `SandboxTaskHooks` still marked the CLI as pre-provisioned, so every
   rollout died with `mini-swe-agent: command not found` (zero traces, reward 0). Now passes
   `agent_mount_image=`, mirroring `rllm/eval/runner.py`.
2. **`rllm-model-gateway` `proxy.py`** — cumulative token mode rewrites turn 2+ to
   `/v1/completions`, which has no reasoning or tool-call parser, and the old code handed the raw
   text back as `content`. A tool-calling agent then saw no `tool_calls` on any turn past the
   first and stalled after ~4 turns. The cumulative handler now parses the completion with the
   same renderer that built the prompt (`_completion_to_chat_message`), recovering `content`,
   `reasoning_content` and `tool_calls`. Turn count went 4 → 34 on the same task.

   The same applies to **streaming**: these tool calls are markup, so they cannot be recognised
   from a partial text delta without a per-family incremental parser. A streaming request that
   carries `tools` is therefore routed to `_handle_cumulative_buffered_stream`, which takes the
   completion non-streaming, runs it through the shared `_cumulative_completion` core, and
   re-emits it as well-formed `chat.completion.chunk` frames. The client keeps its SSE contract
   and gets the same message the JSON path would return; only the incrementality is lost.
   Requests without tools keep the true incremental path.
   Covered by `tests/integration/test_cumulative_tool_calls.py` (JSON + SSE).
3. **`rllm-model-gateway` `models.py` / `server.py` + `rllm/gateway/manager.py` +
   `rllm/trainer/config/rllm/base.yaml`** — new `gateway.renderer_kwargs`, so a renderer family's
   config can be overridden (`preserve_thinking`). Previously only the bare family name could be
   set, and `config_from_name("qwen3.6")` defaults `preserve_thinking=False`.
4. **`train.py`** uses `DatasetRegistry.load_dataset(..., as_tasks=True)`. Without it every row
   becomes a `Task` rooted at `dataset_dir="."` and verifier auto-detection fails with
   `No verifier configured for task ...`.
5. **`rllm-model-gateway` `token_accumulator.py`** — content-part lists
   (`[{"type": "text", ...}]`, what openhands-sdk sends) flattened to strings before the
   cumulative-mode renderer sees them; previously every tool result from turn 2 on rendered
   empty. See [Variants](#what-was-verified-without-a-gpu-and-what-was-not).
6. **`rllm/harnesses/tools/openhands_sdk_runner.py`** — honours `OPENHANDS_SDK_SYSTEM_PROMPT_PATH`
   (Harbor's name) so a harness can replace the SDK's system prompt.
7. **`rllm/sandbox/agent_image.py`** — the openhands-sdk bake needs no apt: `uv` is copied from
   its own image (main, PR #4), since bullseye's live security pool is gone.

## Files

```
recipe/grpo/qwen3_5/
├── README.md
├── .env.example                  # RLLM_HOME / HF_HOME / tokens; copy to .env (gitignored)
├── train.py                      # Hydra entry → unified AgentTrainer(agent_flow=..., backend="verl"); picks the harness from recipe.harness
├── workflow_harness.py           # StepLimitedOpenHandsSdk + WorkflowMixin/OpenHandsSdkWorkflow (docs upload, instruction prefix/suffix, system prompt, eval scorer)
├── workflow_scoring.py           # ComplianceEvaluation(collect, score): verifier wrapper every workflow scorer shares
├── workflows/                    # one package per workflow; __init__.py: WORKFLOWS = {"aidlc_v4": aidlc_v4.SPEC}
│   ├── spec.py                   #   WorkflowSpec
│   └── aidlc_v4/                 #   AI-DLC, copied from harbor-extension (see Variants → Provenance); __init__.py: SPEC
│       ├── docs/                 #     uploaded as is → /ai-dlc/core-workflow.md, /ai-dlc/rule-details/01..05-*.md
│       ├── instruction.md        #     joined to the task instruction (recipe.workflow.instruction_position: prefix | suffix)
│       ├── system-prompt.j2      #     replaces the SDK 1.42.1 system prompt (one section rewritten)
│       └── reward/               #     compliance signals + reward (see Compliance reward)
│           ├── rubric/           #       offline adherence rubric, vendored byte-identical
│           ├── episode.py        #       rLLM Episode -> rubric Run (front end chosen by harness)
│           ├── compliance.py     #       six signals (order_v6, s1..s5) and their mean
│           └── evaluator.py      #       collect_artifacts + score -> AidlcEvaluation
│   └── aidlc_v4_eval/            #   evaluation verifier: aidlc_v4's docs copied; legacy/ milestone-1 signals beside it
│       ├── reward/ruleset.yaml   #     hand-written: document lines -> atomic rules -> methods placed by kind and stage (+ rubric head)
│       ├── reward/methods/       #     one registered function per code judgment, with the materials it reads (form, procedure, claim, rule, atom, run)
│       ├── reward/measures.py    #     the run read once for every method (shared readings computed on first use)
│       ├── reward/rubric.yaml    #     GENERATED by reward/ruleset.py sync (rubric.md, ruleset.md too); checks.py looks each item up in methods/
│       └── snapshot/             #     verdicts on the 600 saved runs + 224 audited cells (scripts/aidlc_v4_eval_snapshot.py check / make)
├── tests/test_aidlc_reward.py    # unit tests for workflows/aidlc_v4/reward and the reward term in train.py
├── tests/test_aidlc_v4_eval.py   # workflows/aidlc_v4_eval: no aidlc_v4 / legacy imports, pinned copies, scoring, ruleset in step
├── tests/test_aidlc_v4_eval_hacks.py  # the hack suite, honest variants, audited real-run shapes
├── tests/test_aidlc_v4_eval_cases.py  # every code-scored method broken and kept by a case (gate)
├── train_verl.sh                 # launcher: env, transcript, exec (no knobs)
├── smoke_test.sh                 # 1 batch, minimal everything
├── val_tasks_swebenchverified_30.txt     # 4B-era SWE-bench Verified val pin (prepare_datasets.py)
├── config/
│   ├── config.yaml               # Hydra entry + recipe.* (agent, aidlc.*, datasets, turn budget, reward scale, sandbox)
│   ├── rllm_grpo.yaml            # the `rllm.*` tree (data, sampling, gateway, GRPO)
│   ├── verl_trainer.yaml         # verl-native (model, FSDP2 actor/ref, vLLM rollout)
│   └── variant/
│       ├── openhands_9b.yaml         # `variant=openhands_9b`: Qwen3.5-9B + openhands-sdk, no AI-DLC
│       ├── openhands_9b_aidlc.yaml   # `variant=openhands_9b_aidlc`: the above + recipe.workflow.name=aidlc_v4
│       ├── openhands_9b_aidlc_reward.yaml  # `variant=openhands_9b_aidlc_reward`: the above + recipe.workflow.compliance_reward.enable=true
│       ├── openhands_9b_aidlc_swegym.yaml  # `variant=openhands_9b_aidlc_swegym`: openhands_9b_aidlc on SWE-Gym; FSDP1, 1 update/step, no-think
│       ├── openhands_9b_aidlc_swegym_reward.yaml  # `variant=openhands_9b_aidlc_swegym_reward`: the above + compliance in the reward
│       ├── openhands_9b_aidlc_swegym_v2.yaml      # `variant=openhands_9b_aidlc_swegym_v2`: prompt v2 (swegym293_aidlc; instruction_position=suffix since 2026-10-19)
│       ├── openhands_9b_aidlc_swegym_v2_reward.yaml  # `variant=openhands_9b_aidlc_swegym_v2_reward`: v2 + compliance in the reward
│       ├── openhands_9b_swegym.yaml        # `variant=openhands_9b_swegym`: SWE-Gym control arm, workflow.name=null
│       └── openhands_9b_swegym_think.yaml  # `variant=openhands_9b_swegym_think`: no-workflow control at the speckit/openspec arms' setting (think on, 250 turns, 262144; validation pinned to aidlc_v4)
├── patches/
│   └── verl-pr6660-...patch      # backported verl fix (see Setup)
└── scripts/
    ├── prepare_datasets.py       # builds + registers the train/val benchmarks (SWE-smith / SWE-bench Verified)
    ├── prepare_swegym.py         # SkyRL-v0-293-data parquet -> swegym293 / swegym_val23 task dirs + registry (--instruction aidlc: prompt without SkyRL's six steps; --evaluate-py: hybrid verifier)
    ├── aidlc_entry_probe.py      # first-turn probe: how often does the model open /ai-dlc/core-workflow.md, per prompt arrangement
    ├── export_hf.py              # verl FSDP global_step_N -> vLLM-loadable HF dir laid out like the base model (merger + visual-key rename + mtp from base)
    ├── swegym_eval.py            # swegym eval_script, rebuilt from the vendored specs (byte-identical, 316/316)
    ├── swegym_specs.json         # vendored swegym MAP_REPO_VERSION_TO_SPECS / MAP_REPO_TO_PARSER (17 repos, 104 versions)
    ├── grade.py                  # in-sandbox swegym grader, stdlib only (copied into every task's tests/)
    ├── apply_verl_patches.sh     # applies patches/ to the installed verl
    ├── verify_cumulative.py      # asserts the renderer / cumulative-token invariants
    ├── mem_scaling.py            # activation memory vs sequence length
    └── pack_cost.py              # fwd+bwd cost of packed vs separate micro-batches
```
