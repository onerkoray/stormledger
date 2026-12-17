# Contributing

Reports of errors are the most useful contribution: a number that does not reproduce, a pairing that looks wrong, a source term misread. Open an issue with the study, the storm identifier and UTC time if relevant, and the command or view that shows the problem.

## Before a pull request

Run the checks in the README from the repository root with Python 3.12, Rust 1.85 or later and Node 22 or 24. A change to `src/*.ts` needs `npm ci && npm run build`, and the rebuilt `public/assets/app.js` is part of the change. Views must not write inline `style` attributes or scripts; use `data-css` (see `src/app.ts`) so the Content-Security-Policy keeps working. Regenerate `SHA256SUMS` when files change:

```sh
git ls-files | grep -v '^SHA256SUMS$' | LC_ALL=C sort | while read f; do printf '%s  %s\n' "$(sha256sum "$f" | cut -d' ' -f1)" "$f"; done > SHA256SUMS
python scripts/verify.py
```

## Scope

A change to a published table or figure starts a new data edition with its own protocol note and tests. Raw agency files, original track coordinates and agency artwork stay out of the repository; [docs/RIGHTS.md](docs/RIGHTS.md) explains why. The project gives no forecasts and does not rank agencies.
