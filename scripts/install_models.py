import os
import sys

import argostranslate.package

pairs = [p.strip() for p in os.getenv("LANG_PAIRS", "es-en,en-es").split(",") if p.strip()]

print("Actualizando índice de paquetes...")
argostranslate.package.update_package_index()
available = argostranslate.package.get_available_packages()
installed = {(p.from_code, p.to_code) for p in argostranslate.package.get_installed_packages()}

missing = []
for pair in pairs:
    src, tgt = pair.split("-")
    if (src, tgt) in installed:
        print(f"Ya instalado: {pair}")
        continue
    pkg = next((p for p in available if p.from_code == src and p.to_code == tgt), None)
    if pkg is None:
        print(f"No existe modelo para {pair}")
        missing.append(pair)
        continue
    print(f"Instalando {pair}...")
    argostranslate.package.install_from_path(pkg.download())

if missing:
    sys.exit(f"Faltan modelos: {', '.join(missing)}")
print("Listo.")
