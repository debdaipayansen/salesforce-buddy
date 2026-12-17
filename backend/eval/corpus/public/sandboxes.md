# Salesforce sandboxes

## What a sandbox is
A sandbox is a copy of a production Salesforce org that is used for building and testing changes without touching real customer data or live users. Each sandbox has its own login address (test.salesforce.com or the My Domain sandbox URL) and its own users. Usernames in a sandbox get the sandbox name appended, for example jane@acme.com.qa for a sandbox called qa.

## Sandbox types
There are four sandbox types. A Developer sandbox copies only the configuration and code (metadata), with a small data storage allowance of about 200 MB. A Developer Pro sandbox is the same but with about 1 GB of data storage. A Partial Copy sandbox copies the metadata plus a sample of production records selected by a sandbox template, with about 5 GB of data storage. A Full sandbox copies all metadata and all data, and its storage matches production.

## Refresh intervals
Refreshing a sandbox replaces its contents with a fresh copy of production. Developer and Developer Pro sandboxes can be refreshed once a day. A Partial Copy sandbox can be refreshed every 5 days. A Full sandbox can be refreshed only every 29 days, so teams plan Full sandbox refreshes carefully. A refresh wipes all changes and test data that were made in the sandbox.

## Which sandbox to use for testing
Developer sandboxes suit individual development and unit testing. Partial Copy sandboxes suit QA and integration testing, because they contain realistic sample data. Full sandboxes suit user acceptance testing (UAT), performance testing and final regression before a release, because they behave most like production. Partial Copy and Full sandboxes cost extra and are limited in number by the org's licence.

## Sandbox templates
A sandbox template selects which objects, and therefore which records, are copied into a Partial Copy sandbox. A Partial Copy sandbox copies up to 10,000 records per selected object. Full sandboxes can also use a template to leave out some objects and shorten the copy time.

## Data masking in sandboxes
Because Partial Copy and Full sandboxes contain real production records, they can contain personal data. Salesforce Data Mask is a managed package that replaces sensitive field values with random or pattern-based values after a refresh, so testers do not see real customer details. Email addresses of users in a refreshed sandbox are changed (an .invalid suffix is added) so the sandbox does not send email to real people by accident.
