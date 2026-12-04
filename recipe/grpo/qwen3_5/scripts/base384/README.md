# base384: base Qwen3.5-9B on the 384 bugfix + feature tasks, tasks-only workflow

Runs the base model (no training) over `swefeat_bugfix_384` (feat-py 162, feat-go 109, bugfix 113) with
the `openspec_ff_tasksonly` workflow and its reduced rubric, to look at how the rubric items move together
and to check the verifier. Defaults are for an AWS GPU instance with the NVMe disk at `/opt/dlami/nvme`;
`common.sh` lists the values and each can be set in the environment (`BASE384_ROOT`, `GPUS`, ...).

Order on a fresh instance:

```bash
bash setup_docker_nvme.sh            # docker data-root AND containerd root -> NVMe (sudo), before any image
uv venv --python 3.12 && source .venv/bin/activate && uv pip install -e ".[harbor]" wandb   # in the repo root
wandb login                          # or a ~/.netrc entry for api.wandb.ai; `wandb_log.py smoke --once` must print a run
bash fetch.sh                        # tasks from S3 (aws cli), base model from Hugging Face
RLLM_HOME=$ROOT/rllm-home python register.py $DATA_DIR $ROOT/images.tsv              # values from common.sh
bash build_images.sh 12              # 384 images, about 1.7 TB; stops when the image disk runs low
bash serve.sh up                     # one vLLM server per GPU; `serve.sh status` prints 1 per ready server
for r in 1 2 3; do bash run_eval.sh r$r; done
bash serve.sh down
```

Results: `$ROOT/out/episodes_<tag>/s<k>/` (one JSON per run, with the compliance signals and the saved
workflow outputs) and `$ROOT/out/<tag>_s<k>.json`. Everything on the instance is lost when a capacity
block ends; copy `$ROOT/out` to S3 before that.

wandb: `rllm eval` logs nothing there, so `run_eval.sh` starts `wandb_log.py` beside each pass. It reads the
finished runs every two minutes and logs the pass as the run `base384-<tag>` of `$WANDB_ENTITY/$WANDB_PROJECT`
(`dokpamo/qwen3_5-swe-grpo`; the API key has to be one made in that team's organization): resolved, compliance, the three groups, reward, every item's pass rate, the
numbers per split, and at the end a table with one row per task. `WANDB=0` turns it off; its log is
`$ROOT/out/logs/wandb_<tag>.log`. A pass that was interrupted and started again continues the same wandb run.

Where images go: with docker's containerd image store, layers are kept under containerd's `root`
(`/var/lib/containerd` unless `/etc/containerd/config.toml` says otherwise), not under docker's
`data-root`. `build_images.sh` prints the directory it found and the free space before it starts.
