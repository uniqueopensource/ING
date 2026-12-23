# ING native archive release prerequisites

**Status: HOLD (23 December 2026).** Five self-contained CLI candidate archives passed their functional qualification, but redistribution notices have not been qualified. Do not run the native archive publication workflow until these prerequisites are met. This is a technical inventory and release gate, not legal advice or a legal certification.

## Exact artifacts inspected

The GitHub Actions artifact ZIP digests matched the registry metadata. The inner archive digests matched their qualification reports. We inspected the existing archives and nested `base_library.zip` without executing their binaries.

| Target | Artifact ID | Archive SHA-256 |
| --- | --- | --- |
| Linux x64 | 17663704807 | `d9dcfc5eef70900e731bbbbfdb03f6d92919a45efd9783158d2da596922efda6` |
| Linux ARM64 | 17665830971 | `cb44da3be5f910a2b8fac994bd3bab5a5fb2e4d6551a780efb4ffc3638659eeb` |
| macOS x64 | 17664653042 | `715906aa00939b067ba722733ca73e2ed66564c58ae0e18ad859770f705dcb50` |
| macOS ARM64 | 17664849602 | `3dc3758050ce9a16b424030985b0422ca66e10feefc022654cf5119e6d50edf0` |
| Windows x64 | 17665900975 | `30ad6a9c31cbb99c901f3c96a94afcd1ad190a4648bcb1ed5ae9f632534d7543` |

The only top-level license identified in each archive is ING's Apache-2.0 license. No named license or notice files were found inside their nested standard-library ZIPs. Windows additionally contains Tk's `_tk_data/license.terms`; separate Tcl and CPython notice coverage was not established.

## Bundled runtime inventory

- All five: CPython 3.13 (Linux build runtime 3.13.18; macOS/Windows 3.13.17), Tcl/Tk, PyInstaller 6.22.3 bootloader, Python C extension modules and standard-library files. [Python licensing and third-party acknowledgements](https://docs.python.org/3.13/license.html) and [Tcl/Tk license](https://www.tcl-lang.org/software/tcltk/license.html) require exact redistribution notices. The [PyInstaller exception](https://pyinstaller.org/en/stable/license.html) allows generated binaries to use the application's license without requiring the PyInstaller license file, but dependency obligations still apply.
- Linux x64 and ARM64: additional `libX11`, `libXau`, `libXdmcp`, `libXext`, `libXft`, `libXrender`, `libXss`, Brotli common/decoder, libbsd, bzip2, OpenSSL crypto, Expat, libffi, fontconfig, FreeType, liblzma, libmd, libpng, libuuid and zlib libraries. File names/SONAMEs alone do not identify exact versions, origin packages or applicable redistribution conditions.
- macOS x64 and ARM64: Python framework, Tcl/Tk libraries, OpenSSL crypto and SSL dylibs, other compiled standard-library extensions. Framework and binary provenance and third-party source notices are not established.
- Windows x64: Python DLL and extension modules, OpenSSL crypto, libffi, zlib, Tcl/Tk, UCRT base, Visual C++ runtime and many API-MS runtime DLLs. [Microsoft's redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) requires applicable rights and redistributable binary provenance; a CI runner's installation alone does not establish the publisher's rights.

## Rebuild gate

1. Preserve the existing ING 0.1.2 wheel hash and source tag. Build new archives from that wheel on fresh supported runners; do not substitute unrelated packages or alter the application version.
2. Before bundling, record every original binary's exact package/version, origin path, SHA-256, runtime architecture and distribution source. On Linux map original libraries to the exact OS package using package ownership metadata; on macOS record official Python installer and framework origins; on Windows use the official redistributable source and confirm the publisher's applicable rights (or avoid bundling unsupported runtime binaries, document prerequisites and test accordingly).
3. Include the exact CPython license and third-party distribution notices; Tcl/Tk license notices from the exact bundled versions; and the exact notices for all other redistributed binaries. Preserve copyright and license terms. Where the specific license requires corresponding source or another redistribution mechanism, satisfy it before shipping. Avoid copying unrelated/newer license texts or assuming a SONAME establishes provenance. Record PyInstaller's applicable exception and bootloader provenance.
4. Add an archive-contained `THIRD_PARTY_NOTICES` directory and version/hash inventory. Automated checks must reject uncovered binary components. Review licensing provenance, including Microsoft-specific redistributable rights and any source-distribution obligations. Keep evidence and artifact hashes with the archive.
5. Re-run native smoke qualification on each finalized, newly hashed archive. Do not call it a signed installer, notarized app, clean-host qualified GUI or independently audited production software. Only then replace the publication workflow's pinned qualification run/artifact IDs, require an actual reviewed gate, and attach the new artifacts to the existing prerelease without replacing existing assets.

Existing public Python package, portable Python-dependent release, tested container and other independently verified distribution channels remain separate.
