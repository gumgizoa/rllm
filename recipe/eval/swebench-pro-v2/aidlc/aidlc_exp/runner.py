#!/usr/bin/env python3
"""Drive an openhands-sdk conversation turn by turn inside the sandbox (AI-DLC SWE experiment).

Shipped into the sandbox next to rLLM's ``openhands_sdk_runner.py`` (imported as a module for its
LLM and tool-call helpers) and run with the SDK's own interpreter. Unlike that runner, which runs a
single ``conversation.run()``, this one keeps the conversation alive between turns so the host-side
orchestrator (Gate Router, user-simulator, UAT runner) can reply as the user:

  1. send the next user message, run until the agent's turn ends
  2. write ``<ipc>/turn-<n>.json``: how the turn ended, the agent's last message, steps used
  3. wait for ``<ipc>/reply-<n>.json``: {"action": "continue", "message": ...} or {"action": "stop"}

A turn ends when the agent replies without a tool call (``message``), calls the finish tool
(``finish``), hits the step budget (``step_limit``), overflows the model context (``context_exceeded``),
is stuck (``stuck``) or errors (``error``).
The step budget is for the whole conversation: user messages do not extend it.

Every condition (C1 included) uses the same SDK setup: the same tools, the same LLM wrapper, and the
same condenser setting (off by default in the configs: a run that overflows the model context is
scored as failed).

Environment: as rLLM's runner (``LLM_MODEL``, ``LLM_BASE_URL``, ``LLM_API_KEY``,
``OPENHANDS_DEFAULT_TOOLS``).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import threading
import time
import traceback


def write_json(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


NEUTRAL_FINISH_DESCRIPTION = """Signals that the whole task is complete.

Use this tool only when everything you were asked to do is complete. If your instructions define a
workflow with approval steps, the task is complete only after its last step has been approved.
Do not use it to ask questions, to request a review or an approval, or to wait for the user's reply:
send a normal message without a tool call for that.
The user may still reply after you call it, for example with acceptance feedback; if they do, continue
the work as they ask.

The message should summarise the actions taken and their results.
"""

TRANSIENT = ("BadGateway", "ServiceUnavailable", "InternalServerError", "APIConnectionError", "Timeout", "ServerDisconnected", "Broken pipe", "Connection reset", "upstream error", "502", "503", "504")


def is_transient(error: str) -> bool:
    """A model-server failure (not a bad request, not a context-window or agent error)."""
    return any(t in error for t in TRANSIENT) and "ContextWindow" not in error and "BadRequest" not in error


def reasoning_since_last_user(llm_cls):
    """Send past reasoning only for the assistant turns after the last user message.

    rLLM's runner re-sends the reasoning of every past assistant turn, and the Qwen3.8 template renders
    all of it (measured: 47,636 of 257,574 prompt tokens at the end of an AI-DLC run). Qwen3 templates
    themselves keep reasoning only after the last user query. With one user message (C1) nothing
    changes; with gate replies the reasoning of earlier, closed turns is dropped. The turns of the
    current user turn keep theirs, so the empty-``<think>`` problem the rLLM wrapper fixes does not return.
    """

    class SinceLastUser(llm_cls):
        def _to_chat_dicts(self, messages):
            dicts = super()._to_chat_dicts(messages)
            last_user = max((i for i, d in enumerate(dicts) if d.get("role") == "user"), default=-1)
            for d in dicts[:last_user]:
                if d.get("role") == "assistant":
                    d.pop("reasoning_content", None)
                    d.pop("reasoning", None)
            return dicts

    return SinceLastUser


def is_context_overflow(error: str) -> bool:
    """The conversation no longer fits the model context (no condenser): the run ends and counts as failed."""
    e = error.lower()
    return "contextwindow" in e or "context window" in e or "maximum context length" in e or "context length" in e


def wait_reply(path: str, stop_path: str, poll: float = 1.0) -> dict:
    while True:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        if os.path.exists(stop_path):
            return {"action": "stop"}
        time.sleep(poll)


def dump_conversation(conversation, path: str) -> None:
    """Every conversation event as JSON lines (gzip) for offline analysis of the context (what filled it)."""
    import gzip

    try:
        with gzip.open(path, "wt", encoding="utf-8") as f:
            for ev in list(conversation.state.events):
                try:
                    f.write(ev.model_dump_json() + "\n")
                except Exception as e:  # noqa: BLE001 - one unserialisable event must not lose the rest
                    f.write(json.dumps({"kind": type(ev).__name__, "dump_error": str(e)}) + "\n")
    except Exception as e:  # noqa: BLE001 - diagnostics only
        print(f"aidlc runner: conversation dump failed: {e}", flush=True)


def protect_from_oom(period: float = 2.0) -> None:
    """Make the agent's tool processes, not this runner, the container OOM killer's first victims.

    A test suite run by the agent (e.g. jest with many workers) can exhaust the container memory; the kernel
    then kills the largest process, which can be this runner, ending the rollout with no result. Every child of
    the runner (the terminal tool's shell) gets ``oom_score_adj`` 1000, which its descendants inherit. Raising
    the value needs no privilege; lowering the runner's own would need CAP_SYS_RESOURCE.
    """

    def loop() -> None:
        me = str(os.getpid())
        while True:
            for pid in os.listdir("/proc"):
                if not pid.isdigit():
                    continue
                try:
                    with open(f"/proc/{pid}/stat") as f:
                        ppid = f.read().rsplit(")", 1)[1].split()[1]
                    if ppid == me:
                        with open(f"/proc/{pid}/oom_score_adj", "r+") as f:
                            if f.read().strip() != "1000":
                                f.seek(0)
                                f.write("1000")
                except (OSError, IndexError):
                    continue
            time.sleep(period)

    threading.Thread(target=loop, name="oom-protect", daemon=True).start()


def main() -> int:
    parser = argparse.ArgumentParser(description="Turn-by-turn openhands-sdk runner")
    parser.add_argument("--instruction-file", required=True)
    parser.add_argument("--ipc-dir", required=True)
    parser.add_argument("--system-suffix-file", default="")
    parser.add_argument("--max-steps", type=int, default=500)
    parser.add_argument("--condenser-max-tokens", type=int, default=0, help="0 disables the condenser")
    parser.add_argument("--condenser-max-size", type=int, default=240)
    parser.add_argument("--strict-tool-calls", action="store_true")
    parser.add_argument("--finish-tool", choices=("sdk", "neutral"), default="sdk", help="description of the finish tool (same tool, same action)")
    parser.add_argument(
        "--reasoning-replay",
        choices=("all", "since_last_user"),
        default="all",
        help="past reasoning sent back: every assistant turn (rLLM runner default) or only the turns after the last user message",
    )
    args = parser.parse_args()
    protect_from_oom()

    workspace = os.getcwd()
    here = os.path.dirname(os.path.abspath(__file__))
    # Import from an empty directory (see openhands_sdk_runner.main): litellm appends the cwd to sys.path.
    os.chdir(tempfile.mkdtemp(prefix="openhands-sdk-import-"))
    sys.path.insert(0, here)
    import openhands_sdk_runner as base  # rLLM's runner, shipped next to this file
    from openhands.sdk import LLM, Agent, AgentContext, Conversation, Tool
    from openhands.sdk.context.condenser import LLMSummarizingCondenser
    from openhands.sdk.event import ActionEvent, MessageEvent
    from openhands.sdk.event.conversation_error import ConversationErrorEvent
    from openhands.sdk.tool.builtins.finish import FinishAction
    from openhands.tools.file_editor import FileEditorTool
    from openhands.tools.task_tracker import TaskTrackerTool
    from openhands.tools.terminal import TerminalTool

    if args.finish_tool == "neutral":
        # FinishTool.create() reads this module global when the agent builds its tools; only the
        # description changes (same name, action and executor). The SDK text tells the model to finish
        # when information is missing and to put follow-up questions in the finish message.
        import openhands.sdk.tool.builtins.finish as finish_module

        finish_module.TOOL_DESCRIPTION = NEUTRAL_FINISH_DESCRIPTION
    if args.strict_tool_calls:
        import openhands.sdk.agent.agent as agent_module

        base.strict_tool_calls(agent_module)
    os.chdir(workspace)

    model = os.environ["LLM_MODEL"]
    llm_cls = base.reasoning_replay_llm(LLM)
    if args.reasoning_replay == "since_last_user":
        llm_cls = reasoning_since_last_user(llm_cls)
    # 900 s per request: under load a healthy request can take minutes; the SDK default (300 s) abandons and
    # re-sends it, which only adds load. Same value in every condition.
    llm = llm_cls(model=model, api_key=os.environ.get("LLM_API_KEY", "sk-rllm-gateway"), base_url=os.environ.get("LLM_BASE_URL"), usage_id="agent", timeout=900)
    tools = [Tool(name=TerminalTool.name), Tool(name=FileEditorTool.name), Tool(name=TaskTrackerTool.name)]
    agent_kwargs = base.agent_kwargs_from_env(os.environ)
    if args.system_suffix_file:
        with open(args.system_suffix_file, encoding="utf-8") as f:
            agent_kwargs["agent_context"] = AgentContext(system_message_suffix=f.read())
    if args.condenser_max_tokens > 0:
        condenser_llm = llm_cls(model=model, api_key=os.environ.get("LLM_API_KEY", "sk-rllm-gateway"), base_url=os.environ.get("LLM_BASE_URL"), usage_id="condenser", timeout=900)
        agent_kwargs["condenser"] = LLMSummarizingCondenser(llm=condenser_llm, max_tokens=args.condenser_max_tokens, max_size=args.condenser_max_size, keep_first=2)
    agent = Agent(llm=llm, tools=tools, **agent_kwargs)
    conversation = Conversation(agent=agent, workspace=workspace, max_iteration_per_run=args.max_steps)

    with open(args.instruction_file, encoding="utf-8") as f:
        message = f.read()
    ipc = args.ipc_dir
    os.makedirs(ipc, exist_ok=True)
    stop_path = os.path.join(ipc, "stop")
    print(f"aidlc runner: model={model} workspace={workspace} max_steps={args.max_steps} condenser_max_tokens={args.condenser_max_tokens} suffix={bool(args.system_suffix_file)}", flush=True)

    def agent_steps() -> int:
        # one LLM response per step; parallel tool calls of one response share its id
        ids = set()
        for ev in conversation.state.events:
            rid = getattr(ev, "llm_response_id", None)
            if getattr(ev, "source", None) == "agent" and rid:
                ids.add(rid)
        return len(ids)

    def commands_since(start_index: int) -> list[str]:
        out = []
        for ev in list(conversation.state.events)[start_index:]:
            if isinstance(ev, ActionEvent) and getattr(ev, "source", None) == "agent":
                cmd = getattr(ev.action, "command", None)
                if isinstance(cmd, str) and getattr(ev, "tool_name", "") == TerminalTool.name:
                    out.append(cmd[:500])
        return out[-200:]

    turn = 0
    n_usages = 0
    while True:
        turn += 1
        first_event = len(conversation.state.events)
        used = agent_steps()
        remaining = args.max_steps - used
        start = time.time()
        end_type, text, error = "message", "", ""
        if remaining <= 0:
            end_type = "step_limit"
        else:
            conversation.max_iteration_per_run = remaining
            try:
                conversation.send_message(message)
            except Exception as e:  # noqa: BLE001 - reported to the orchestrator
                end_type, error = "error", f"{type(e).__name__}: {e}"
            # Transient model-server failures (dropped connections, 5xx, timeouts) that outlast the SDK's own
            # retries resume the same turn instead of ending the rollout: the conversation state is kept,
            # run() continues from the last event. Counted per turn in infra_retries.
            infra_retries = 0
            while end_type != "error" or (error and is_transient(error) and infra_retries < 3):
                if end_type == "error":
                    infra_retries += 1
                    print(f"aidlc runner: transient error, resuming the turn ({infra_retries}/3): {error[:300]}", flush=True)
                    time.sleep(30 * infra_retries)
                    end_type, error = "message", ""
                    conversation.max_iteration_per_run = max(1, args.max_steps - agent_steps())
                try:
                    conversation.run()
                except Exception as e:  # noqa: BLE001 - reported to the orchestrator
                    end_type, error = "error", f"{type(e).__name__}: {e}"
                    traceback.print_exc()
                    continue
                status = str(conversation.state.execution_status.value).lower()
                last_err = next((ev for ev in reversed(list(conversation.state.events)) if isinstance(ev, ConversationErrorEvent)), None)
                if status == "error" and last_err is not None and getattr(last_err, "code", "") != "MaxIterationsReached" and is_transient(f"{last_err.code}: {getattr(last_err, 'detail', '')}"):
                    end_type, error = "error", f"{last_err.code}: {getattr(last_err, 'detail', '')}"
                    continue
                break
            if end_type != "error":
                status = str(conversation.state.execution_status.value).lower()
                events = list(conversation.state.events)
                last_err = next((ev for ev in reversed(events) if isinstance(ev, ConversationErrorEvent)), None)
                last_agent = next((ev for ev in reversed(events) if getattr(ev, "source", None) == "agent" and isinstance(ev, (ActionEvent, MessageEvent))), None)
                if status == "stuck":
                    end_type = "stuck"
                elif status == "error":
                    code = getattr(last_err, "code", "") if last_err else ""
                    end_type = "step_limit" if code == "MaxIterationsReached" else "error"
                    error = f"{code}: {getattr(last_err, 'detail', '')}" if last_err else "error"
                elif isinstance(last_agent, ActionEvent) and isinstance(last_agent.action, FinishAction):
                    end_type, text = "finish", last_agent.action.message
                elif isinstance(last_agent, MessageEvent):
                    end_type = "message"
                    text = "".join(getattr(c, "text", "") for c in last_agent.llm_message.content)
                else:
                    end_type, error = "error", f"unrecognised end of turn (status={status})"
        if end_type == "error" and is_context_overflow(error):
            end_type = "context_exceeded"
        usage = llm.metrics.accumulated_token_usage
        # prompt size of each model call of this turn (diagnoses where the context grows)
        step_prompts = [getattr(u, "prompt_tokens", 0) for u in getattr(llm.metrics, "token_usages", [])[n_usages:]]
        n_usages = len(getattr(llm.metrics, "token_usages", []))
        write_json(
            os.path.join(ipc, f"turn-{turn}.json"),
            {
                "turn": turn,
                "end_type": end_type,
                "message": text,
                "error": error,
                "steps_used": agent_steps(),
                "max_steps": args.max_steps,
                "seconds": round(time.time() - start, 1),
                "prompt_tokens": getattr(usage, "prompt_tokens", None),
                "completion_tokens": getattr(usage, "completion_tokens", None),
                "step_prompt_tokens": step_prompts,
                "n_events": len(conversation.state.events),
                "commands": commands_since(first_event),
                "infra_retries": infra_retries if remaining > 0 else 0,
            },
        )
        print(f"aidlc runner: turn {turn} ended: {end_type} steps={agent_steps()}", flush=True)
        reply = wait_reply(os.path.join(ipc, f"reply-{turn}.json"), stop_path)
        if reply.get("action") != "continue":
            break
        message = reply["message"]
    dump_conversation(conversation, os.path.join(ipc, "conversation.jsonl.gz"))
    write_json(os.path.join(ipc, "done.json"), {"turns": turn, "steps_used": agent_steps()})
    print("aidlc runner: done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
