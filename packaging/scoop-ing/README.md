# ING for Scoop

Third-party bucket recipe for the published ING v0.1.2 testing release. No official Scoop Main submission is implied.

After this bucket is published as `uniqueopensource/scoop-ing`, install from PowerShell with Scoop already set up:

```powershell
scoop bucket add uniqueoss-ing https://github.com/uniqueopensource/scoop-ing
scoop install uniqueoss-ing/ing
ing --version
ing doctor
```

The pinned portable release includes Windows launchers and optional Tk desktop UI. The manifest depends on Python from Scoop Main, and the optional UI needs a Python installation with Tk support. Run `ing ui` or use the ING shortcut if Tk is available.

Uninstall using `scoop uninstall ing`. User documents remain in their original locations. The recipe does not change the ING source or version.

This bucket recipe requires Windows Scoop installation and smoke testing before claiming bucket availability.
