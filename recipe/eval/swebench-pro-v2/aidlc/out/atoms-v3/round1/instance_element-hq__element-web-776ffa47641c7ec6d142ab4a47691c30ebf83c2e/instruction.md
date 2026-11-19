You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Missing Kebab context menu for current session in Device Manager


## Description
The current session section of the device manager offers no dedicated context menu for session-specific actions. Signing out of the current session, or signing out of every other session at once, is not reachable from that section, so a user managing sessions from that section has no entry point for either action there.

## Requirements
- The current session header must include a kebab trigger that opens a context menu of session actions.

- The kebab trigger must expose `role="button"` and `tabindex="0"` whether it is enabled or disabled.

- The current session header must include a kebab trigger that opens a context menu for session actions.

- The trigger wrapper must expose `role="button"` and `tabindex="0"` regardless of the disabled state.

## New Interfaces
- Path: `src/components/views/context_menus/KebabContextMenu.tsx`

- Name: `KebabContextMenu.tsx`

- Type: file

- Input: NA

- Output: NA

- Description: Module that exports the `KebabContextMenu` component.

- Path: `src/components/views/context_menus/KebabContextMenu.tsx`

- Name: `KebabContextMenu`

- Type: function

- Input: `props (options: React.ReactNode[], title: string, ...AccessibleButton props)`

- Output: `JSX.Element`

- Description: Renders a kebab icon button that, when clicked, opens a context menu displaying the provided options.

- Input: N/A

- Output: N/A
</change_description>

<questions>
[F1] How should the kebab trigger behave while the device list is still loading? Specifically, what interactive state should it be in, and should it be rendered at all during that time?

[F2] How should the kebab trigger behave when there is no current device available? Specifically, what interactive state should it be in, and should it be rendered at all in that case?

[D1] When the kebab trigger is disabled, what exact attributes (names and values) and what exact class string must the trigger wrapper element carry? Which of its other attributes must remain present?

[D2] When the kebab trigger is enabled, what exact class string must the trigger wrapper have? Which accessibility-related attributes must be absent from the wrapper in that state?

[D4] Apart from role and tabindex, what other static ARIA attribute must the kebab trigger always carry, and with what exact value?

[F3] Which attribute on the kebab trigger must reflect whether its context menu is currently open, and what exact value must it have in each state?

[F4] What must happen to the context menu, and to the trigger's open-state indication, after the user selects any action from the menu?

[R2] Which action must the context menu always offer for the current session? What is its exact label, and what must happen when the user activates it?

[R3] Which other action, with what exact label, may the context menu offer, and under what condition should it be shown or hidden?

[R4] What exactly must happen when the user activates the action for signing out of every other session at once, and in which file should that handling be implemented?

[F5] When signing out of all other sessions at once, exactly which identifiers must be passed to the bulk sign-out operation, and in what order?

[D5] How must each context-menu item expose its accessible name: via which attribute, and with what exact value for each item? Which existing file and menu-item component/prop should be used to provide this?

[D6] In which file is the current session section with the kebab trigger rendered? What test-id attribute (exact name and value) must be set for the kebab trigger, and on which exact element must it be placed?

[D7] In KebabContextMenu.tsx, how must the trigger's icon element be rendered? Specify its tag, its position relative to the trigger wrapper, and its exact class(es).

[D8] What exact class name and what test-id attribute (name and value) must the current-session section wrapper element render with?

[D9] What exact DOM structure must the current-session header render? Specify its elements, their class names, and the heading text, and say where exactly the kebab trigger is placed relative to the heading.

[F6] What level of fidelity is required between the rendered DOM of the current-session header/kebab trigger and the specified shapes? Which aspects of the DOM output must match, and how are deviations treated?
</questions>

How to work:
- Investigate the repository: read the code around the change, existing similar features, naming and
  error conventions, configuration and registration patterns, documentation and existing tests. You may
  run read-only commands (search, list, print, git log, language tooling that does not write files).
- Do NOT implement the change and do NOT create, modify or delete any file in the repository. Scratch
  files may go only under /tmp/atom_probe/.
- There is no network access and the tests that will grade the change are not available.
- Answer from what the repository and the description show, as an engineer new to this project would.
  Do not rely on any memory you may have of this project's later versions or of this particular change
  (for example how the upstream project eventually implemented it). If an answer comes from such memory
  rather than from evidence in the repository, give it but set its basis to "recall".
- For every question give your best concrete answer, the exact form you would implement (exact names,
  signatures, file paths, messages, values, rules), even when you are not sure. Then say what it is based
  on and how confident you are.

When you are done, write /tmp/atom_probe/answers.json with the file editor tool, in exactly this
structure. Check that the file exists and parses as JSON (in a separate step), and only then finish:

{
  "answers": [
    {
      "question_id": "<id of the question>",
      "answer": "<your concrete answer>",
      "basis": "existing_code | visible_spec | convention | language_default | guess | recall",
      "evidence": "<files, lines or reasoning that support the answer>",
      "confidence": <number from 0 to 1>
    }
  ]
}

Give one entry for every question id: F1, F2, D1, D2, D4, F3, F4, R2, R3, R4, F5, D5, D6, D7, D8, D9, F6.
