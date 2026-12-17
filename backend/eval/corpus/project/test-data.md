# Helios test data guide

## Naming conventions
All test records created by QA start with the prefix QA_ in their name field, for example QA_Account_Motor_01. Test policy numbers start with TST-, which the PAS stub recognises. This lets anyone find and clean up test data with a simple list view or SOQL filter.

## Seeding script
After each HELIOS-QA refresh the QA lead runs the seeding script from the helios-test-data repository. It loads 50 accounts, 120 policies, 300 claims across every claim status and the four persona test users through Data Loader command-line jobs. The script takes about 20 minutes and posts a summary in #helios-qa.

## Personal data
Never copy real customer data into test cases, Jira tickets, screenshots or Slack. HELIOS-UAT holds masked production data; if you see unmasked personal data in any sandbox, raise an S1 defect immediately and tell the QA lead.

## Cleaning up
Delete the test records you created for one-off checks at the end of each sprint. Shared seeded records must not be deleted or edited without telling #helios-qa, because the automated regression suite depends on them.

## Bulk data
For bulk tests use the 200-record CSV templates in the helios-test-data repository and load them with Data Loader into HELIOS-QA only. Bulk loads into HELIOS-UAT need the UAT coordinator's agreement.
