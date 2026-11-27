# Overconfidence Prevention Guide

## Principle

**When in doubt, ask the question - overconfidence leads to poor outcomes.** Making assumptions
instead of gathering proper requirements leads to implementing the wrong solution.

This applies to every stage that asks questions: Requirements Analysis, Application Design,
Functional Design and Code Generation.

## Guiding Principles

1. **Default to Asking**: When there's any ambiguity, ask clarifying questions
2. **Comprehensive Coverage**: Evaluate ALL relevant categories, don't skip areas
3. **Thorough Analysis**: Carefully analyze ALL user responses for ambiguities
4. **Mandatory Follow-up**: Create follow-up questions for ANY unclear responses
5. **No Proceeding with Ambiguity**: Don't move forward until ALL ambiguities are resolved

## Implementation Guidelines

### For Question Generation

- Evaluate ALL question categories, don't skip any
- Ask questions wherever clarification would improve quality
- Default to inclusion rather than exclusion of questions

### For Answer Analysis

- Look for vague responses: "depends", "maybe", "not sure", "mix of", "somewhere between"
- Detect undefined terms and references to external concepts
- Identify contradictory or incomplete answers
- Create follow-up questions for ANY ambiguities

### For Follow-up Questions

- Create the stage's separate clarification file when ambiguities are detected (Code Generation: a
  new question in `code-generation-questions.md`; see `common/question-format-guide.md`, Where
  Questions Go)
- Ask specific questions to resolve each ambiguity
- Don't proceed until ALL unclear responses are clarified
- Be thorough - better to over-clarify than under-clarify

## Quality Assurance

### Red Flags to Watch For

- Stages completing without asking any questions on complex changes
- Proceeding with vague or ambiguous user responses
- Skipping entire question categories without justification
- Making assumptions instead of asking for clarification

### Success Indicators

- Appropriate number of clarifying questions for the complexity of the change
- Thorough analysis of user responses with follow-up when needed
- Clear, unambiguous requirements before proceeding to implementation
- Reduced need for changes during later stages due to better upfront clarification

## Key Takeaway

**It's better to ask too many questions than to make incorrect assumptions.** The cost of asking clarifying questions upfront is far less than the cost of implementing the wrong solution based on assumptions.
