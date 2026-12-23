# Example: monthly order report

The files here are intentionally fictional, locally produced inputs and outputs.
Original requirement: count all orders (6000 cents). Updated requirement:
count only active orders (4000 cents). The two user-edited rules and expected
checks are explicit in the two manifests; ING does not guess business logic.

From the repository root after installing the package:

```bash
ing snapshot examples/report/original.ing --root examples/report --out baseline.ing-snapshot.json
ing verify baseline.ing-snapshot.json
ing plan baseline.ing-snapshot.json examples/report/changed.ing --root examples/report --format html --out review.ing-plan.html
```

The expected plan: reuse validated records and data validation; redo order total
and report summary. Exit status 3 is intentional. Outputs are never mutated by
ING. A human or separately approved workflow produces the revised outputs before
capturing a new baseline. Do not create a new baseline from stale artifacts
without checking that the new requirements are satisfied.
