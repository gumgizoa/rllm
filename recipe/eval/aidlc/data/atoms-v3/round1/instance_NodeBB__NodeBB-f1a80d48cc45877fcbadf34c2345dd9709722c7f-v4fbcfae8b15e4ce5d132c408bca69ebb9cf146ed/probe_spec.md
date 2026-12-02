## Title: Privileges do not declare their kind, so nothing that exposes them can tell one kind from the next

### Description
Privileges do not declare what kind of privilege they are. Nothing in the privilege data says which category finding a category or moderating belongs to, so the responses that expose privilege data carry no such category information and neither do the cells rendered for each privilege. A plugin that registers an extra privilege through the initialization hook has no way to declare a category for it.

## Requirements

- Responses that expose privilege data, including the category-specific, global and control panel privilege payloads, must expose each privilege's display string and its category.
