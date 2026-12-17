# Manual GitHub UI steps

Checklist of profile and repository settings that only the account owner can change in the GitHub web UI.

## Checklist

- [ ] **Unpin 4 old or forked repositories**
  - Where: Go to `https://github.com/nadarallen` and click **Customize your pins** in the Pinned section (location may differ). Uncheck `Fest-OC-Attendence-App`, `Mobsec`, `EduGraph-Mini-Project-TY-`, and `hyperspectral-early-crop-disease-detection`.
  - Why: Removes forks and older coursework so the top cards highlight your shipped and active work.
  - Verify: Open `https://github.com/nadarallen` or run `gh api graphql -f query='{ user(login: "nadarallen") { pinnedItems(first: 6, types: REPOSITORY) { nodes { ... on Repository { name } } } } }'`.

- [ ] **Pin 6 featured repositories**
  - Where: In **Customize your pins** on `https://github.com/nadarallen` (location may differ), select `hostpulse`, `Etamax2026`, `Text_Distance_Rust`, `My-Blog`, `tea-social-mern`, and either `websec-audit` or `pinhttpx` (whichever has a release by then).
  - How to check releases: Visit `https://github.com/nadarallen/websec-audit/releases` and `https://github.com/nadarallen/pinhttpx/releases`, or run `gh api repos/nadarallen/websec-audit/releases/latest` and `gh api repos/nadarallen/pinhttpx/releases/latest`.
  - Why: Pinned cards sit above the README and showcase your strongest projects first.
  - Verify: Open `https://github.com/nadarallen` or run the `pinnedItems` `gh api graphql` query above to confirm the 6 pinned repositories.

- [ ] **Set account display name to "Allen Salmo"**
  - Where: Open **Settings** -> **Public profile** -> **Name** (currently `Salmo.dev`), change it to `Allen Salmo`, and save (location may differ).
  - Why: Matches your profile README and resume name for recruiters.
  - Verify: Open `https://github.com/nadarallen` or run `gh api users/nadarallen --jq '.name'`.

- [ ] **Fill profile bio, location, and website**
  - Where: Open **Settings** -> **Public profile**, fill **Bio**, **Location**, and **Website** (such as `https://www.linkedin.com/in/allen-salmo/`), and save (location may differ).
  - Why: Gives visitors quick context and a primary contact link in the profile sidebar.
  - Verify: Open `https://github.com/nadarallen` or run `gh api users/nadarallen --jq '{bio, location, blog}'`.

- [ ] **Turn on "Show private contributions" (optional)**
  - Where: On `https://github.com/nadarallen`, open **Contribution settings** above the contribution graph and select **Private contributions** (or check **Settings** -> **Public profile**, location may differ).
  - Why: Shows activity from private repositories on your graph without exposing repo names or code.
  - Verify: Open `https://github.com/nadarallen` while signed out and confirm anonymized private contribution counts appear.

## Notes (no action needed now)

- **Scheduled workflow pause after 60 days:** GitHub may disable scheduled workflows (`Update README` in `.github/workflows/update-readme.yml`) after 60 days without repository activity. To re-enable it, open the repository **Actions** tab, select **Update README**, and click **Enable workflow** (location may differ).
  - Verify: Open `https://github.com/nadarallen/nadarallen/actions/workflows/update-readme.yml` or run `gh api repos/nadarallen/nadarallen/actions/workflows/update-readme.yml --jq '.state'`.
- **Sponsor button:** Already works via `.github/FUNDING.yml` (`buy_me_a_coffee: allensalmo`) and needs no UI step.
  - Verify: Confirm the **Sponsor** button is visible on `https://github.com/nadarallen/nadarallen`.
