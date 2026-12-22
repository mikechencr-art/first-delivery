# Making a data release

1. Human sessions: add them only with written permission from each player (`--include-human`), and review their videos first.
2. Rebuild and check:
   ```sh
   python tools/make_release.py --sessions <folder with the session zips> --out dist --version <version>
   python analysis/make_figures.py --sample dist/first-delivery-sample-v<version>
   pytest -q
   ```
   The release zip is reproducible: the same inputs give the same SHA-256 on any Python from 3.9. An edit to the data README, NOTICE, loader or validator changes the zip's checksum, so rebuild after the last edit.
3. Update `CHANGELOG.md`, `CITATION.cff` (`version`, `date-released`) and `docs/SHA256SUMS-v<version>.txt`.
4. Tag the commit and create a GitHub release named `v<version>`; attach `first-delivery-sample-v<version>.zip` and `SHA256SUMS`.

v0.1.0 was released on December 22, 2026.
