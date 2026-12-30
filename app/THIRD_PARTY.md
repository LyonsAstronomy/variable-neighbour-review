# Credits and separate terms

The original application licence is in LICENSE.txt. The public setup downloads the official runtime and packages directly to the user’s computer. Neither public archive embeds Python, library wheels, survey photometry, catalogues, fonts or third-party research programs. Windows and .NET are supplied by the user. Python and its bundled components have [their own notices](https://docs.python.org/3/license.html).

## Dependencies obtained during setup or first use

Exact versions and Windows wheel SHA-256 values appear in requirements.txt. Each package retains its own terms. See the installed runtime/Lib or .venv/Lib/site-packages/*.dist-info notice files and the respective PyPI projects. The following summaries cannot replace component notices, especially for native numerical libraries, time data and fonts.

- Astropy, astropy-iers-data, contourpy, cycler, kiwisolver, pyerfa, python-dateutil and SciPy use BSD-style terms at project level.
- FontTools, pyparsing and PyYAML use MIT. Pillow uses MIT-CMU.
- Matplotlib has its own PSF-derived licence and separate component notices.
- NumPy's wheel lists BSD-3-Clause, 0BSD, MIT, Zlib and CC0-1.0.
- Packaging offers Apache-2.0 or BSD-2-Clause. tzdata lists Apache-2.0 for the package.

## OGLE

Credit the OGLE Collaboration and cite the appropriate catalogue papers in work using the optional downloads. Consult the respective survey READMEs for current guidance. This package grants no rights over downloaded files. Check permission separately before sharing extracted or derived tables.

- OGLE-III SMC [Pawlak et al.](https://arxiv.org/abs/1310.3272) • [archive](https://www.astrouw.edu.pl/ogle/ogle3/OIII-CVS/smc/ecl/README)
- OGLE-III LMC [Graczyk et al.](https://arxiv.org/abs/1108.0446) • [archive](https://www.astrouw.edu.pl/ogle/ogle3/OIII-CVS/lmc/ecl/README)
- OGLE collection [Głowacki et al.](https://arxiv.org/abs/2503.15596) • [SMC](https://www.astrouw.edu.pl/ogle/ogle4/OCVS/smc/ecl/README) • [LMC](https://www.astrouw.edu.pl/ogle/ogle4/OCVS/lmc/ecl/README)

archive-links.csv records the 12 URLs and checksums. The helper links identifiers and epochs and selects 10 < I < 23 with 0 < uncertainty < 0.15 mag. The real tutorial numbers are independent calculations on the linked I-band data. Synthetic practice uses an artificial sky location, random sampling and made-up orbital elements. No survey endorsement is implied.
