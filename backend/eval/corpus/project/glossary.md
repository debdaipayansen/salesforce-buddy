# Helios glossary

## Claim
A Claim is a customer's request for payment under an insurance policy. On Helios a Claim is a Case with the Claim record type, linked to a Policy__c record. Claim statuses are New, Assessing, Awaiting Documents, Approved, Rejected, Paid and Closed.

## FNOL
FNOL means First Notice of Loss: the first report from a customer that something happened, such as a car accident. On Helios FNOL is captured through the FNOL screen flow by a Claims Agent, or through the customer portal, and creates a Claim case.

## Policy
A Policy is the insurance contract. Policy data is owned by the policy administration system (PAS) and copied into the Policy__c custom object by the nightly PAS sync. Users must not edit Policy__c records by hand.

## Case assignment rule
The Helios case assignment rule routes new Claim cases to queues by line of business and claim value. Motor claims under 5,000 dollars go to the Motor Fast Track queue; other Motor claims go to the Motor Claims queue; Home claims go to the Home Claims queue. Claims with the Fraud Flag checked go to the Fraud Review queue whatever their value.

## Omni-Channel
Omni-Channel pushes work items such as Claim cases from queues to available agents based on capacity and skills. Agents set their presence status to Available to receive work.

## Fraud flag
The Fraud Flag is a checkbox on a Claim set by the fraud scoring integration when the risk score is 80 or more, or manually by a Claims Supervisor. Only Fraud Analysts can clear it.
