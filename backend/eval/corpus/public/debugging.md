# Debugging and investigation tools

## Debug logs
A debug log records what happened in a transaction: database operations, Apex execution, flow interviews, validation rules and errors. To capture logs for a user, add a trace flag for that user in Setup under Debug Logs, choose a debug level, and set a start and expiry time. Then reproduce the problem and open the log. Each log can be at most 20 MB; larger logs are truncated.

## Developer Console
The Developer Console is a browser-based tool opened from the gear menu. It shows debug logs, runs anonymous Apex, runs SOQL in the Query Editor, runs Apex tests and shows code coverage. Testers mostly use the Logs tab and the Query Editor.

## Setup Audit Trail
The Setup Audit Trail lists configuration changes made in Setup during the last 180 days: who changed what and when. It is the first place to look when behaviour changed in a sandbox and nobody knows why, for example a validation rule that was turned off.

## Field history tracking
Field history tracking records old and new values when selected fields change, for up to 20 fields per object. The history appears in a related list on the record. It helps testers see which automation or user changed a value and when.

## Lightning Experience and the mobile app
Most testing is done in Lightning Experience in a desktop browser. The Salesforce mobile app uses compact layouts and mobile-specific actions, so a page can look different on a phone. Test on the mobile app when users work from phones, and preview with the Salesforce mobile app or the browser's mobile emulation.
