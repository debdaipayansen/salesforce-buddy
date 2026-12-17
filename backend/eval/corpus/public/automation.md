# Automation: validation rules, Flows and approvals

## Validation rules
A validation rule blocks a record from being saved when its formula evaluates to true, and shows an error message. For example, the formula ISBLANK(Policy_Number__c) && ISPICKVAL(Type, "Claim") stops a Claim case from being saved without a policy number. To test a validation rule, try a save that should fail, check the error text and where it appears (on the field or at the top of the page), then try a save that should pass. Validation rules also run for records created by Data Loader and integrations.

## Flow types
Flow Builder is the main declarative automation tool. A record-triggered flow runs when a record is created, updated or deleted. A screen flow shows screens to a user, such as a guided form. A schedule-triggered flow runs at a set time for a batch of records. An autolaunched flow has no screens and is started by another process, Apex or an API call. Workflow Rules and Process Builder are retired tools; new automation is built in Flow.

## Before-save and after-save flows
A record-triggered flow can run before the record is saved (fast field updates on the same record) or after it is saved (actions on other records, emails, and anything that needs the record ID). When a test shows a field value that changes unexpectedly, check both before-save and after-save flows on the object.

## Debugging a flow
Flow Builder has a Debug button that runs the flow with test inputs and shows each element's path and values. For record-triggered flows, debug logs with the Workflow category set to FINER show flow interviews. When a flow fails in use, Salesforce emails the flow error details to the admin or flow creator, including the element that failed.

## Approval processes
An approval process routes a record to one or more approvers, locks the record while it is pending, and runs actions when it is approved or rejected. To test an approval process, submit a record that meets the entry criteria, log in as the approver to approve or reject it, and check the field updates, record lock and email alerts for each outcome. Also test a record that does not meet the entry criteria: it should not be submittable.

## Order of execution
When a record is saved, Salesforce runs things in a fixed order: before-save flows, before triggers, system and custom validation rules, duplicate rules, the save itself, after triggers, assignment rules, auto-response rules, after-save flows, and finally the commit. Knowing this order explains many test results, for example why a validation rule sees a value set by a before-save flow.
