# Helios test strategy

## Test levels
Helios uses four test levels. Developers own Apex unit tests and flow debug runs in HELIOS-DEV. QA owns system testing of each story in HELIOS-QA. QA also owns integration testing with the PAS stub and the document generation service in HELIOS-QA. Business users own user acceptance testing in HELIOS-UAT, supported by QA.

## Entry and exit criteria for system testing
A story enters system testing when it is deployed to HELIOS-QA, its acceptance criteria are final in Jira, and its test cases are linked in Xray. A story exits system testing when every linked test case has passed or has an accepted defect, and no open defect of severity S1 or S2 remains against it.

## Regression testing
The sprint regression suite runs in HELIOS-QA on the Tuesday of the second sprint week, before the code freeze. The release regression suite runs in HELIOS-UAT after the release candidate is deployed there, and must reach a 98% pass rate with no S1 or S2 defects open before the release can be approved. The automated part of both suites runs nightly; the manual part is split between QA engineers in the regression planning meeting.

## Test case design
Every acceptance criterion needs at least one positive and one negative test case. Test cases are written in Xray using the Given, When, Then format and linked to the story with the Tests link. Test cases for record-triggered automation must include a bulk case with 200 records loaded through Data Loader.

## Profiles to test with
Helios has four main personas: Claims Agent, Claims Supervisor, Fraud Analyst and Read Only Auditor. Every story that changes a page, a field or record access must be tested with each affected persona by logging in as a test user of that persona. Test users are named qa.agent1, qa.supervisor1, qa.fraud1 and qa.auditor1 in every sandbox.

## Non-functional testing
Page load time for the Claim record page must stay under 3 seconds at the 90th percentile in HELIOS-UAT. Accessibility checks against WCAG 2.1 AA are done for every new screen flow. Performance and accessibility results are attached to the release ticket.
