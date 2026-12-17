# Apex and Apex tests

## Apex basics
Apex is Salesforce's server-side programming language, with a syntax similar to Java. Developers use Apex classes for complex business logic and Apex triggers to run code when records change. Testers usually do not write Apex, but they need to read test results and understand coverage reports.

## Apex test classes
An Apex test class is marked with the @isTest annotation and contains test methods. Test methods create their own test data, because by default they cannot see the org's existing records (SeeAllData is false). Test.startTest() and Test.stopTest() mark the part of the test whose governor limits are measured separately, and force asynchronous work to finish. System.assert statements check the results.

## Code coverage requirement
To deploy Apex to production, at least 75% of all Apex code in the org must be covered by tests, all tests that run must pass, and every trigger must have some coverage. Coverage measures which lines ran, not whether the behaviour is correct, so a test without assertions still adds coverage. Good teams aim for meaningful assertions, not only the 75% figure.

## Governor limits
Salesforce shares servers between customers, so it enforces governor limits on each transaction. Examples: 100 SOQL queries in a synchronous transaction (200 asynchronous), 150 DML statements, and 50,000 rows returned by SOQL queries. Code that queries or saves records inside a loop often hits these limits when many records are loaded at once, so testers should include bulk tests with 200 or more records.

## Running Apex tests
Tests can be run from Setup under Apex Test Execution, from the Developer Console, or with the Salesforce CLI. The Apex Test History page shows pass and fail results, and the Developer Console shows coverage per class. During deployment, the test level decides which tests run: no tests, specified tests, local tests, or all tests.
