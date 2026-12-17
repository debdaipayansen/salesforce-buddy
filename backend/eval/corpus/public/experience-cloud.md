# Experience Cloud sites

## What Experience Cloud is
Experience Cloud (formerly Community Cloud) builds websites and portals on top of Salesforce data for customers and partners. A site is built in Experience Builder from pages and Lightning components, and its users log in as external users.

## External users and licences
External users have Experience Cloud licences such as Customer Community, Customer Community Plus or Partner Community. A Customer Community user must be linked to a Contact. The licence decides which objects and sharing features are available.

## Sharing sets
Customer Community users do not have roles, so they cannot use role-based sharing. Sharing sets give them access to records related to their own Contact or Account, for example all Cases where the case's Contact is the logged-in user's Contact.

## Guest users
Visitors who do not log in use the site's guest user. Guest user access is controlled by the guest user profile, and Salesforce restricts guest users: their organisation-wide defaults are always Private and records they create are owned by a default internal user. Test that guests cannot see private data.

## Testing a site
Test a site by logging in as a real external test user, or from the Contact record with Log in to Experience as User when the admin has allowed it. Test on desktop and mobile, and after any change publish the site, because changes in Experience Builder are not visible until published.
