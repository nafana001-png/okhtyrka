# Okhtyrka 8.4 — original design

Production uses the v8.3 archive (pinned by Git blob SHA) with the v8.4 functional patch. The original header, logo, artwork, and title layout are unchanged. No new header file is needed. Wishes have larger type and 365 distinct combinations. The calendar includes 2027 entries and lunar phases; unverified calendar entries stay explicitly partial. Existing weather, currency, NOAA, and 12-queue Lapka validation remains in place.

The daily workflow runs tests before rendering, and only stages current-day editions with validated core sources. It retains the previous banner on failure and marks source health. The public viewer has a native share button, not automated social group posting. Direct group delivery requires separate platform permissions.

Rollback: restore the production workflow's original unzip step using the unchanged okhtyrka-v83.zip. The current public image and metadata are written only by the validated production workflow.
