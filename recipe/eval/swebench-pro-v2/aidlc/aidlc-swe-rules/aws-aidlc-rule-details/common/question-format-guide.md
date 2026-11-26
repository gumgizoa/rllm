# Question Format Guide

## MANDATORY: All Questions Must Use This Format

### Rule: Never Ask Questions in Chat

**CRITICAL**: You must NEVER ask questions directly in the chat. ALL questions must be placed in dedicated question files.
Do not ask in chat for permission to continue, offer choices of how to proceed, or end your turn saying
that you are waiting: the user replies only to a question file or a stage completion message.

### Where Questions Go

**MANDATORY**:

- Write questions ONLY in the question files that the rule file of the stage you are working on names,
  at exactly the path it gives. Never create a question file under any other name or path: the user
  does not answer it there.
- Only Requirements Analysis, Application Design, Functional Design and Code Generation (Part 1 and
  Part 2, acceptance rework included) ask questions. Reverse Engineering, Workflow Planning and Build
  and Test NEVER ask questions: record your assumption in the stage's artifact and continue.
- Write a question in the question file of the stage you are working on, even when it concerns an
  earlier stage's result (for example, a requirement gap found during Code Generation goes into the
  Code Generation question file).
- A file holds one kind of question: questions, or clarification questions. Never put a clarification
  question into a question file or a plan, or a plain question into a clarification file.
- A new question that does not follow up on an earlier answer is a plain question: add it to the
  stage's question file or plan with the next number.
- The file name sets the layout: a name ending in `-clarification-questions.md` is a clarification
  file, a name ending in `-plan.md` is a plan with a `## Questions` section, any other name is a
  question file.

### Headings: One Level Below Their Section

A question heading sits exactly one level below the heading that contains it:

| File               | Containing heading                                                     | Question heading               |
| ------------------ | ---------------------------------------------------------------------- | ------------------------------ |
| Question file      | `# [Title]` (the file title)                                           | `## Question 1`                |
| Plan               | `## Questions`                                                         | `### Question 1`               |
| Clarification file | `## Contradiction 1: [description]` or `## Ambiguity 1: [description]` | `### Clarification Question 1` |

**CRITICAL**:

- The heading text is exactly `Question [N]` (or `Clarification Question [N]` in a clarification
  file), optionally followed by a title after a colon; no other words before it (not `Design Question 1`)
- `[N]` is a whole number, unique within the file. Never number a follow-on question `2b` or `2.1`: give
  it the next number and refer to the earlier question in its text ("If you chose A in Question 2, ...")
- A question runs to the next heading of the same or a higher level; you may add lower-level headings
  (for example `#### Context`) inside it
- Each question has exactly ONE `[Answer]:` line, after its options

### Question Structure

Every question must include meaningful options plus "Other" as the last option:

```markdown
## Question [Number]
[Clear, specific question text]

A) [First meaningful option]

B) [Second meaningful option]

[...additional options as needed...]

X) Other (please describe after [Answer]: tag below)

[Answer]: 
```

In a plan, the same structure is one level lower, inside the `## Questions` section:

```markdown
## Questions

### Question 1
[Clear, specific question text]

A) [First meaningful option]

B) [Second meaningful option]

C) Other (please describe after [Answer]: tag below)

[Answer]: 
```

**CRITICAL**:

- "Other" is MANDATORY as the LAST option for every question
- Only include meaningful options - don't make up options to fill slots
- Use as many or as few options as make sense (minimum 2 + Other)
- **Each option must be separated by a blank line** so strict CommonMark renderers (IntelliJ, PyCharm, etc.) display them on separate lines instead of collapsing them into a single paragraph

### Complete Example

```markdown
# Requirements Clarification Questions

Please answer the following questions to help clarify the requirements.

## Question 1
What is the primary user authentication method?

A) Username and password

B) Social media login (Google, Facebook)

C) Single Sign-On (SSO)

D) Multi-factor authentication

E) Other (please describe after [Answer]: tag below)

[Answer]: 

## Question 2
Will this be a web or mobile application?

A) Web application

B) Mobile application

C) Both web and mobile

D) Other (please describe after [Answer]: tag below)

[Answer]: 

## Question 3
Is this a new project or existing codebase?

A) New project (greenfield)

B) Existing codebase (brownfield)

C) Other (please describe after [Answer]: tag below)

[Answer]: 
```

### User Response Format

Users will answer by filling in the letter choice after [Answer]: tag:

```markdown
## Question 1
What is the primary user authentication method?

A) Username and password

B) Social media login (Google, Facebook)

C) Single Sign-On (SSO)

D) Multi-factor authentication

E) Other (please describe after [Answer]: tag below)

[Answer]: C
```

### Reading User Responses

After user confirms completion:

1. Read the question file
2. Extract answers after [Answer]: tags
3. Validate all questions are answered
4. Proceed with analysis based on responses

### Multiple Choice Guidelines

#### Option Count

- Minimum: 2 meaningful options + "Other" (A, B, C)
- Typical: 3-4 meaningful options + "Other" (A, B, C, D, E)
- Maximum: 5 meaningful options + "Other" (A, B, C, D, E, F)
- **CRITICAL**: Don't make up options just to fill slots - only include meaningful choices

#### Option Quality

- Make options mutually exclusive
- Cover the most common scenarios
- Only include meaningful, realistic options
- **ALWAYS include "Other" as the LAST option** (MANDATORY)
- Be specific and clear
- **Don't make up options to fill A, B, C, D slots**

#### Good Example

```markdown
## Question 5
What database technology will be used?

A) Relational (PostgreSQL, MySQL)

B) NoSQL Document (MongoDB, DynamoDB)

C) NoSQL Key-Value (Redis, Memcached)

D) Graph Database (Neo4j, Neptune)

E) Other (please describe after [Answer]: tag below)

[Answer]: 
```

#### Bad Example (Avoid)

```markdown
## Question 5
What database will you use?

A) Yes

B) No

C) Maybe

[Answer]: 
```

### Workflow Integration

#### Step 1: Create Question File

```markdown
Write the questions to the question file named in the stage's rule file (see Where Questions Go)
```

#### Step 2: Inform User

```text
"I've created [file path] with [X] questions. 
Please answer each question by filling in the letter choice after the [Answer]: tag. 
If none of the options match your needs, choose the last option (Other) and describe your preference. Let me know when you're done."
```

#### Step 3: Wait for Confirmation

Wait for user to say "done", "completed", "finished", or similar.

#### Step 4: Read and Analyze

```text
Read the question file
Extract all answers
Validate completeness
Proceed with analysis
```

### Error Handling

#### Missing Answers

If any [Answer]: tag is empty:

```text
"I noticed Question [X] is not answered. Please provide an answer using one of the letter choices 
for all questions before proceeding."
```

#### Invalid Answers

If answer is not a valid letter choice:

```text
"Question [X] has an invalid answer '[answer]'. 
Please use only the letter choices provided in the question."
```

#### Ambiguous Answers

If user provides explanation instead of letter:

```text
"For Question [X], please provide the letter choice that best matches your answer. 
If none match, choose 'Other' and add your description after the [Answer]: tag."
```

### Contradiction and Ambiguity Detection

**MANDATORY**: After reading user responses, you MUST check for contradictions and ambiguities.

#### Detecting Contradictions

Look for logically inconsistent answers:

- Scope mismatch: "Bug fix" but "Entire codebase affected"
- Risk mismatch: "Low risk" but "Breaking changes"
- Timeline mismatch: "Quick fix" but "Multiple subsystems"
- Impact mismatch: "Single component" but "Significant architecture changes"

#### Detecting Ambiguities

Look for unclear or borderline responses:

- Answers that could fit multiple classifications
- Responses that lack specificity
- Conflicting indicators across multiple questions
- Vague answers: "depends", "maybe", "not sure", "mix of", "somewhere between"

#### Creating Clarification Questions

If contradictions or ambiguities detected:

1. **Create clarification file**: the clarification file named in the stage's rule file (see Where Questions Go)
2. **Explain the issue**: one `## Contradiction [N]: [description]` or `## Ambiguity [N]: [description]`
   section per issue, stating what was detected
3. **Reference original questions**: in that section, name the questions involved and the answers
   given (for example `Q2:A` of `application-design-plan.md`)
4. **Ask targeted questions**: one or more `### Clarification Question [N]` inside the section, in the
   multiple choice format above, with "Other" as the last option

Number the Contradiction and Ambiguity sections separately (Contradiction 1, 2, ...; Ambiguity 1, 2,
...). Number the clarification questions through the whole file (1, 2, 3, ...), across sections.

**Example**:

```markdown
# [Stage Name] Clarification Questions

I detected contradictions in your responses that need clarification:

## Contradiction 1: [Brief Description]
You indicated "[Answer A]" (Q[X]:[Letter]) but also "[Answer B]" (Q[Y]:[Letter]).
These responses are contradictory because [explanation].

### Clarification Question 1
[Specific question to resolve contradiction]

A) [Option that resolves toward first answer]

B) [Option that resolves toward second answer]

C) [Option that provides middle ground]

D) Other (please describe after [Answer]: tag below)

[Answer]: 

## Ambiguity 1: [Brief Description]
Your response to Q[X] ("[Answer]") is ambiguous because [explanation].

### Clarification Question 2
[Specific question to clarify ambiguity]

A) [Clear option 1]

B) [Clear option 2]

C) [Clear option 3]

D) Other (please describe after [Answer]: tag below)

[Answer]: 
```

#### Workflow for Clarifications

1. **Detect**: Analyze all responses for contradictions/ambiguities
2. **Create**: Generate clarification question file if issues found
3. **Inform**: Tell user about the issues and clarification file
4. **Wait**: Do not proceed until user provides clarifications
5. **Re-validate**: After clarifications, check again for consistency
6. **Next round**: If the clarification answers raise new issues, append new Contradiction or Ambiguity
   sections to the same clarification file, continuing the numbering; keep the answered ones
7. **Proceed**: Only move forward when all contradictions are resolved

#### Example User Message

```text
"I detected 2 contradictions in your responses:

1. Bug fix scope vs. codebase impact (Q1 vs Q2)
2. Low risk vs. breaking changes (Q7 vs Q4)

I've created requirement-clarification-questions.md with 2 questions to resolve these.
Please answer these clarifying questions before I can proceed with the requirements."
```

### Best Practices

1. **Be Specific**: Questions should be clear and unambiguous
2. **Be Comprehensive**: Cover all necessary information
3. **Be Concise**: Keep questions focused on one topic
4. **Be Practical**: Options should be realistic and actionable
5. **Be Consistent**: Use same format throughout all question files

### Phase-Specific Examples

#### Example with 2 meaningful options

```markdown
## Question 1
Is this a new project or existing codebase?

A) New project (greenfield)

B) Existing codebase (brownfield)

C) Other (please describe after [Answer]: tag below)

[Answer]: 
```

#### Example with 3 meaningful options

```markdown
## Question 2
What is the deployment target?

A) Cloud (AWS, Azure, GCP)

B) On-premises servers

C) Hybrid (both cloud and on-premises)

D) Other (please describe after [Answer]: tag below)

[Answer]: 
```

#### Example with 4 meaningful options

```markdown
## Question 3
What architectural pattern should be used?

A) Monolithic architecture

B) Microservices architecture

C) Serverless architecture

D) Event-driven architecture

E) Other (please describe after [Answer]: tag below)

[Answer]: 
```

## Summary

**Remember**:

- ✅ Always create question files
- ✅ Always use multiple choice format
- ✅ **Always include "Other" as the LAST option (MANDATORY)**
- ✅ Question headings one level below their section, whole numbers, one `[Answer]:` line each
- ✅ Only include meaningful options - don't make up options to fill slots
- ✅ Always use [Answer]: tags
- ✅ Always wait for user completion
- ✅ Always validate responses for contradictions
- ✅ Always create clarification files if needed, separate from the question file or plan
- ✅ Always resolve contradictions before proceeding
- ❌ Never ask questions in chat
- ❌ Never make up options just to have A, B, C, D
- ❌ Never proceed without answers
- ❌ Never proceed with unresolved contradictions
- ❌ Never make assumptions about ambiguous responses
