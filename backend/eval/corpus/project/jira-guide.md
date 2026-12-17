# Using Jira and Xray on Helios

## Projects
Helios uses two Jira projects. HEL holds stories, bugs, tasks and Xray test cases for the product. HELOPS holds operational tickets: Access Request, Release and Hotfix tickets.

## Story workflow
A story moves through To Do, In Progress, In Review, Ready for QA, In QA, Done. QA moves a story to In QA when testing starts and to Done when it meets the exit criteria. A story found to have open S1 or S2 defects goes back to In Progress.

## Linking tests to stories
Xray test cases are linked to stories with the Tests link type, which shows them in the story's Test Coverage panel. A story's coverage shows as OK only when every linked test passed in the latest test execution.

## Useful JQL searches
To list stories ready for QA in the current sprint: project = HEL AND status = "Ready for QA" AND sprint in openSprints(). To list your open bugs: project = HEL AND issuetype = Bug AND reporter = currentUser() AND status != Closed. To list flaky tests: project = HEL AND labels = flaky-test.

## Labels in use
Labels used on Helios include uat-defect for defects found in UAT, flaky-test for unstable automated tests, regression for bugs found by regression runs, and portal for issues in the customer portal.
