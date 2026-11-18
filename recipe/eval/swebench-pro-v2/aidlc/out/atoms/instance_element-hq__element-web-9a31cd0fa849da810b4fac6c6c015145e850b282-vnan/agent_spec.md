# Title: Allow setting room join rule to "knock"


## Description
Room Settings offers no way to set a room's join rule to knock ("Ask to join"): the join rule options only cover public, invite-only and restricted rooms. The restricted option already handles a room whose version does not support it by prompting for a room upgrade first, but a room whose version does not support knock has no equivalent path from the join rule settings, so users cannot let people request access to a room without making it public or inviting them directly.

## Requirements
- When "Ask to join" is selected on a room version that does not support knock, the room upgrade dialog must open instead of the join rule changing, and confirming the upgrade must upgrade the room to the preferred room version for knock rooms.

- While a knock upgrade runs, the upgrade dialog must report progress the same way the existing restricted upgrade does, showing "Upgrading room" while the room is being upgraded and "Loading new room" until the upgraded room is available.

- The existing restricted ("Space members") option must keep its current behaviour on a room version that does not support it: hidden while room upgrades are not prompted, and offered with an upgrade indicator nested inside its label when they are.

- When the restricted option is selected on a room version that does not support it, the same upgrade flow must run, upgrading the room to `PreferredRoomVersions.RestrictedRooms`.

- Restricted should continue to follow the existing capability check against PreferredRoomVersions.RestrictedRooms; when the room version does not support Restricted and room upgrades are not prompted, the Restricted (“Space members”) option should not be shown, and when they are prompted it should be shown with an upgrade pill rendered nested inside its “Space members” label.

- Selecting either Knock or Restricted on a room version that does not support the chosen rule should open the room-upgrade dialog flow rather than changing the rule immediately, allowing the user to proceed with an upgrade before the rule can be applied.

- The upgrade workflow should be invoked through a single shared helper (rather than separate ad-hoc dialog creation per rule) so that the same path handles both the Knock and Restricted upgrade flows consistently.

- When the user confirms the upgrade in the dialog, the room should be upgraded by calling the client's upgradeRoom with the room id and the preferred room version for the chosen rule (the preferred knock room version for Knock, PreferredRoomVersions.RestrictedRooms for Restricted).

- While the upgrade is in progress, the dialog should display an “Upgrading room” progress message to give the user feedback.
