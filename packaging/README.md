# RPM packaging

This directory contains packaging assets to install `rhspecs` to `/usr/local/bin`.
It also includes a tested dependency lock file:

- `packaging/requirements-openapi-locked.txt`

RPM installs apply this lock via `--constraint` so builds do not resolve across
all historical package versions.

## Build RPM locally

```bash
VERSION=0.1.0
mkdir -p ~/rpmbuild/{BUILD,RPMS,SOURCES,SPECS,SRPMS}
tar -czf ~/rpmbuild/SOURCES/rhspecs-${VERSION}.tar.gz --transform "s,^,rhspecs-${VERSION}/," \
  pyproject.toml README.md bin/ openspec/ docs/ examples/ tests/ packaging/
cp packaging/rhspecs.spec ~/rpmbuild/SPECS/
rpmbuild -bb ~/rpmbuild/SPECS/rhspecs.spec
```

Resulting package:

- `~/rpmbuild/RPMS/noarch/rhspecs-${VERSION}-1*.noarch.rpm`

## Install RPM

```bash
sudo rpm -Uvh ~/rpmbuild/RPMS/noarch/rhspecs-${VERSION}-1*.noarch.rpm
```

Installed paths:

- `/usr/local/bin/rhspecs`
- `/usr/local/bin/openspec`
- `/usr/local/lib/python3*/site-packages/` (openspec + Python deps)
