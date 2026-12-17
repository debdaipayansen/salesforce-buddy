# Service Cloud basics

## Cases
In Service Cloud a customer's question or problem is recorded as a Case. Cases have a status, a priority, an origin (such as Phone, Email, Web or Portal) and an owner, which can be a user or a queue. Many projects reuse the Case object for different processes by using record types.

## Queues
A queue is a list of records waiting to be worked on, owned by the queue instead of a person. Members of the queue can take ownership of records from it. Queues can be used for cases, leads and custom objects, and each queue has its own list view.

## Case assignment rules
A case assignment rule decides who owns a new case. Only one case assignment rule can be active at a time, but it can have many rule entries. Entries are checked in order and the first entry whose criteria match decides the owner, so the order of entries matters when testing.

## Escalation rules
Escalation rules reassign or notify people about cases that are not resolved within a set time. Only one escalation rule can be active at a time. Business hours can be applied so that time outside working hours does not count.

## Entitlements and milestones
Entitlements define the level of support a customer is owed, and milestones are the required steps with time limits, such as First Response within 4 hours. Milestones show on the case with a timer and can trigger warning and violation actions.

## Omni-Channel routing
Omni-Channel routes work items from queues to agents who are online, based on each agent's capacity and, with skills-based routing, their skills. Agents set their presence status in the Omni-Channel utility to receive work.
