# Variable Neighbour Review

[![Software DOI 10.5281/zenodo.25777509](docs/doi.svg)](https://doi.org/10.5281/zenodo.25777509)

**Which star produced the eclipse?** If light from two stars falls inside the same measurement aperture, an eclipse in one star can appear in the other star’s light curve. This free Windows application helps astronomers find those pairs, inspect the measurements and decide when to leave the light curve alone.

[Project website](https://lyonsastronomy.github.io/variable-neighbour-review/) · [Download the Windows package](https://lyonsastronomy.github.io/variable-neighbour-review/VariableNeighbourReview-4.5-RC2-Public.zip) · [Guide](app/Guide.txt) · [Scientific review draft](docs/Methods.pdf) · [Checksums](docs/SHA256.txt)

**4.5 RC2 · Supervised research preview · Windows x64 · MIT licence**

## Could a neighbour be causing the eclipse?

[Try five simulated cases in your browser](https://lyonsastronomy.github.io/variable-neighbour-review/challenge.html) · [Five signs of contamination](https://lyonsastronomy.github.io/variable-neighbour-review/five-signs.html) · [Two stars with the same period](https://lyonsastronomy.github.io/variable-neighbour-review/same-period.html) · [When a cleaner curve misleads](https://lyonsastronomy.github.io/variable-neighbour-review/cleaner-curve.html)

[Ask a question, leave a comment or report a problem](https://lyonsastronomy.github.io/variable-neighbour-review/contact.html). GitHub Issues are public. Please leave out private measurements and identifying details.

## Is this for me?

|If you need to…|What you can do|
|---|---|
|Review many candidate pairs|Open a catalogue, screen in bulk, resume a run and search by star ID.|
|Check whether a neighbour’s variation also appears in your target|Compare folded curves, timing, primary depth, multiple neighbours and available image evidence.|
|Decide which cases need follow-up|Inspect the reason for each hold, record notes and save an assessment with the original measurements preserved.|
|Try a correction with independent evidence|Inspect a provisional preview for one pair. Individual approval requires written notes and an independent source check.|
|Determine a source from identical curves alone, or automatically clean a survey|These tasks are outside the app’s capabilities. A smaller scatter can mean that a genuine eclipse was removed.|

## Start in five minutes after setup

1. Download and extract the [public ZIP](docs/VariableNeighbourReview-4.5-RC2-Public.zip). Open **START-HERE.html**. Compare the package with a trusted copy of [SHA256.txt](docs/SHA256.txt).
2. The per-user setup is unsigned. Use it only if your device policy permits it. It requires Intel or AMD Windows x64, .NET Framework 4.8 and internet access to obtain a private Python runtime and 16 pinned dependencies. No administrator account or paid service is required. The source alternative is in [app](app/README.md).
3. Select **Try example**, then **Run catalogue**. Save a fresh results CSV. Click each row to compare both curves. Double-click to inspect a pair. Practice is synthetic and local.
4. In Example A the reference misses a signal. Both contamination and genuine target variability could explain it. **Save the assessment and keep the original.** Example B shows why a matching reference can block a correction. Example C has no added variation.

## Bring your own data

Supply separate light curves with uncertainties, positions or a directed pair list and known orbital elements. Use [the catalogue template](app/catalogue.csv) or **Import folder**. The eclipsing-binary list searches both directions from 0.6 to 10 arcseconds. Check dates, units, filters, source identity and primary and secondary eclipses. A minimum of 70 valid rows per curve does not guarantee enough nights or phase coverage.

Supported inputs include OGLE-style measurements, selected ATLAS and ZTF text formats, TESS CSVs and optional local Kepler or TESS pixel series. [Exact columns and limits](app/Guide.txt) matter. A generic numeric file cannot establish its survey or time system.

## Read the decision

- **Review candidate** means the fit passed screening. Check the source independently. A lower-gain candidate has a limited proposed subtraction.
- **Weak signal** is a reason to inspect the data only. It never authorises export.
- **Hold for review** means a safeguard failed. Check timing, reference reliability and coverage. Do not select a different epoch or older build just to unlock a result.
- **Keep original** can also mean the data cannot resolve weak contamination.

The app cannot establish the true source of identical variations, measure constant dilution or authenticate an observer’s written evidence. A partially corrected curve can retain leakage. Never apply repeated passes to the provisional output. Reports can include paths, identifiers and notes. Inspect them before sharing.

## What was measured?

In a controlled Kepler test 29 of 50 constructed pairs met the requirements. Each version gave 10 useful previews at 1.5% added RMS variability, defined as a reduction of at least 25% in error relative to a known target. This is different from 1.5% of the total starlight. With an equal genuine variation shifted by 0.01 cycle and absent from the reference, major projected losses fell from 11 to zero. With an exact genuine match missing from the reference, both versions still gave 11 potentially harmful previews. A preview is not an approved correction.

These are selected, simulated mixtures of measured light curves. They do not measure performance across a survey, improve every eclipse depth or establish an observer speed. [Read the paper](docs/Methods.pdf) for natural Kepler observations, definitions, controls and uncertainties.

## Project files

- [Software source and Windows instructions](app/README.md) · [Original source ZIP](docs/VariableNeighbourReview-4.5-RC2.zip)
- [How to test and contribute](CONTRIBUTING.md) · [Release notes](docs/Release-notes.md)
- [Lyons Astronomy project site](https://lyonsastronomy.github.io/variable-neighbour-review/) · [Paper in Markdown](docs/Methods.md)
- [MIT software licence](LICENSE.txt) · [Component and survey credits](THIRD_PARTY.md) · [Citation](CITATION.cff)

## Cite the software

Lyons, M. (2026). *Variable Neighbour Review* (Version 4.5-rc.2) [Computer software]. Zenodo. [10.5281/zenodo.25777509](https://doi.org/10.5281/zenodo.25777509)

[Download BibTeX](docs/VariableNeighbourReview-RC2.bib) · [Zenodo archive](https://zenodo.org/records/25777509) · [All versions](https://doi.org/10.5281/zenodo.25777508)

Use the version DOI above for analyses with RC2. Cite the survey data separately. The methodology paper is a review draft.

## About Lyons Astronomy

**Mark Lyons** · [ORCID iD 0009-0006-2009-8633](https://orcid.org/0009-0006-2009-8633)

Mark Lyons is an independent researcher and amateur astronomer based in Ireland. He studies eclipsing binary stars, particularly how light from nearby stars can change the apparent depth and timing of an eclipse. He developed Variable Neighbour Review to help observers work through large catalogues and recognise when a correction could erase genuine variability.

Lyons Astronomy is Mark’s independent project. Development and analysis were AI-assisted. The draft paper is supplied for review and citation. The MIT grant covers the original software and its documentation. External components and survey observations retain their own terms. No survey observations are bundled.
