You are going to implement the change described below in the repository in your current working
directory. The description does not settle every detail. Before anything is implemented, find out what
the implementation should do for each question listed after it.

<change_description>
# Title: Missing Kebab context menu for current session in Device Manager


## Description
The current session section of the device manager offers no dedicated context menu for session-specific actions. Signing out of the current session, or signing out of every other session at once, is not reachable from that section, so a user managing sessions from that section has no entry point for either action there.

## Requirements
- The current session header must include a kebab trigger that opens a context menu of session actions, placed inside that header as a sibling element that follows the header's title text.

- The kebab trigger must be disabled while the device list is loading, and it must remain rendered in that state.

- The kebab trigger must be disabled when there is no current device, and it must remain rendered in that state.

- While the kebab trigger is disabled it must carry `aria-disabled="true"` and the `disabled` attribute with an empty value, and its class must consist of the base accessible-button class followed by its disabled modifier class.

- The kebab trigger must expose `role="button"` and `tabindex="0"` whether it is enabled or disabled.

- The kebab trigger must carry `aria-haspopup="true"`.

- The kebab trigger must carry `aria-expanded="false"` while its context menu is closed and `aria-expanded="true"` while that menu is open.

- Selecting any action from the context menu must close the menu and return the kebab trigger to `aria-expanded="false"`.

- Activating the action to sign out all other sessions must sign out every session except the current one, passing the identifiers of only the non-current sessions to the bulk sign-out, in the order those sessions appear in the device list.

- The kebab trigger's icon must be its first child element, must be a `<div>`, and must carry `mx_KebabContextMenu_icon` as its only class.

- The "Current session" header must include a kebab trigger that opens a context menu for session actions.

- The kebab trigger must be disabled while devices are loading or when no current device exists, must remain visible in both states, and must expose the disabled state via `aria-disabled`.

- The kebab trigger must carry `aria-haspopup="true"` and a dynamic `aria-expanded` value: `"false"` while the menu is closed and `"true"` while it is open. Selecting a menu action must close the menu and restore `aria-expanded="false"`.

- Activating the action to sign out all other sessions must sign out all sessions except the current one.

- The current-session section wrapper must render with the class `mx_SettingsSubsection` and carry `data-testid="current-session-section"`.

- In `KebabContextMenu.tsx`, the trigger's icon element must render with the CSS class `mx_KebabContextMenu_icon`, and the trigger must expose `aria-haspopup="true"`, a dynamic `aria-expanded`, and `aria-disabled` when disabled.

- In `SessionManagerTab.tsx`, activating the action to sign out all other sessions must sign out every session except the current one, passing only non-current device IDs to the bulk sign-out.

- The `mx_KebabContextMenu_icon` class must appear on a direct child `<div>` of the trigger wrapper. The trigger wrapper must expose `role="button"` and `tabindex="0"` regardless of the disabled state.

- When the kebab trigger is disabled, the wrapper's class must consist of the base accessible-button class followed by its disabled modifier class, the wrapper must carry `disabled=""` and `aria-disabled="true"`, and `tabindex="0"` and `role="button"` must remain present.

- The current-session header must render as a `<div class="mx_SettingsSubsectionHeading">` containing an `<h3 class="mx_Heading_h3 mx_SettingsSubsectionHeading_heading">` with the text `Current session`, followed by the kebab trigger as a direct sibling of the `<h3>`.

- The rendered DOM output for the current-session header and its kebab trigger including tag names, class names, attribute names, attribute values, and child element ordering  must match the shapes specified in the preceding bullets exactly. A semantically equivalent but structurally different DOM (different wrapper elements, missing or reordered attributes, alternate class names, or a different parent/child arrangement) does not satisfy this requirement.

- The non-current device IDs passed to the bulk sign-out must be in the order the devices appear in the device list.

- The icon `<div>` must be the first child of the trigger wrapper and `mx_KebabContextMenu_icon` must be its only class.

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
[D2] When the kebab trigger is enabled, what exact class string must the trigger wrapper have? Which accessibility-related attributes must be absent from the wrapper in that state?

[R2] Which action must the context menu always offer for the current session? What is its exact label, and what must happen when the user activates it?

[R3] Which other action, with what exact label, may the context menu offer, and under what condition should it be shown or hidden?

[D5] How must each context-menu item expose its accessible name: via which attribute, and with what exact value for each item? Which existing file and menu-item component/prop should be used to provide this?

[D6] In which file is the current session section with the kebab trigger rendered? What test-id attribute (exact name and value) must be set for the kebab trigger, and on which exact element must it be placed?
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

Give one entry for every question id: D2, R2, R3, D5, D6.
