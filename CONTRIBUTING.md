# Help test the research preview

The first priority is safe interpretation of the results. Try the three synthetic examples before using private observations.

1. In Campaign review select **Try example** and **Run catalogue**. Choose a new CSV. Confirm that A is a review candidate, B is held and C keeps the original.
2. Open A and explain what the result means in your own words. Would you keep the original? What independent observation would change your mind?
3. Save an assessment. Verify that cancelling the independent-evidence question prevents export. Do not submit the assessment or a real observation publicly.
4. Report unexpected behaviour using the issue template. Include the operating system, release, demo letter, steps and expected and actual outcome. Remove file paths and identifiers. For private research material, use a small synthetic reproducer.

## Development

The application lives in app/. Follow its README for a standard CPython setup and pinned requirements. Use a disposable working directory. With those dependencies installed, run `python tests/demo.py` from the repository root. This copies the release source to a temporary directory, creates generated practice files and checks all three screening outcomes plus export holds. The test uses no external services.

The static project page is docs/index.html. It works without a build or account. Run `python tests/check_site.py` to validate relative links, release hashes and the package manifest.

For scientific changes, report the sample, exclusions, false removal scenarios, retained originals and paired error measures. Keep test stars separate from development. Provide negative controls and note whether any change affects approval, holds or only presentation. Do not commit raw observations, runtime directories, generated practice files, private notes, credentials or logs.

This repository contains a release snapshot. New source changes need a new build, verification, release identifier and checksums. The downloadable packages do not rebuild automatically.
