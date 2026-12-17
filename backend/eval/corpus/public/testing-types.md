# Types of software testing

## Smoke and sanity testing
A smoke test is a short, broad check that the main functions work after a deployment, for example that users can log in and open a key record. A sanity test is a narrow check that a specific fix or change works, done before deeper testing.

## Regression testing
Regression testing re-runs existing tests to check that changes have not broken features that worked before. Regression suites grow over time, so teams automate the stable parts and choose the manual part by risk.

## Exploratory testing
Exploratory testing means designing and running tests at the same time, guided by the tester's knowledge and curiosity rather than a script. It is good at finding unexpected problems. Testers usually work in time-boxed sessions with a charter, such as explore claim approval with unusual amounts, and note what they covered.

## Positive and negative testing
A positive test checks that the system does what it should with valid input. A negative test checks that it rejects invalid input correctly, for example that a validation rule blocks a bad save with the right message. Boundary value tests check values at the edges, such as exactly 5,000 when a rule says under 5,000.

## User acceptance testing
User acceptance testing (UAT) is done by business users to confirm the system supports their real work before release. It is usually the last test level and ends with a formal sign-off.
