# Deploying changes between orgs

## Metadata
Salesforce configuration and code are stored as metadata: objects, fields, page layouts, flows, Apex classes, permission sets and so on. Deploying means moving metadata from one org to another, for example from a QA sandbox to production. Records (data) are not moved by a deployment.

## Change sets
A change set is a point-and-click way to deploy metadata between connected orgs, such as a sandbox and its production org. The source org creates an outbound change set and uploads it; the target org receives it as an inbound change set and deploys it. Both orgs must have a deployment connection that allows inbound changes. Change sets cannot delete components.

## Salesforce CLI and source-driven deployment
Many teams keep metadata in a Git repository and deploy with the Salesforce CLI (the sf command) or a CI/CD tool. This gives version history, code review and repeatable deployments. A manifest file (package.xml) or the project source folder decides which components are deployed.

## Validate and quick deploy
A deployment can be validated first: Salesforce checks the components and runs the tests without saving changes. If the validation succeeds, a quick deploy can release the validated package later (within 10 days) without running the tests again. Teams validate before the release window so the actual deployment is short.

## Release updates and seasonal releases
Salesforce ships three major releases a year: Spring, Summer and Winter. Sandboxes on the preview instance get the new release a few weeks before production, which gives QA time for regression testing. Release updates are changes that admins can test and turn on early before Salesforce enforces them; they are listed in Setup under Release Updates.
