# ING local Conda channel candidate

A proposed noarch Python recipe for the unchanged v0.1.2 testing release.
No channel or feedstock has been published.

With an approved local environment already containing rattler-build and conda:

```sh
rattler-build build --recipe recipe/recipe.yaml --variant-config variants.yaml --channel conda-forge --output-dir local-channel
conda index local-channel
conda create -n ing-local -c "file://$(pwd)/local-channel" -c conda-forge uniqueoss-ing=0.1.2
conda run -n ing-local ing --version
conda run -n ing-local ing doctor
conda run -n ing-local ing init --project conda-test --out example.ing
conda run -n ing-local ing validate example.ing
```

Install optional Tk support in the same environment before using the local graphical interface. The noarch recipe targets the command-line application; GUI must be checked per operating system and Python runtime. The local variants file pins the upstream minimum Python 3.10; conda-forge staged-recipes should use its managed minimum. Test on Linux, Windows and macOS and at the minimum and current supported Python versions.

Before submitting to conda-forge staged-recipes: run a real rattler-build build, lint the recipe against current rules, test the installed package, check whether an existing recipe or feedstock exists, and obtain explicit ongoing maintenance consent from the proposed listed account. Confirm the recipient channel accepts the beta/testing release.
