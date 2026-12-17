# Helios user acceptance testing guide

## Purpose of UAT
User acceptance testing (UAT) checks that a release works for the claims business before it goes live. It is done by business testers from the claims team, not by QA, in HELIOS-UAT. QA supports UAT by preparing test data, answering questions and triaging the defects business testers raise.

## UAT timeline
UAT runs on the Thursday and Friday of the second sprint week, after code freeze, once the release candidate has been deployed to HELIOS-UAT on the Wednesday evening. The UAT coordinator publishes the UAT scope and the list of business testers in the release ticket by the Tuesday before UAT starts.

## UAT scripts
Business testers follow UAT scripts written by the business analyst and reviewed by QA. UAT scripts describe end-to-end business scenarios, such as a Motor claim from FNOL to payment, rather than single acceptance criteria. Scripts are stored in Confluence under Helios UAT, one page per release.

## Raising UAT defects
Business testers raise defects in the HEL project with the label uat-defect, and the QA engineer on UAT duty reproduces each one within half a working day. Defects that QA cannot reproduce are discussed with the tester in the daily UAT check-in at 14:00 IST during UAT week.

## UAT sign-off
UAT sign-off is given by the business product owner, who records it as a comment on the release ticket with the list of open UAT defects accepted for the release. Without UAT sign-off the CAB cannot approve the release.
