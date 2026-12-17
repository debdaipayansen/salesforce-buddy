# The Salesforce security model

## Layers of access
Salesforce controls access in layers. Object-level access says whether a user can read, create, edit or delete records of an object at all. Field-level security says which fields on that object the user can see or edit. Record-level access (sharing) says which individual records the user can see. A user needs all three layers to see a field value on a record.

## Profiles
Every user has exactly one profile. The profile sets the baseline: object permissions, field-level security, page layout assignments, login hours and IP ranges. Salesforce recommends keeping profiles minimal and granting extra access with permission sets.

## Permission sets and permission set groups
A permission set adds permissions to a user on top of their profile. A user can have many permission sets. A permission set group bundles several permission sets so they can be assigned together, for example all permissions for a claims agent. Permission sets only add access; a muting permission set inside a group can remove specific permissions from that group.

## Field-level security and missing fields
If a tester cannot see a field that should be on a page, the usual causes are: the field is not on the page layout assigned to the user's profile and record type, or field-level security hides the field for the user's profile and permission sets. Check field-level security first through the field's Set Field-Level Security button, then check the page layout.

## Organisation-wide defaults and roles
Organisation-wide defaults (OWD) set the most restrictive record access for each object, for example Private, Public Read Only or Public Read/Write. The role hierarchy then opens access upwards: a manager can see records owned by people below them in the hierarchy. Roles control record visibility, while profiles control what a user can do.

## Sharing rules
Sharing rules open record access beyond the role hierarchy. Owner-based sharing rules share records owned by a group of users with another group. Criteria-based sharing rules share records that match field values, for example all Cases where Region equals West. Sharing rules can only grant more access, never less than the organisation-wide default.

## Testing access with login as another user
The best way to test what a user can see is to log in as that user. An administrator can enable Administrators Can Log in as Any User in Login Access Policies; the Login button then appears next to each user in Setup. Actions done while logged in as another user are recorded in the Setup Audit Trail.
