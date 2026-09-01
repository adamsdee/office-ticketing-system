# Versioned releases and rollback identity

Production releases use semantic Git tags in the form `vMAJOR.MINOR.PATCH`, for
example `v1.0.0`. A tag starts the Release workflow, which independently reruns
the acceptance suite against PostgreSQL, audits Python dependencies, builds and
scans the exact container, creates an SPDX SBOM, publishes it to GitHub
Container Registry, generates signed provenance, and creates a GitHub release.

## Prepare a release

1. Confirm the intended commit is on `main` and its CI and Security workflows
   are green.
2. Complete the launch checklist and proportionate UAT.
3. Choose the version: increment MAJOR for incompatible changes, MINOR for
   backward-compatible features, or PATCH for backward-compatible fixes.
4. Create an annotated tag from the reviewed commit and push only that tag:

   ```powershell
   git tag -a v1.0.0 -m "BuyBetter Service Desk v1.0.0"
   git push origin v1.0.0
   ```

5. Do not deploy until the Release workflow succeeds. Retain its evidence
   artifact and GitHub release with the approval record.

Never move, reuse, or recreate a published version tag. If a release fails or
needs correction, fix it on `main` and issue a new patch version.

## Deploy and roll back

The release evidence contains an identity such as:

```text
ghcr.io/adamsdee/office-ticketing-system@sha256:<digest>
```

Configure production and rollback manifests with this full image identity.
Aliases such as `v1.0.0`, `1.0`, or `latest` are convenient for discovery but
are not immutable deployment references. Record both the deployed and previous
known-good digest in every change record. A rollback changes the image digest
to that previous value, while following the database compatibility and backup
rules in `docs/operations.md`.

Provenance can be verified with GitHub CLI before deployment:

```powershell
gh attestation verify "oci://ghcr.io/adamsdee/office-ticketing-system@sha256:<digest>" --repo adamsdee/office-ticketing-system
```

Restrict creation and deletion of `v*` tags through repository rules, and
limit release-workflow changes to reviewed pull requests. Publishing a package
does not authorize deployment; environment approval remains a separate gate.

While `GOV-001` remains accepted, the current private personal-account
repository cannot enforce those rules. Apply the compensating controls in
`governance/risk-acceptances.json` and do not release after its review date
until the acceptance has been reassessed.
