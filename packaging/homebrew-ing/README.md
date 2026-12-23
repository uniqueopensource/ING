# ING for Homebrew

Third-party tap recipe for the published ING v0.1.2 testing release. Not an official Homebrew Core formula.

Commands after this tap is published as `uniqueopensource/homebrew-ing`:

```sh
brew install uniqueopensource/ing/ing
ing --version
ing doctor
```

The formula installs the upstream SHA-256-pinned portable ZIP application and uses Homebrew's Python 3.13. The optional desktop UI additionally needs Tk support for the same Python runtime.

```sh
brew install python-tk@3.13
ing ui
```

Uninstall using `brew uninstall ing`. User documents remain in their original locations. The formula does not change ING source or version.

This tap recipe requires native Homebrew installation and testing before claiming tap availability.
