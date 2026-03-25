# Daily Splunk Saved Search Risk Report

## Threat - Correlation Searches - Lookup Gen
- Owner: admin
- App: SA-ThreatIntelligence
- Risk: 54 (high)
- Reasons: Runs every minute; Uses heavy command: join; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search; Consider reducing schedule frequency or staggering start times

## Audit - Notable Event Status Changes - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 50 (high)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Uses heavy command: join; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Audit - Notable Information - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 50 (high)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Uses heavy command: join; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Audit - Risk Notable Information - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 50 (high)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Uses heavy command: join; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Threat - scao_notable_test_one - Rule
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 49 (medium)
- Reasons: Runs every 5 minutes; Wide lookback window: -24h; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add sourcetype= or use a more selective base search; Reduce lookback window if the use case allows; Consider reducing schedule frequency or staggering start times

## Audit - Active Users - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 46 (medium)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Uses heavy command: join; Missing explicit index restriction; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope

## Event Sequencing Engine - Main
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 42 (medium)
- Reasons: Runs every minute; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search; Consider reducing schedule frequency or staggering start times

## Audit - Notable Default Modify for Correlation Searches
- Owner: admin
- App: SA-Utils
- Risk: 41 (medium)
- Reasons: Scheduled search; Very wide lookback window: -7d@h; Missing explicit index restriction; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Reduce lookback window if the use case allows

## Audit - Unique Threat Object Count - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 41 (medium)
- Reasons: Scheduled search; Very wide lookback window: -7d@d; Missing explicit index restriction; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Reduce lookback window if the use case allows

## Audit - BA Detections - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 40 (medium)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Audit - ES Investigations - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 40 (medium)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Audit - Macro Usage - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 40 (medium)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Audit - Saved Searches - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 40 (medium)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Audit - Splunk Apps - Telemetry Gen
- Owner: admin
- App: SplunkEnterpriseSecuritySuite
- Risk: 40 (medium)
- Reasons: Scheduled search; Wide lookback window: -1d@d; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Vuln - Percentage Of Vulnerable Systems
- Owner: admin
- App: DA-ESS-NetworkProtection
- Risk: 40 (medium)
- Reasons: Extremely wide lookback window: -30d@d; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing; Has alert action(s) enabled
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search

## Threat - Risk Correlation By System - Lookup Gen
- Owner: admin
- App: SA-ThreatIntelligence
- Risk: 38 (medium)
- Reasons: Scheduled search; Very wide lookback window: -7d@h; Missing explicit index restriction
- Recommendations: Add index= to narrow the search scope; Reduce lookback window if the use case allows

## Threat - Risk Correlation By User - Lookup Gen
- Owner: admin
- App: SA-ThreatIntelligence
- Risk: 38 (medium)
- Reasons: Scheduled search; Very wide lookback window: -7d@h; Missing explicit index restriction
- Recommendations: Add index= to narrow the search scope; Reduce lookback window if the use case allows

## Web - HTTP Category Details
- Owner: admin
- App: DA-ESS-NetworkProtection
- Risk: 38 (medium)
- Reasons: Wide lookback window: -24h@h; Uses heavy command: join; Missing explicit index restriction
- Recommendations: Add index= to narrow the search scope; Reduce lookback window if the use case allows

## Web - User Agent Details
- Owner: admin
- App: DA-ESS-NetworkProtection
- Risk: 38 (medium)
- Reasons: Wide lookback window: -24h@h; Uses heavy command: join; Missing explicit index restriction
- Recommendations: Add index= to narrow the search scope; Reduce lookback window if the use case allows

## Access - First Time Account Access Over Time
- Owner: admin
- App: DA-ESS-AccessProtection
- Risk: 37 (medium)
- Reasons: Extremely wide lookback window: -30d@d; Missing explicit index restriction; Missing obvious sourcetype/datamodel narrowing
- Recommendations: Add index= to narrow the search scope; Add sourcetype= or use a more selective base search
