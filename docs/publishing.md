# GitHub Pages Publication Setup

The documentation site is built with MkDocs Material and deployed by the repository workflow at `.github/workflows/pages.yml`.

## One-time repository configuration

A repository administrator must:
1. Open **Settings → Pages**.
2. Under **Build and deployment**, select **GitHub Actions** as the source.
3. Confirm that repository Actions are enabled.
4. Ensure the Pages deployment environment is allowed by repository policy.

The workflow requires the repository permissions declared in the workflow:
- `pages: write`
- `id-token: write`
- `contents: read`

## Publication flow

1. A commit is pushed to `main`.
2. GitHub Actions installs the pinned documentation dependencies.
3. `mkdocs build --strict` generates the site.
4. The generated `site/` directory is uploaded as a Pages artifact.
5. The deploy job publishes the artifact.

## Expected URL

https://msellamitn.github.io/DevSecOps-courses/

The first deployment may remain unavailable until the administrator completes the one-time Pages configuration. A successful documentation build does not, by itself, prove that Pages deployment is enabled.

## Troubleshooting

- **Build succeeds, deploy fails:** check Settings → Pages source and repository Actions permissions.
- **Strict build fails:** inspect missing navigation entries, Markdown warnings and invalid references.
- **Site returns 404 after successful deployment:** verify the repository Pages URL and allow a short propagation interval.
