"""``rllm eval`` with the training gateway settings, to check AI-DLC rollouts with verify_cumulative.py (2026-12-01).

Runs the rllm CLI in-process with ``rllm.gateway.manager.EvalGatewayManager`` (imported inside
``rllm.eval.runner.run``) replaced by one that is set up like
recipe/grpo/qwen3_5/config/rllm_grpo.yaml: cumulative token mode, renderer qwen3.6 with the
``preserve_thinking`` given in ``$VERIFY_PRESERVE_THINKING`` (default true), logprobs and token ids from vLLM,
and traces in a sqlite store at ``$VERIFY_DB``. The gateway pins ``body.model`` to ``--model`` (the vLLM
served name) and also loads the tokenizer from it, so the served name is mapped to ``$VERIFY_TOKENIZER``
(default Qwen/Qwen3.5-9B) for the tokenizer only. Then::

    MODEL_PATH=Qwen/Qwen3.5-9B python recipe/grpo/qwen3_5/scripts/verify_cumulative.py $VERIFY_DB

Usage: the arguments of ``rllm eval`` (see out/launch/verify_cumulative_aidlc_1201.sh).
"""

from __future__ import annotations

import os
import sys

import transformers

import rllm.gateway.manager as gateway_manager
from rllm.gateway.manager import EvalGatewayManager

DB = os.environ["VERIFY_DB"]
TOKENIZER = os.environ.get("VERIFY_TOKENIZER", "Qwen/Qwen3.5-9B")
PRESERVE = os.environ.get("VERIFY_PRESERVE_THINKING", "true").lower() == "true"


class TrainingLikeGateway(EvalGatewayManager):
    add_logprobs = True
    add_return_token_ids = True

    def __init__(self, upstream_url: str, model: str, **kwargs) -> None:
        super().__init__(upstream_url, model, **kwargs)
        self.store, self.db_path = "sqlite", DB
        self.cumulative_token_mode = True
        self.renderer_family = "qwen3.6"
        self.renderer_kwargs = {"preserve_thinking": PRESERVE}
        served = model
        original = transformers.AutoTokenizer.from_pretrained

        def from_pretrained(name, *args, **kw):
            return original(TOKENIZER if name == served else name, *args, **kw)

        transformers.AutoTokenizer.from_pretrained = from_pretrained

    # the engine deletes a rollout's traces once its episode is built; keep them for verify_cumulative.py
    async def adelete_session(self, session_id: str) -> int:
        return 0

    async def adelete_sessions(self, session_ids) -> int:
        return 0


gateway_manager.EvalGatewayManager = TrainingLikeGateway

if __name__ == "__main__":
    from rllm.cli.main import cli

    sys.argv = ["rllm", "eval", *sys.argv[1:]]
    cli()
