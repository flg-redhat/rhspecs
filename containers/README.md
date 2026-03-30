# Containers

Two container definitions coexist intentionally:

- `containers/rpm-build/Containerfile`
  - Purpose: build `rhspecs` RPM artifacts.
  - Output location inside container: `/root/rpmbuild/RPMS/noarch/`.
- `containers/runtime/Containerfile`
  - Purpose: run `rhspecs` in a minimal UBI runtime by installing a prebuilt RPM.

## Quick flow

```bash
# Run from repository root so build context includes packaging/, openspec/, etc.
podman build -f containers/rpm-build/Containerfile -t rhspecs:rpm-build .
cid="$(podman create rhspecs:rpm-build)"
mkdir -p build/rpms
podman cp "${cid}:/root/rpmbuild/RPMS/noarch/." build/rpms/
podman rm "${cid}"

cp build/rpms/rhspecs-*.noarch.rpm rhspecs.noarch.rpm
podman build -f containers/runtime/Containerfile \
  --build-arg RPM_FILE=rhspecs.noarch.rpm \
  -t rhspecs:runtime .
```

Run:

```bash
podman run --rm rhspecs:runtime --help
```
