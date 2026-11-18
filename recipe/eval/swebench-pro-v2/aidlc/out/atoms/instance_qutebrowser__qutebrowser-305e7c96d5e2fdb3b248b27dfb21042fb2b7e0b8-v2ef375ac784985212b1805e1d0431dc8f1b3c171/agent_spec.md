# Title
`:tab-focus` offers no completion for the tabs of the current window

## Description
The `:tab-focus` command switches to a tab by index or by one of the keywords `last`, `stack-next` and `stack-prev`. The command has no completion, so in a window with many tabs there is no list of the valid targets and no indication of what each keyword does, and the target has to be typed from memory.

Completion models already exist for `:buffer` and `:other_buffer`, but they list the tabs of every open window, so neither of them fits a command that acts on the current window only.

## Requirements
- A completion model must be provided for selecting valid `:tab-focus` targets, including open tabs from the current window and the special keywords `last`, `stack-next`, and `stack-prev`.

- Tab completion entries returned by the new completion model must include only tabs from the current window context (`info.win_id`); tabs from other windows must not appear in the model.

- Each keyword entry must use these exact description labels: `Focus the last-focused tab` for `last`, `Go forward through a stack of focused tabs` for `stack-next`, and `Go backward through a stack of focused tabs` for `stack-prev`.

- For each keyword row, the completion model must present only two populated columns, the keyword and its description, and the third column must read as `None` rather than as an empty string.

- For each keyword row, the completion model must present only two populated columns (the keyword and the description); the third column must read as `None`, not as an empty string. Supplying an explicit third value, even `None`, to `ListCategory` will cause it to appear as `''` instead, so each keyword entry must be a two-element data item.
