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
