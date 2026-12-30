# Variable Neighbour Review 4.5 RC2

Version 4.5 review guide
------------------------
Choose Quick start in Campaign review. Try example uses generated data. A good fit, reduced scatter or a missing signal in one reference cannot establish contamination. The approval dialog asks for independent evidence, such as a resolved variable-light measurement with a verified aperture. Cancel if unsure. The software records your answer but cannot verify it. Use Save assessment when attribution is uncertain. Reports can include local paths and your notes. Review before sharing.

Keep one workflow. Start a new catalogue CSV. Version 4.5 keeps the timing checks. With no resolved target reference an EB preview subtracts only half the fitted signal. A measurable lag can also limit removal even when a reference exists. Expect residual leakage. Do not apply a second pass.

For a lower-gain EB candidate supply an independent same-filter resolved target light curve and a defensible lower bound on its response to every relevant signal. Never guess a value or use the blended curve as its own reference. The single-band reference route needs more than 5% test improvement and strong timing agreement. It removes at most 40% of the fitted waveform. Other evidence checks still apply. If the reference could miss a genuine variation or both stars could contribute, save only the assessment. Even a perfect phase match can be genuine. Compare older results separately and never choose a version to unlock export.

Use Run catalogue and select Weak signal in the filter for repeated variations below the normal correction standard. These entries are review only. Check both raw curves and an independent measurement. The early and late scores compare template direction on separate nights. They are not probabilities. Small leakage may remain invisible.

Open the observation to see which safeguard failed and how far the measured value was from its limit. A possible timing offset, offset or drift now blocks correction. Verify the time origin, both minima and observation era before refitting. Do not select an epoch solely to unlock export. Binary previews also require absolute neighbour phase lag plus 1.64 times its estimated error below 0.008 cycles. This is a conservative screening rule. Identical intrinsic and contaminating signals remain indistinguishable by this test.

An assessment can be saved on a hold. A provisional copy still requires individual verification and written approval. Preserve raw files. A clean screen does not prove a clean light curve. Genuine signals can survive the timing checks and then be wrongly subtracted. Do not approve a copy unless you have independently excluded a mixture. Start a new output CSV for 4.5. Keep older results for comparison.


Free supervised research software for screening many variable-star light curves, grouping observations of nearby stars and checking proposed corrections. The operator makes the scientific decision. Keep original measurements and independent backups.

## Windows first run

**Windows installer** — Run the setup EXE on x64 Windows with .NET Framework 4.8 and internet access. Check SHA256.txt first. No preinstalled Python or administrator privileges are required. Setup downloads the official private Python runtime and the 16 hash-pinned libraries. Allow several minutes. Use the desktop shortcut after setup. The original software and documentation are MIT licensed, copyright 2026 Mark Lyons. Dependencies retain their own licences.

**Source ZIP** — For users who prefer to provide Python themselves.

1. Install standard [CPython 3.15 x64](https://www.python.org/downloads/windows/) with Tk, pip, venv and the Python launcher. Use the regular build. This candidate targets 64-bit Windows on Intel or AMD.
2. Extract the entire source ZIP to a short, writable, new folder. Verify SHA-256 against a trusted copy before running. Follow your organisation's rules for unsigned software. The setup requires Windows .NET Framework with ZIP support.
3. Run Open.cmd or use the installed desktop shortcut. Enter y to install the pinned packages from PyPI into .venv once. Keep the console open while using the app. If installation stops, read the error and check Python, disk space and network access. No paid account or service is required.
4. Choose **Quick start** for the three synthetic cases or open Tutorial.html. Practice is generated locally. The app works offline after dependency installation. Get OGLE.cmd is optional and downloads survey inputs directly to build the historical comparison. No light curves need to be uploaded.
5. For your own data see Guide.txt. Use fresh output filenames outside the application folder. Only use trusted files and keep light curves, downloaded tables and reports private unless you have permission to share them.

Setup installs in %LOCALAPPDATA%\Variable Neighbour Review 4.5 RC2. Back up work before removing that folder and its shortcut. Portable users can remove the extracted copy after saving their work. Do not copy a used installation to distribute it.

## Credits and scope

Mark Lyons, Ireland. AI-assisted development. See LICENSE.txt for original software and THIRD_PARTY.md for dependencies and survey references. This release candidate is unsigned and has no independent observer usability certification. A warning is a reason to inspect the data. A quiet screen cannot exclude contamination.

Only run the app via its shortcut or Open.cmd. Private runtime scripts are not general-purpose command-line tools. Do not redistribute an installed folder. Keep the included licence and third-party notices.
