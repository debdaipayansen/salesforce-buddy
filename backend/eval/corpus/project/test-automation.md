# Helios test automation

## Framework
UI automation on Helios uses Provar. Tests live in the helios-provar repository, one folder per functional area: claims, policies, case routing and portal. API checks against the PAS stub use Postman collections in the same repository.

## Nightly run
The automated regression suite runs every night at 01:00 IST against HELIOS-QA from the CI pipeline. Results are published to an Xray test execution and summarised in #helios-qa by 07:00 IST. The QA engineer on rotation for the week checks failures before stand-up.

## Flaky tests
A test that fails and then passes on rerun without any change is flaky. Tag it @flaky in Provar and raise a Jira task in the HEL project with label flaky-test. A flaky test is quarantined from the release regression after three flaky failures in two weeks, and must be fixed or removed within one sprint.

## When to automate
Automate a test case when it is part of the regression suite, it is stable, and the feature has not changed for at least one sprint. Exploratory tests and one-off checks stay manual. The target is to automate 70% of the regression suite by the end of the project.

## Running tests locally
Install Provar, clone helios-provar, and set your HELIOS-QA connection in the Provar connection file using your own sandbox username; never commit credentials. Run one test case first to check the connection before running a whole folder.
