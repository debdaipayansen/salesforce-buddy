# Legacy claims data migration

## What is migrated
Open claims from the legacy claims system are migrated into Helios as Claim cases before go-live of each line of business. Closed claims older than 2 years are not migrated; they stay in the legacy archive.

## Migration rehearsals
Each migration is rehearsed three times in HELIOS-UAT. Each rehearsal loads the data with Data Loader, runs the reconciliation report, and records load time and error counts on the migration Confluence page.

## Reconciliation checks
After each load QA checks record counts per claim status against the legacy extract, compares a random sample of 50 claims field by field, and checks that every migrated claim is linked to an existing Policy__c record. Count differences above 0.5% fail the rehearsal.

## Automation during migration
Validation rules, record-triggered flows and assignment rules are bypassed during migration loads using the Migration Bypass custom permission, assigned only to the migration user. QA must check that the permission is removed after the load.
