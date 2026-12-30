# Protecting eclipses in crowded fields

Mark Lyons · [ORCID iD 0009-0006-2009-8633](https://orcid.org/0009-0006-2009-8633) · Independent researcher, Ireland · Variable Neighbour Review 4.5 RC2 · Scientific review draft

A neighbouring binary can imprint its eclipses on a target light curve. We ask when partial subtraction preserves intrinsic variability. Among 29 evaluable Kepler pairs, Versions 4.4 and 4.5 of Variable Neighbour Review each gave ten useful previews at 1.5% added root-mean-square (RMS) variability. When the reference missed an equal genuine component offset by 0.01 cycle, major projected losses fell from eleven to zero. At an exact match, both versions still proposed eleven harmful corrections. Two quarters of real pixel data favour a nearby source for the periodic light in KIC 4356766. These results support supervised assessment but do not establish safe automated subtraction.

## A supervised subtraction rule

Aperture photometry can include more than one variable source. Time-series tools such as [VARTOOLS](https://arxiv.org/abs/1605.06811) support blend investigations. [Higgins & Bell](https://arxiv.org/abs/2204.06020) locate periodic variability in TESS pixels. Here we evaluate a different decision. How much of a shared signal can we subtract without suppressing a real target eclipse? We make no priority claim for harmonic fitting or localisation.

For a proposed binary neighbour, convert magnitudes m to relative flux 10 raised to −0.4(m − median m). Fit the neighbour with 16 Fourier harmonics at its supplied period and discard the intercept to obtain template z. Outside ±0.13 cycle of both expected target minima, fit a constant and three target harmonics with and without a scaled z. Reject unresolved harmonic overlaps. At least 25 observing days must contribute to each time split.

Train on the early part of the series, splitting at the 65th percentile of integer observing days. Fits use six iteratively reweighted least-squares steps with an error floor in quadrature of 0.01 mag and inverse day counts in the target weights. Compare later weighted RMS errors. The test gain is one minus their ratio. A stable positive response, distinct waveforms, a reverse-direction check, adequate primary coverage and a positive remaining depth are required.

The lag check fits a ten-harmonic template and its phase derivative outside eclipse. It estimates the shift from the derivative-to-template coefficient ratio and propagates day-clustered regression uncertainty including a common neighbour-phase term. A noisy or shifted signal can block a preview. This local approximation cannot account for every evolving eclipse.

For a resolved reference, let C be its projection on the neighbour template after fitting 12 target harmonics, s its day-clustered standard error and m₀ a lower bound on its response to genuine variability. Reserve max(0, C + 1.645s) / m₀ from the full proposed amplitude. Block reference corrections if s exceeds 0.25 percentage point or at most 0.5 point remains. A matching main eclipse cannot establish response to every other waveform.

In 4.5 the reference-only lower-gain route requires a single band, a consistent reference and a full-curve absolute phase lag plus 1.645 errors below 0.006 cycle. Its post-reserve proposal must be at most 2 percentage points before the 40% cap. Without a reference the binary preview is halved. With a reference, either fitted lag above twice its error in absolute value limits subtraction to half the full amplitude. The stricter applicable limit prevails. The numerical cuts are design choices, not physical constants.

## Constructing the Kepler sample

We used NASA Kepler simple aperture photometry and target pixels from [MAST](https://archive.stsci.edu/missions-and-data/kepler). The comparison used the released 4.4 and 4.5 RC1 algorithms. RC2 adds an export safeguard and records independent evidence. The decision rules are unchanged. This is a separate survey test by the developers. We have no independent observer decisions.

For binary neighbours the standard test requires a scatter improvement above 15% on later nights. Both releases veto timing warnings and require an absolute outside-eclipse lag plus 1.64 estimated errors below 0.008 cycle. Version 4.5 can consider gains above 5% with strong reference support. That route caps removal at 40% of the fitted amplitude. Missing references or small but significant lags can limit subtraction to half. The preceding page gives the reference reserve and limits.

From [Kirk et al. (2016)](https://arxiv.org/abs/1512.08830) we drew 100 distinct systems in 50 artificial pairs with seed 450715. We excluded listed false positives and prior pixel identifiers in the selection script. Periods were 1.1–5 days, magnitudes 12–15 and morphology between 0 and 0.59. Nineteen pairs lacked at least one requested file. Two more failed harmonic separation. Both versions evaluated the same 29 pairs in eight scenarios. The restriction to usable systems matters.

We retained good-quality measurements from quarters 6, 10 and 14, divided each series by eight-day block medians and used every fourth target cadence. We held out about 42% of integer days as a target reference. Even donor samples supplied the added flux by interpolation over gaps shorter than 0.07 day. A disjoint subset of odd samples supplied the neighbour curve. We fixed the secondary phase at 0.5 and entered a simulated separation of 5 arcsec.

Added leakage had exactly 1.5% sampled rms relative to normalised flux. It includes measured donor noise and residual systematics. The target truth is its original measured curve plus any assigned genuine component. Neither the 1.5% scale nor the simulated proximity describes a naturally blended pair.

## Recovery and damage in paired tests

A useful preview reduces rms error against the known target by at least 25%. A major loss is a positive projection of the target minus preview onto the genuine waveform exceeding half its injected amplitude. This is a net deficit. Residual contamination can conceal genuine loss. Holds retain the original. Each row has 29 paired cases. Arrows run from 4.4 to 4.5.

|Scenario|Eligible|Useful|Halved|Worse rms|Major losses|
|---|---|---|---|---|---|
|Pure leakage|11 → 11|10 → 10|7 → 5|0 → 0|–|
|Mixed, 0.01 cycle|12 → 12|0 → 9|0 → 6|6 → 0|11 → 0|
|Mixed, exact|10 → 10|1 → 2|0 → 1|2 → 1|5 → 4|
|Genuine, exact|11 → 11|–|–|11 → 11|8 → 6|
|Genuine, shifted|0 → 0|–|–|0 → 0|0 → 0|
|Blank|0 → 0|–|–|0 → 0|–|

The pure result was 34.5% useful among evaluable pairs and 20% among attempts. The earlier internal OGLE comparison (21 to 24 useful previews among 95 pairs) did not replicate. Average pure error over all 29 rose from 1.171 to 1.204 percentage points (pp). In both versions three eligible pure previews worsened primary depth. The largest increase for 4.5 was 0.093 pp, comparing the ±0.03-cycle core with the out-of-eclipse mean.

In the shifted mixture, mean error fell from 1.492 to 1.181 pp and depth worsened in three previews versus six. We added an equal-rms genuine component from a 16-harmonic fit advanced by 0.01 cycle. The exact mixture doubles the same measured waveform. These scenarios also differ in noise and shape. They do not isolate phase alone.

All scenarios in the table use a reference missing the added genuine mode, violating the stated 0.5 response floor when that mode exists. With full reference response, both versions withheld all 29 shifted mixtures and all 29 exact genuine-only cases. This protects genuine variability at a cost in sensitivity.

## Locating variable light in real apertures

From [Abdul-Masih et al. (2016)](https://arxiv.org/abs/1602.05932) we selected all 21 records with original primary eclipse depth between 2% and 10%. Some of these stars appeared in earlier internal work. We used different quarters here. Seven lacked quarter 6 and another lacked both later quarters. In 13 systems we measured 26 later observations. This enriched sample cannot give a survey prevalence.

We summed pixels in each mission optimal aperture, removed eight-day pixel medians and used quarter 6 to select a repeat frequency. We refined a Lomb–Scargle peak and its half-frequency using ten harmonics. We refitted amplitudes in quarters 10 and 14 independently. The tabulated rms is the harmonic coefficient norm divided by √2 and by median aperture flux. A repeat frequency can be a harmonic of the binary orbit.

|Target KIC|Q10 rms|Q14 rms|Pixels*|Target Δ*|Neighbour Δ*|
|---|---|---|---|---|---|
|4356766|1.581%|1.570%|4 / 4|0.97 / 0.95|0.07 / 0.08|
|2571439|1.698%|1.647%|6 / 9|0.14 / 0.14|0.74 / 0.74|
|8302302|1.469%|0.760%|4 / 2|1.24 / 1.22|0.25 / 0.28|

*Quarter 10 / 14. Distances in pixels compare the positive projected variable-light centroid with the two Kepler Input Catalog positions transformed by the image world coordinate system. They are descriptive and subject to blending and truncation. Five observations lay inside the specified 1.2–1.8 pp window. Repeating the test with 4, 8 and 16 day baselines, a half-frequency alternative and sampled rms below the nominal Nyquist limit retained the same five.

KIC 4356766 offers the strongest evidence for contamination near 1.5%. The signal favoured KIC 4356771 twice. For KIC 2571439 the centroid lay near the target despite the published association. In a diagnostic call with target-period calibration disabled, the spatial module returned a conflict there and inconclusive support for the others. These are measurements of periodic light in the aperture. An uncontaminated target depth remains unknown.

## A reduction in scatter can mislead

We fitted a least-squares scale factor between the harmonic coefficients of the outside-pixel sum and the optimal aperture, using only the first half of quarter 10. We then subtracted that scaled outside flux in the remaining half and in quarter 14. This diagnostic is separate from application exports.

For KIC 4356766 the fitted periodic rms fell from 1.841% to 0.299% in the test half and from 1.570% to 0.172% in quarter 14. For KIC 8302302 the quarter 14 value rose from 0.760% to 1.438%. The optimal aperture changed from four to two pixels. A coefficient measured in another quarter need not transfer.

We explored 14 other available quarters on the same three systems. A fixed quarter 10 coefficient worsened the later-half amplitude in two observations. Estimating a new coefficient on the first half of each quarter reduced the later amplitude in all 14. This does not distinguish the origin of the light. The experiment reuses the same systems and the outcome is measured at the fitted frequency.

A negative control makes the problem concrete. We repeated the within-quarter calculation at the catalogue periods of 12 other eclipsing binaries. Eleven projected centroids fell within 0.2 pixel of the target. In each of these 11, the experimental subtraction reduced the measured signal by more than half. At KIC 9098590 the centroid was 0.029 pixel from the target and rms fell from 1.337% to 0.085%. This is consistent with subtracting a genuine eclipse seen in the wings of the target image.

The controls are target-centred candidates, without definitive component labels. The extra observations and controls were exploratory. We have not incorporated this subtraction into the release.

## The exact-match ambiguity

Let the observed shared amplitude be Y = I + L, where I belongs to the target and L is leakage. The cases (I, L) = (0, 1.5) and (1.5, 0), in percentage points, have identical observations when the reference misses I. In all 29 evaluable pairs we verified identical input hashes and numerical outputs under these two assignments. Both versions offered the same 11 previews. Every one harmed the target under the genuine-only assignment.

A second measurement Z = aI + bL gives L = (aY − Z) / (a − b) when the responses differ and are known. With a = b there is no independent information. Small response differences amplify measurement and calibration errors. A matching main eclipse cannot establish a for a different mode.

We tested this relation on 31 complete pairs before the application's harmonic veto. The test used the known injected template and projected residuals from disjoint days. The two responses are hypothetical. This favourable calculation is separate from both real-aperture validation and production software.

|Assumed b|Actual b|Actual a|Pure error|Mixed error|Genuine error|
|---|---|---|---|---|---|
|0.2|0.2|1.0|0.010|0.010|0.010|
|0.9|0.9|1.0|0.081|0.081|0.081|
|0.2|0.4|1.0|0.375|0.375|0.010|
|0.2|0.2|0.0|0.010|1.875|1.875|

Values are median absolute leakage errors in pp, assuming a = 1 throughout. The final row misses the genuine variation in the second measurement. Its error exceeded 0.75 pp in all 31 genuine-only tests. A second aperture alone is insufficient.

Version 4.5 RC2 asks for independent evidence before a provisional export. It cannot verify the observer's statement. Withhold correction if the source remains ambiguous. This intervention has yet to be tested by independent observers.

## Uncertainty and limits on inference

The comparison is paired. Eligibility was identical across all 232 Kepler scenario runs per version. The reduction in projected damage came from limiting subtraction. No pure case gained eligibility. The 25% recovery cutoff follows the earlier OGLE audit. Halving the error is a stricter secondary endpoint, on which fewer pure cases succeeded in 4.5.

Among 29 evaluable pairs the useful fraction was 34.5% (95% Wilson interval 19.9–52.7%). Zero major losses in one shifted mixture still gives a Wilson upper endpoint of 11.7%. These intervals assume independent pairs and are descriptive for this selected panel. Scenarios reuse the same stars.

We resampled whole pairs with replacement 50,000 times within each scenario, retaining holds. The mean paired change in RMS error (4.5 minus 4.4) was −0.311 percentage point in the shifted mixture, with a percentile 95% interval of −0.470 to −0.165. For pure leakage it was +0.033 (0.000 to +0.083). These exploratory intervals omit selection, stellar population and calibration uncertainty. They do not address whether a user will approve a preview.

The 0.01-cycle signal is imposed, not a population model. A projected deficit can hide distortions orthogonal to the template. Independent, contemporaneous component light curves with measured transfer remain the strongest missing test. Until then, keep the original whenever both stars can contribute.

Data and credit. We thank the NASA Kepler mission and the Mikulski Archive for Space Telescopes at STScI. NASA’s Science Mission Directorate funded Kepler. We used VizieR catalogues [J/AJ/151/68](https://vizier.cds.unistra.fr/viz-bin/VizieR?-source=J/AJ/151/68) and [J/AJ/151/101](https://vizier.cds.unistra.fr/viz-bin/VizieR?-source=J/AJ/151/101), and Kepler Input Catalog positions. Survey products retain their original terms.

Related work. [Hartman & Bakos (2016), VARTOOLS](https://arxiv.org/abs/1605.06811) and [Higgins & Bell (2023), TESS localisation](https://doi.org/10.3847/1538-3881/acb20c) provide context. Neither is used as a correction comparator in this panel.

Software. Lyons, M. (2026). Variable Neighbour Review (Version 4.5-rc.2) [Computer software]. Zenodo. [10.5281/zenodo.25777509](https://doi.org/10.5281/zenodo.25777509). The archive preserves the MIT-licensed release, including code, tests and synthetic examples. The case tables, offline audit and acquisition instructions are in a separate review package.

Analysis used Python 3.15.3, NumPy 2.5.5, SciPy 1.18.1 and Astropy 8.0.3. AI tools assisted with software, analysis and drafting. Testing was internal.
