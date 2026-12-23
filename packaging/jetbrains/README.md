# UniqueOSS ING Manifest – JetBrains plugin candidate

This development candidate gives explicitly opened `.ing` files the IDE's JSON syntax and completion support with a bundled local ING 1 manifest schema. It is a new schema-only IDE integration, **not a released JetBrains Marketplace plugin**.

- No task execution, shell commands, project scans, artifact reads, network calls, telemetry, credential access or file writes initiated by this plugin.
- The IDE may index files or perform other activities under its own settings. This plugin contributes only a file type and schema for ING documents; it does not claim to restrict the IDE's unrelated behavior.
- The schema is the exact resource from the published `uniqueoss-ing==0.1.2` wheel (SHA-256 `f48163307302a6386db11196866b06b0d1dabfc4457db69924554188f0e2c9c0`). It performs structural JSON checks only; actual ING CLI validation additionally checks portable paths, unique references, dependency cycles and other graph semantics.
- The provider returns no remote schema URL; all schema references are local fragments.

## Proposed target and qualification

Official JetBrains release metadata confirms IDEA 2026.2.7 (262.13339.17) and 2026.3.2 (263.9005.84). Java 25 is required for these branches. Public Java API signatures used in the two small classes were compared against both exact upstream source tags. No build claim is made until the following gates pass:

1. Install a verified JDK 25 and Gradle 9.2.1. The Gradle release checksum is `72f44c9f8ebcb1af43838f45ee5c4aa9c5444898b3468ab3f4af7b6076c5bc3f`; the IntelliJ build plugin is fixed to 2.20.1.
2. In an isolated checkout, enter `packaging/jetbrains`, then run `sha256sum --check SCHEMA.sha256` and `gradle --no-daemon test buildPlugin verifyPluginProjectConfiguration verifyPluginStructure verifyPlugin`. The test suite uses a real IntelliJ platform fixture; the manual GitHub workflow retains the unsigned candidate and the reports only after successful build/test/verification. Plugin Verifier is configured to 1.411 and to the two specified IDEA builds. No verifier findings are suppressed. Inspect actual version resolution and verdicts.
3. Run the actual IDE on each claimed target using the produced ZIP via **Install Plugin from Disk**. Open synthetic `fixture.ing` JSON: confirm association, syntax, built-in schema name, property completion, invalid format/type warning, and that opening ordinary `.json` files is unaffected. Test disabling/uninstalling the plugin and verify no outbound requests or changes to the sample files attributable to the plugin. Windows/macOS native IDE UI checks still require corresponding IDE environments; no universal IDE compatibility is claimed.
4. Review output archive and notices; the plugin does not redistribute IntelliJ itself or any ING executable. Prepare signing with an owner-controlled, appropriately scoped signing key (do not expose the private key). Publish no unsigned/unqualified archive.
5. The first JetBrains Marketplace submission is manual: vendor/account authorization and acceptance of the JetBrains Marketplace Developer Agreement, correct listing metadata, source license/link, signed verified ZIP, approval review. Do not claim the plugin is listed before marketplace acceptance.

The cloud executor currently has Java 21 runtime only, no Gradle, JDK 25 compiler or native IDEA installation; source/resource/XML checks are feasible locally, but actual build and IDE tests remain pending. This project is an isolated qualification candidate in the ING source tree. No Marketplace submission has occurred.

## Official references

- [File type registration](https://plugins.jetbrains.com/docs/intellij/registering-file-type.html)
- [Build ranges and Java requirements](https://plugins.jetbrains.com/docs/intellij/build-number-ranges.html)
- [Gradle plugin](https://plugins.jetbrains.com/docs/intellij/tools-intellij-platform-gradle-plugin.html)
- [JSON plugin dependency](https://plugins.jetbrains.com/docs/intellij/plugin-dependencies.html)
- [JSON schema extension points](https://plugins.jetbrains.com/docs/intellij/intellij-community-plugins-extension-point-list.html)
- [Testing in the actual IntelliJ Platform](https://plugins.jetbrains.com/docs/intellij/tests-and-fixtures.html)
- [Plugin Verifier](https://plugins.jetbrains.com/docs/intellij/verifying-plugin-compatibility.html)
- [Publishing and signing](https://plugins.jetbrains.com/docs/intellij/publishing-plugin.html)
- [Developer Agreement and first upload](https://plugins.jetbrains.com/docs/marketplace/uploading-a-new-plugin.html)

Apache-2.0; see LICENSE. Official original ING source: https://github.com/uniqueopensource/ING/releases/tag/v0.1.2.
