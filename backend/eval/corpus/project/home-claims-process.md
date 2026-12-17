# Home claims handling

## Home claim types
Helios handles three kinds of Home claims: buildings damage, contents damage, and escape of water. Each is a Claim case with the Home line of business and a Home Claim Type picklist value. Escape of water claims always need a plumber's report before assessment.

## Home claim routing
All new Home claims go to the Home Claims queue, whatever their value, unless the Fraud Flag is checked, in which case they go to the Fraud Review queue. There is no fast track for Home claims. This differs from Motor claims, which are split by value.

## Loss adjuster visits
Home claims with an estimated value over 10,000 dollars need a loss adjuster visit. The Claims Agent books the visit from the Book Adjuster quick action on the claim, which creates a Service Appointment. The claim status stays Assessing until the adjuster's report is attached.

## Emergency home claims
If a customer reports that their home is uninhabitable, the agent ticks the Emergency checkbox. Emergency Home claims get priority Critical, and the Home Claims supervisor is notified by email and in-app notification within 5 minutes.

## Home claim documents
Customers upload photos and invoices through the customer portal. Documents attach to the claim as Salesforce Files. The claim moves to Awaiting Documents when the agent requests documents and back to Assessing when the customer uploads them.
