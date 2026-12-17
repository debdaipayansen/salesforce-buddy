# Objects, fields and records

## Objects fields and records
An object is like a database table, for example Account, Contact or Case. A field is a column on that table, such as Account Name or Phone. A record is one row, for example the Account for a single customer company. Page layouts decide which fields a user sees on a record page.

## Standard and custom objects
Standard objects come with Salesforce, for example Account, Contact, Lead, Opportunity and Case. Custom objects are created by the team for project data. The API name of a custom object or custom field always ends in __c, for example Claim__c or Policy_Number__c. Testers use API names in SOQL queries, in Data Loader and in automation scripts, while users see the field label.

## Field types
Common field types are Text, Number, Currency, Date, Checkbox, Picklist and Formula. A Lookup Relationship field links a record to another record loosely: the child can exist without the parent. A Master-Detail Relationship links a child to a parent tightly: deleting the parent deletes the children, and the child inherits the parent's sharing. Roll-up summary fields, which count or sum child records, are only available on the master side of a Master-Detail relationship.

## Record IDs
Every record has a unique ID. The 15-character ID is case-sensitive and appears in the browser address bar. The 18-character ID adds three check characters so that it is case-insensitive, which makes it safe to use in spreadsheets and in tools that ignore letter case. The first three characters of an ID (the key prefix) identify the object, for example 001 for Account and 500 for Case.

## Record types
Record types let one object serve different business processes. Each record type can have its own page layout and its own set of picklist values. For example, a Case object might have record types for Claims and General Enquiries. When testing, check every record type, because validation rules and automation often behave differently per record type.
