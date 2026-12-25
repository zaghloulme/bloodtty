%global debug_package %{nil}
%{!?bloodtty_version:%global bloodtty_version 1.0.2}

Name:           bloodtty
Version:        %{bloodtty_version}
Release:        1%{?dist}
Summary:        A fast, native terminal emulator written in Blood
License:        MIT
URL:            https://github.com/zaghloulme/bloodtty
Source0:        Bloodtty-%{version}-linux-x86_64.tar.gz
BuildArch:      x86_64
ExclusiveArch:  x86_64

Requires:       glibc >= 2.35
Requires:       libgcc
Requires:       wayland
Requires:       libxkbcommon
Requires:       libxcb
Requires:       fontconfig
Requires:       freetype
Requires:       harfbuzz
Requires:       dbus-libs
Requires:       vulkan-loader
Recommends:     mesa-vulkan-drivers

%description
Bloodtty is a GPU-accelerated terminal emulator with tabs, splits,
compatible themes and configuration, and SSH terminfo support.
It bundles libwgpu_native.so and the bundled documentation resource.

%prep
%setup -q -n Bloodtty-%{version}-linux-x86_64

%build
:

%install
rm -rf %{buildroot}
install -d %{buildroot}%{_libdir}/bloodtty/libexec
install -m 0755 libexec/bloodtty %{buildroot}%{_libdir}/bloodtty/libexec/bloodtty
install -m 0755 libexec/bloodtty-gui %{buildroot}%{_libdir}/bloodtty/libexec/bloodtty-gui
install -m 0644 libwgpu_native.so %{buildroot}%{_libdir}/bloodtty/libwgpu_native.so
install -m 0644 ghostty_docs.z %{buildroot}%{_libdir}/bloodtty/ghostty_docs.z
install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/bloodtty <<EOF
#!/bin/sh
export LD_LIBRARY_PATH="%{_libdir}/bloodtty\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="%{_libdir}/bloodtty"
exec %{_libdir}/bloodtty/libexec/bloodtty "\$@"
EOF
cat > %{buildroot}%{_bindir}/bloodtty-gui <<EOF
#!/bin/sh
export LD_LIBRARY_PATH="%{_libdir}/bloodtty\${LD_LIBRARY_PATH:+:\$LD_LIBRARY_PATH}"
export BLOODTTY_RESOURCES_DIR="%{_libdir}/bloodtty"
exec %{_libdir}/bloodtty/libexec/bloodtty-gui "\$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/bloodtty %{buildroot}%{_bindir}/bloodtty-gui
install -d %{buildroot}%{_datadir}/applications
cat > %{buildroot}%{_datadir}/applications/bloodtty.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Bloodtty
GenericName=Terminal
Comment=A fast, native terminal emulator written in Blood
Exec=/usr/bin/bloodtty-gui
Icon=bloodtty
Terminal=false
Categories=System;TerminalEmulator;
StartupNotify=true
StartupWMClass=bloodtty
EOF
install -d %{buildroot}%{_datadir}/icons/hicolor
cp -R share/icons/hicolor/. %{buildroot}%{_datadir}/icons/hicolor/

%files
%defattr(-,root,root,-)
%{_bindir}/bloodtty
%{_bindir}/bloodtty-gui
%{_libdir}/bloodtty
%{_datadir}/applications/bloodtty.desktop
%{_datadir}/icons/hicolor/*/apps/bloodtty.png
%license LICENSE
%doc README.md THIRD_PARTY_NOTICES.md licenses

%changelog
* Fri Dec 25 2026 Zaghloul <https://github.com/zaghloulme> - 1.0.2-1
- Wayland layer-shell quick terminal, portal shortcuts, AT-SPI2 accessibility, and performance fixes.

* Fri Dec 25 2026 Zaghloul <https://github.com/zaghloulme> - 1.0.1-1
- Linux performance and release updates.

* Thu Dec 24 2026 Zaghloul <https://github.com/zaghloulme> - 1.0.0-1
- Initial Bloodtty Linux RPM package
