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
