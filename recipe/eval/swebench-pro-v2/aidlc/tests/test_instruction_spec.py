import pytest
from aidlc_exp.harness import instruction_with_spec


@pytest.mark.parametrize("tag", ["pr_description", "task_description"])
def test_spec_block_is_replaced(tag):
    instruction = f"head\n<{tag}>\nold spec\n</{tag}>\ntail"
    out = instruction_with_spec(instruction, "new spec\n")
    assert out == f"head\n<{tag}>\n\nnew spec\n\n</{tag}>\ntail"


def test_instruction_without_a_spec_block_fails():
    with pytest.raises(ValueError):
        instruction_with_spec("plain issue text", "spec")
