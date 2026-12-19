# Okhtyrka 8.4 candidate

This isolated candidate is derived from okhtyrka-v83.zip; production remains unchanged. Run python v84/prepare.py from the repository and the candidate test workflow. The candidate retains the 12-queue Lapka checks, current-date checks, currency fallback and core-source validation. Calendar entries not independently verified remain explicitly partial; USNO primary moon phases for 2027 are embedded. Wishes are 365 distinct deterministic Ukrainian combinations.

The existing panorama is a fallback until the approved image is added as v84/header.png. The share button invokes the phone's native share sheet; it does not post to any group. Direct delivery to five Viber, one Telegram and two Facebook groups requires platform-specific permissions and supported APIs. No group credentials are stored here.

Do not activate this version until candidate tests pass, the actual header and live output are visually checked, and the production workflow is deliberately switched. No change to main or current public banner is made by the candidate workflow.

The approved header is supported at its original ~3:1 aspect ratio (not stretched); the candidate accepts v84/header.png and validates its dimensions. Trusted-branch push additionally runs a current-data render and stages it locally as an artifact. Never post to groups or overwrite the live site from this candidate workflow.

Production deployment is guarded by the presence of the approved v84/header.png on main. Without it the existing 8.3 generator remains active. The daily workflow runs all checks and stages only a verified current-day image. Uploading the approved header to main triggers the same guarded workflow. The synthetic header fixture is for CI only and must never be committed or published.
