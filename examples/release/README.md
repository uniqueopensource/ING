# Software release

Version 1.0 adds CSV export. The release editor now wants the notes to mention
UTF-8 encoding. The package itself has not changed.

Run these commands from the repository root with ING installed. Use fresh
output paths if you have already run the example.

```sh
ing snapshot examples/release/original.ing --root examples/release --out release.ing-snapshot.json
ing verify release.ing-snapshot.json
ing plan release.ing-snapshot.json examples/release/changed.ing --root examples/release
```

The plan exits with status 3. Expect these decisions:

| Task | Decision | Reason |
| --- | --- | --- |
| package | reuse | The package and build requirement are unchanged. |
| checksums | reuse | The package is unchanged and the recorded digest is present. |
| notes | redo | The new requirement and check call for UTF-8 in the notes. |
| announcement | redo | The announcement depends on the revised notes. |

All files are fictional. The package is a text fixture. The manifest checks
for the expected digest in the checksum list. ING does not build a package,
recalculate the release checksum, or publish an announcement.
