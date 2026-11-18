## Title: Privileges do not declare their type, so nothing that exposes them can tell one kind from another

### Description
Privileges do not declare what kind of privilege they are. Nothing in the privilege data says that finding a category is a viewing privilege or that moderating is a moderation one, so the responses that expose privilege data carry no type information and neither do the cells rendered for each privilege. A plugin that registers an extra privilege through the initialization hook has no way to declare a category for it.

## Requirements

- Each privilege cell rendered by the template helper must include a `data-type` attribute whose value is the type looked up for that privilege from the supplied types map, placed after the existing `data-privilege` (privilege name) and `data-value` (privilege boolean state) attributes.
- Every privilege defined in the internal category and global privilege mappings must declare a `type` that is one of `viewing`, `posting`, `moderation` or `other`.
- In the category mapping, the find/access-category/access-topics privileges must be `viewing`; the view-deleted, purge and moderate privileges must be `moderation`; and the remaining topic/post creation, reply, schedule, tag, edit, history, delete and vote privileges must be `posting`.
- In the global mapping, the content/user/tag/group search-and-view and local-login privileges must be `viewing`; the chat, upload, signature, invite and group-creation privileges must be `posting`; and the ban, mute and view-users-info privileges must be `moderation`.
- Every privilege in the internal admin mapping must instead carry the type `admin`, since the viewing/posting/moderation/other categories do not apply to admin privileges.
- The category and global privilege modules must each expose a `getType` method that takes a privilege name and returns its type category string.
- Responses that expose privilege data, including the category-specific, global and admin privilege payloads, must include a `labelData` array, each entry carrying a `label` field with the display string associated with the privilege and a `type` field with its type category.
- In those responses, each individual member entry of the `users` list and each individual member entry of the `groups` list must carry its own `types` object next to the `privileges` map that entry already carries.

## New Interfaces

- Path: `src/privileges/categories.js`
- Name: `getType`
- Type: function
- Input: `privilege: string`
- Output: `string`
- Description: Returns the type category recorded for the given category privilege name, or an empty string when that privilege is not present in the category privilege mapping.

- Path: `src/privileges/global.js`
- Name: `getType`
- Type: function
- Input: `privilege: string`
- Output: `string`
- Description: Returns the type category recorded for the given global privilege name, or an empty string when that privilege is not present in the global privilege mapping.
