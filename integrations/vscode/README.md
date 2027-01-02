# ING for Visual Studio Code

Edit ING requirement graphs using local JSON syntax highlighting, completion and editor schema hints. Choose an ING manifest, snapshot or plan with **ING: Inspect Local Evidence**, or deliberately open a saved local file and invoke **ING: Inspect Active Saved File**, to view a small structural summary without running ING.

- `.ing` files use the bundled manifest schema.
- For optional editor hints, name exported evidence `*.ing-snapshot.json` or `*.ing-plan.json`.
- Each inspection command reads only the selected saved regular local file, no larger than 1 MiB; unsaved documents are rejected.
- Open a saved local plan and run **ING: Show Plan Tasks**. Search by title, output path or reason. The picker groups tasks by redo, review and reuse and follows the editor theme.
- Select a task to open its output as text. Save the plan in the project root so relative paths resolve from that folder. Only regular files below it can open. Missing outputs and symbolic links are rejected. Cancel the picker to read no outputs.
- The extension does not execute project commands, scan folders, change user files or send data anywhere.
- Structural summaries are **not** ING runtime validation, checksum verification, plan recomputation or authenticity checks. The optional editor schemas also do not replace runtime checks.
- Desktop editor only. No browser/virtual-workspace support. VS Code's own JSON language service may have separately configured schema behavior.

This candidate targets the ING 0.1.2 public release. It is not yet a marketplace listing or qualified production release.

[ING documentation](https://github.com/uniqueopensource/ING/releases/tag/v0.1.2) · [Source and issues](https://github.com/uniqueopensource/ING) . Schema provenance is included in SCHEMA-PROVENANCE.md.
