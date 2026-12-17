# Helios accessibility testing

## Standard
Helios screens must meet WCAG 2.1 level AA. This applies to every new screen flow, Lightning page change and customer portal page.

## How to test
Run the axe DevTools browser extension on each changed page and fix every critical and serious finding. Then check by hand: every action works with the keyboard alone, focus is visible, form fields have labels, error messages are announced, and text contrast is at least 4.5 to 1. For portal pages, also test with a screen reader (NVDA on Windows).

## Common problems
The most frequent findings on Helios have been custom Lightning components without labels on icon buttons, screen flow error text shown only in red, and images in the portal without alternative text.

## Recording results
Attach the axe report to the story in Jira and record manual checks in the Xray test execution. Accessibility defects are logged as S3 unless they block a user from completing a task, which makes them S2.
