# ING CLI container

The Linux x86-64 container wraps the published `uniqueoss-ing==0.1.2` wheel. It has no
server, exposed port or task-execution runner. The desktop GUI is not included.
Select only the project directory you intend ING to inspect. The image does
not need network access. Keep the container filesystem and input mount read-only.
For portability, capture results by redirecting stdout into a user-selected new
file on the host. The container exports plans, not execution of project tasks.

Example (POSIX shell, from a directory containing an ING manifest):

```sh
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,source=$PWD,target=/work,readonly" \
  ghcr.io/uniqueopensource/ing:0.1.2 validate /work/original.ing
```

After publication and anonymous pull verification, this image will be available
at `ghcr.io/uniqueopensource/ing:0.1.2`. The qualification workflow tests the real
image using the bundled fictional monthly report. It publishes only if tests
pass. Docker Hub requires a separately authorized publisher; no Docker Hub
credentials are requested or stored by this workflow.

The pinned Python official image manifest digest and exact released wheel hash
are verified; pin updates require deliberate security review and another build.
Published beta; not claimed as independently audited production software.
