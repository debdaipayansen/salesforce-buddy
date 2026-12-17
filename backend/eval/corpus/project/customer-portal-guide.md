# Helios customer portal guide

## What the portal is
The Helios customer portal is an Experience Cloud site where Acme Insurance customers can report a claim, upload documents and follow their claim status. Portal users are external users with a Customer Community licence, each linked to a Contact.

## Portal login for testing
Each sandbox has two portal test customers, qa.portal.customer1 and qa.portal.customer2, linked to different seeded accounts. Log in through the portal URL for that sandbox, not through the internal login page. Internal users can also preview the portal as a customer from the Contact record with Log in to Experience as User.

## What portal users can see
Portal users see only claims linked to their own Contact, through a sharing set on the Case object. They never see internal fields; the portal page layouts and field-level security for the Customer Community profile hide fields such as Fraud Flag, Fraud Score and internal comments.

## Reporting a claim in the portal
Customers report a claim with the Report a Claim screen flow. It is a shorter version of the FNOL flow: it asks for incident date, description, photos and contact phone number, and creates a Claim case with origin Portal and status New. The case assignment rule then routes it like any other claim.

## Portal testing checklist
For every portal change, test as both portal test customers to check that one cannot see the other's data, test on a phone-sized screen, check the page with the accessibility checker, and check that no internal field or comment appears in the page source.
