# Title: Allow setting room join rule to "knock"


## Description
Room Settings offers no way to set a room's join rule to knock ("Ask to join"): the join rule options only cover public, invite-only and restricted rooms. The restricted option already handles a room whose version does not support it by prompting for a room upgrade first, but a room whose version does not support knock has no equivalent path from the join rule settings, so users cannot let people request access to a room without making it public or inviting them directly.

## Requirements
- When "Ask to join" is selected on a room version that does not support knock, the room upgrade dialog must open instead of the join rule changing.

- When the restricted option is selected on a room version that does not support it, the same upgrade flow must run.

- Selecting either Knock or Restricted on a room version that does not support the chosen rule should open the room-upgrade dialog flow rather than changing the rule immediately, allowing the user to proceed with an upgrade before the rule can be applied.

- The upgrade workflow should be invoked through a single shared helper (rather than separate ad-hoc dialog creation per rule) so that the same path handles both the Knock and Restricted upgrade flows consistently.
