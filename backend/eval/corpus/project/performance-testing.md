# Helios performance testing

## Scope
Performance testing on Helios covers the Claim record page, the claim list views used by agents, the FNOL flow and the nightly PAS sync. It is done once per release in HELIOS-UAT, because only the Full sandbox has production-sized data.

## Targets
The Claim record page must load in under 3 seconds at the 90th percentile. Agent list views must load in under 2 seconds. The FNOL flow must move between screens in under 1 second. The PAS sync must finish 50,000 policies within 30 minutes.

## Tools
Page timings are measured with the Salesforce Lightning Usage App and browser developer tools, using a scripted run of 20 page loads per persona. The sync duration is taken from the scheduled job's start and end times in Apex Jobs.

## Reporting results
Results are recorded in a Confluence page per release and attached to the release ticket. Any target missed by more than 10% is raised as an S2 defect and discussed at the CAB.
