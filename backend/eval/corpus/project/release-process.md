# Helios release process

## Sprint and release cadence
Helios works in two-week sprints that start on a Monday. Production releases happen every second Tuesday evening, after the end of a sprint, in a deployment window from 19:00 to 22:00 IST. Each release is tracked by a Jira ticket of type Release in the HELOPS project.

## Code freeze
Code freeze is at 18:00 IST on the Wednesday of the second sprint week. After code freeze, only fixes for defects found in release regression may be deployed to HELIOS-UAT, and each one needs the release manager's agreement in the release ticket.

## Release approval
The Change Advisory Board (CAB) meets every Monday at 15:00 IST. A release can be approved only when the release regression in HELIOS-UAT has passed (98% pass rate, no open S1 or S2 defects), UAT sign-off is recorded by the business product owner, and the deployment has been validated against production. The release manager presents the release; the Delivery Manager gives the final approval.

## Deployment method
Helios keeps all metadata in the helios-salesforce Git repository and deploys with the Salesforce CLI through the CI pipeline. Each release is validated against production on the Monday before release day and released with a quick deploy in the window, so no tests run during the window itself. Change sets are not used on Helios.

## Hotfixes
A hotfix is an urgent fix for an S1 production defect that cannot wait for the next release. It needs a Jira ticket of type Hotfix, a fix tested in HELIOS-UAT by QA with a targeted regression of the affected area, and approval from the Delivery Manager. The CAB is informed afterwards. Hotfixes are deployed outside business hours unless the Delivery Manager decides otherwise.

## Post-release checks
After every deployment QA runs a smoke test in production with the read-only QA account: open a Claim, check the Claim record page loads, and run the Helios Daily Claims report. The release manager then updates the release ticket and posts a summary in the #helios-releases channel.
