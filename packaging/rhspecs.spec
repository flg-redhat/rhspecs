Name:           rhspecs
Version:        0.1.0
Release:        1%{?dist}
Summary:        OpenSpec CLI toolkit and rhspecs wrapper

License:        MIT
URL:            https://github.com/example/rhspecs
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  python3
BuildRequires:  python3-pip
BuildRequires:  coreutils

Requires:       python3
Requires:       bash

%description
rhspecs packages the OpenSpec Python toolkit for software specifications and
installs a stable wrapper binary at /usr/local/bin/rhspecs.

This package intentionally installs under /usr/local to align with environments
that expect locally managed tooling in /usr/local/bin.

%prep
%autosetup -n %{name}-%{version}

%build
# No build step required.

%install
# Install rhspecs and runtime deps under /usr/local.
python3 -m pip install \
  --prefix /usr/local \
  --root %{buildroot} \
  --no-cache-dir \
  --constraint packaging/requirements-openapi-locked.txt \
  .[openapi]

# Install wrapper to required location.
install -Dpm0755 bin/rhspecs %{buildroot}/usr/local/bin/rhspecs

%files
%doc README.md
/usr/local/bin/rhspecs
/usr/local/bin/openspec
/usr/local/lib/python3*/site-packages/*

%changelog
* Wed Mar 25 2026 OpenSpec Maintainers <maintainers@example.com> - 0.1.0-1
- Initial RPM packaging for rhspecs with /usr/local/bin install target.
