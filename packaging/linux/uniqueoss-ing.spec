Name:           uniqueoss-ing
Version:        0.1.2
Release:        1%{?dist}
Summary:        Local requirement graphs and change-impact planning
License:        Apache-2.0
URL:            https://github.com/uniqueopensource/ING
Source0:        https://github.com/uniqueopensource/ING/releases/download/v%{version}/ING-Portable.zip
Source1:        ing-launcher
BuildArch:      noarch
BuildRequires:  unzip
BuildRequires:  coreutils
BuildRequires:  python3 >= 3.10
Requires:       python3 >= 3.10
Recommends:     python3-tkinter
%description
ING identifies which declared local work can be reused, redone, or reviewed
after requirements or inputs change. Its optional graphical interface requires
Tkinter and a display. No runtime network account or service is needed.

%prep
printf '%%s  %%s\n' d42e8c1e35a55ee8f199d35c2620831333a6f839555dae859f8f592a2a13265c "%{SOURCE0}" | sha256sum -c -
%setup -q -c

%build
# The verified upstream portable Python zipapp is architecture-independent.

%install
install -Dpm 644 ing.pyz %{buildroot}%{_datadir}/%{name}/ing.pyz
install -Dpm 755 %{SOURCE1} %{buildroot}%{_bindir}/ing

%check
test "$(%{buildroot}%{_bindir}/ing --version)" = "ING %{version}"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
%{buildroot}%{_bindir}/ing init --project rpm-test --out "$work/work.ing"
%{buildroot}%{_bindir}/ing validate "$work/work.ing"

%files
%license LICENSE
%doc README.md QUALIFICATION.md SECURITY.md examples/
%{_bindir}/ing
%dir %{_datadir}/%{name}
%{_datadir}/%{name}/ing.pyz
