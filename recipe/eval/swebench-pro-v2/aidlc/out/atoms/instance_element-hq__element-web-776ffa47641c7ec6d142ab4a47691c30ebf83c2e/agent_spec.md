# Title: Missing Kebab context menu for current session in Device Manager


## Description
The current session section of the device manager offers no dedicated context menu for session-specific actions. Signing out of the current session, or signing out of every other session at once, is not reachable from that section, so a user managing sessions from that section has no entry point for either action there.

## Requirements
- The current session header must include a kebab trigger that opens a context menu of session actions, placed inside that header as a sibling element that follows the header's title text.

- The kebab trigger must be disabled while the device list is loading, and it must remain rendered in that state.

- The kebab trigger must be disabled when there is no current device, and it must remain rendered in that state.

- The kebab trigger must expose `role="button"` and `tabindex="0"` whether it is enabled or disabled.

- The kebab trigger must carry `aria-haspopup="true"`.

- The context menu must offer an action for signing out of all other sessions only when at least one session other than the current one exists.

- The `data-testid="current-session-menu"` attribute must be set on the kebab trigger wrapper element, not on the inner icon `<div>`.

- The "Current session" header must include a kebab trigger that opens a context menu for session actions.

- The kebab trigger must be disabled while devices are loading or when no current device exists, and must remain visible in both states.

- The kebab trigger must carry `aria-haspopup="true"`.

- An item for signing out of all other sessions must be present only when at least one other session exists.

- In `CurrentDeviceSection.tsx`, the kebab trigger must carry `data-testid="current-session-menu"`.

- The current-session section wrapper must render with the class `mx_SettingsSubsection` and carry `data-testid="current-session-section"`.

- In `KebabContextMenu.tsx`, the trigger must expose `aria-haspopup="true"`.

- The trigger wrapper must expose `role="button"` and `tabindex="0"` regardless of the disabled state.

- The current-session header must render as a `<div class="mx_SettingsSubsectionHeading">` containing an `<h3 class="mx_Heading_h3 mx_SettingsSubsectionHeading_heading">` with the text `Current session`, followed by the kebab trigger as a direct sibling of the `<h3>`.

- The rendered DOM output for the current-session header and its kebab trigger including tag names, class names, attribute names, attribute values, and child element ordering  must match the shapes specified in the preceding bullets exactly. A semantically equivalent but structurally different DOM (different wrapper elements, missing or reordered attributes, alternate class names, or a different parent/child arrangement) does not satisfy this requirement.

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
