# ING 0.1.1 / SheetReview 0.1.0 acceptance experiment
Run in an isolated environment with the ING 0.1.1 wheel,
the published SheetReview wheel (checked against the SHA-256 in requirements.txt),
and openpyxl 3.1.5. Use a fresh, nonexistent output directory:
```
python acceptance.py fresh-experiment
```
The harness prepares fictional CSV rows; no customer files or service access.
It rebuilds selected local output files itself, rather than granting ING execution
authority. It tests semantic equivalence to a full clean rebuild, missing input
review, and the documented limitation of incomplete dependency declarations.
All assertions passed on Linux/Python 3.12 on 2026-12-23. One measured run is
recorded in result.json, not a general performance claim.
Distribution name in the original wheel: uniqueoss-ing (version 0.1.1).
PyPI's unrelated ing project already exists; never install it as this product.
The distinct name was not found by pip index at the time of the check; this is
not name reservation, trademark clearance or approval to publish.
