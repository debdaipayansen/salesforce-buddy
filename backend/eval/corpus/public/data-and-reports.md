# Data tools, SOQL and reports

## Data Import Wizard
The Data Import Wizard is a guided tool in Setup for importing up to 50,000 records at a time into common standard objects and custom objects. It can match records to avoid duplicates. It runs in the browser and needs no installation.

## Data Loader
Data Loader is a client application for bulk insert, update, upsert, delete and export of records, up to 5 million records at a time. It supports all objects, can run from the command line on a schedule, and is used to load larger test data sets. Upsert uses an external ID field or the record ID to decide whether to update or insert.

## SOQL basics
SOQL (Salesforce Object Query Language) reads records, similar to SQL SELECT. Example: SELECT Id, CaseNumber, Status FROM Case WHERE Status = 'New' LIMIT 10. Use field and object API names, not labels. Relationship queries use dot notation for parents, for example Account.Name, and subqueries for children. Testers run SOQL in the Developer Console Query Editor or in VS Code to check test data.

## Reports and list views
List views show filtered lists of records on an object's tab and are the quickest way to check a set of records. Reports offer grouping, summaries and charts, and come in four formats: tabular, summary, matrix and joined. A report type decides which objects and fields a report can use. Testers use reports to verify bulk results after a data load or a batch job.

## Global search and keyboard shortcuts
Global search at the top of Lightning Experience searches records across objects. Recent items appear as you type. Lightning keyboard shortcuts can be listed with Ctrl+/ on Windows (Cmd+/ on Mac).
