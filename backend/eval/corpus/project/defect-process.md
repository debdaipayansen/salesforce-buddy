# Helios defect process

## Logging a defect
Log every defect in Jira in the HEL project with issue type Bug. Fill in: summary, the environment (HELIOS-QA, HELIOS-UAT or Production), the persona used, steps to reproduce, expected result, actual result, severity, and the linked story or test case. Attach a screenshot or screen recording and, for errors, the debug log or the flow error email.

## Severity levels
S1 Critical: a core claims process is blocked for all users with no workaround, or data is lost or exposed. S2 Major: a core process is blocked for some users, or a workaround exists but is hard. S3 Minor: a non-core feature is wrong or a workaround is easy. S4 Cosmetic: layout, text or styling issues with no functional impact.

## Triage
Defects are triaged every working day at 11:30 IST by the QA lead, the tech lead and the product owner. Triage confirms the severity, sets the priority and assigns a developer. New S1 defects are raised immediately in the #helios-defects channel and do not wait for triage.

## Resolution targets
S1 defects should be fixed within 1 working day, S2 within 3 working days, S3 within the current or next sprint, and S4 when capacity allows. The QA engineer who raised the defect retests it in the environment where it was found and closes it, or reopens it with a comment.

## Defect workflow statuses
A Bug moves through Open, In Triage, In Progress, Ready for Retest, and Closed. Reopened bugs go back to In Progress. A bug can be set to Won't Fix only by the product owner, with a reason in the comments.
