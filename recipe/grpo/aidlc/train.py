"""GRPO under the AI-DLC workflow: recipe/grpo/qwen3_5 with aidlc_exp's harness.

Everything but the agent flow is qwen3_5's: the trainer setup, dataset loading and SWE-Master's budget reward
scaling come from ``recipe/grpo/qwen3_5/train.py`` (imported, unchanged), and ``config/config.yaml`` uses qwen3_5's
``rllm_grpo`` and ``verl_trainer`` config groups with a copy of its ``recipe.*`` block. The agent flow is ``aidlc_exp.harness.AidlcOpenHandsHarness``: the agent
follows the AI-DLC workflow inside the task sandbox and the host replies as the user (Gate Router, user-simulator,
stage judge); the gateway records every agent call, so a rollout is one cumulative trajectory as for qwen3_5.

Run from the rllm repository root, normally through ``train_verl.sh``::

    python recipe/grpo/aidlc/train.py rllm.trainer.experiment_name=my-run
"""

from __future__ import annotations

import importlib.util
import logging
import os
from pathlib import Path

import hydra
from aidlc_exp.harness import AidlcOpenHandsHarness
from omegaconf import DictConfig, OmegaConf

from rllm.trainer import AgentTrainer

logger = logging.getLogger(__name__)

REPO_DIR = Path(__file__).resolve().parents[3]


def _qwen3_5_train():
    """recipe/grpo/qwen3_5/train.py (a script directory, not a package)."""
    spec = importlib.util.spec_from_file_location("qwen3_5_train", REPO_DIR / "recipe" / "grpo" / "qwen3_5" / "train.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = _qwen3_5_train()


def make_agent_flow(recipe) -> AidlcOpenHandsHarness:
    """The aidlc harness with the recipe's turn budget and SDK tool settings on top of ``recipe.aidlc``."""
    kwargs = OmegaConf.to_container(recipe.aidlc, resolve=True)
    atoms_dir = Path(kwargs["atoms_dir"])
    kwargs["atoms_dir"] = str(atoms_dir if atoms_dir.is_absolute() else REPO_DIR / atoms_dir)
    kwargs.update(
        max_iterations=int(recipe.agent_step_limit),
        include_default_tools=[str(t) for t in recipe.openhands_default_tools],
        strict_tool_calls=bool(recipe.openhands_strict_tool_calls),
    )
    agent_flow = AidlcOpenHandsHarness()
    leftovers = agent_flow.configure({"agent_kwargs": kwargs})
    if leftovers:
        raise SystemExit(f"aidlc harness did not take {sorted(leftovers)}")
    return agent_flow


@hydra.main(config_path="config", config_name="config", version_base=None)
def main(config: DictConfig) -> None:
    recipe = config.recipe
    train_dataset = base._load(recipe.train_dataset, recipe.train_split, recipe.get("train_limit"), "train")
    val_dataset = base._load(recipe.val_dataset, recipe.val_split, recipe.get("val_limit"), "val") if recipe.get("val_dataset") else None

    agent_image = os.environ.get("RLLM_AGENT_IMAGE", recipe.agent_image)
    os.environ["RLLM_AGENT_IMAGE"] = str(agent_image)
    agent_flow = make_agent_flow(recipe)
    agent_flow.configure({"agent_image": agent_image})

    trainer = AgentTrainer(
        backend="verl",
        agent_flow=agent_flow,
        config=config,
        train_dataset=train_dataset,
        val_dataset=val_dataset,
        sandbox_backend=os.environ.get("SANDBOX_BACKEND", recipe.sandbox_backend),
        sandbox_concurrency=recipe.get("sandbox_concurrency"),
        hide_git_history=bool(recipe.hide_git_history),
        agent_network=bool(recipe.agent_network),
        verify_network=bool(recipe.verify_network),
        traj_grouping_hook=base.make_budget_scaled_grouping_hook(float(recipe.budget_reward_scale)),
    )
    trainer.train()


if __name__ == "__main__":
    main()
