# Helios environment guide

## Environment overview
Project Helios is the Service Cloud rollout for the Acme Insurance claims team. It uses four orgs: HELIOS-DEV (Developer Pro sandbox, one per developer pair), HELIOS-QA (Partial Copy sandbox for system and integration testing), HELIOS-UAT (Full sandbox for user acceptance testing and final regression) and Production. All sample data in this guide is fictional and was written for the Salesforce Buddy study.

## HELIOS-QA
HELIOS-QA is where the QA team runs system tests, integration tests with the policy administration system (PAS) stub, and the sprint regression suite. It is refreshed from production every second Monday, the first day of each sprint, using the Helios-Claims sandbox template. After each refresh the QA lead runs the test data seeding script described in the test data guide.

## HELIOS-UAT
HELIOS-UAT is a Full sandbox used by business users for user acceptance testing and by QA for the final release regression. It is refreshed once a month, on the Saturday after a production release. Do not create bulk test data in HELIOS-UAT without the UAT coordinator's agreement, because business testers share it.

## Getting access
New joiners request sandbox access by raising a Jira ticket of type Access Request in the HELOPS project, naming the sandboxes and the profile needed. The QA lead approves requests for HELIOS-DEV and HELIOS-QA. Access to HELIOS-UAT needs approval from the UAT coordinator. Production access for QA is read-only and needs the Delivery Manager's approval. Requests are normally done within two working days.

## Login addresses
Sandboxes are reached at https://acme--helios<name>.sandbox.my.salesforce.com, for example acme--heliosqa for HELIOS-QA. Your sandbox username is your production username plus the sandbox suffix, for example priya.sharma@acme.com.heliosqa. Use the sandbox login page, not login.salesforce.com.

## Integration endpoints
HELIOS-DEV and HELIOS-QA call a stub of the policy administration system (PAS) that returns canned policies for policy numbers starting with TST-. HELIOS-UAT calls the PAS test instance with masked real policies. Never point a sandbox at the production PAS; the named credential PAS_Endpoint controls this and only the release manager may change it.
