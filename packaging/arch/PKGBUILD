# Maintainer: local personal build
# Personal VCS package; do not submit to AUR without completing the app license
# and third-party asset review.

pkgname=adwaita-sddm-manager-git
_pkgname=SDDM-Manager-Mac-Inspired
pkgver=0.1.0.r1.g0000000
pkgrel=1
pkgdesc="GNOME-native control center for a managed MacTahoe SDDM theme"
arch=('any')
url="https://github.com/abazic/SDDM-Manager-Mac-Inspired"
license=('unknown')
depends=(
  'gtk4'
  'libadwaita'
  'libplasma'
  'plasma-workspace'
  'plasma5support'
  'polkit'
  'python'
  'python-gobject'
  'qt6-5compat'
  'qt6-declarative'
  'qt6-svg'
  'sddm'
)
makedepends=(
  'git'
  'python-build'
  'python-installer'
  'python-setuptools'
  'python-wheel'
)
provides=('adwaita-sddm-manager')
conflicts=('adwaita-sddm-manager')
source=("${_pkgname}::git+${url}.git#branch=feat/safe-apply-managed-theme")
sha256sums=('SKIP')

pkgver() {
  cd "$srcdir/$_pkgname"
  printf '0.1.0.r%s.g%s' \
    "$(git rev-list --count HEAD)" \
    "$(git rev-parse --short=7 HEAD)"
}

build() {
  cd "$srcdir/$_pkgname"
  python -m build --wheel --no-isolation
}

check() {
  cd "$srcdir/$_pkgname"
  PYTHONPATH="$PWD/src" python -m unittest discover -s tests -v
}

package() {
  cd "$srcdir/$_pkgname"

  python -m installer --destdir="$pkgdir" dist/*.whl

  install -Dm644 data/io.github.adwaita_sddm_manager.desktop \
    "$pkgdir/usr/share/applications/io.github.adwaita_sddm_manager.desktop"

  install -Dm644 README.md \
    "$pkgdir/usr/share/doc/$pkgname/README.md"
}
