import base64, csv, getpass, io, json, os, subprocess, sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from unicodedata import normalize

AQUI = Path(__file__).parent
VUELTAS = 600_000
UNIDADES = {"g/m2": "m2", "g/m²": "m2", "g/cm2": "cm2", "g/cm²": "cm2"}


def leer(ruta):
    crudo = Path(ruta).read_bytes()
    try:
        texto = crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = crudo.decode("cp1252")
    sep = ";" if ";" in texto.splitlines()[0] else ","
    productos = []
    for n, fila in enumerate(csv.reader(io.StringIO(texto), delimiter=sep), 1):
        if n == 1 or not any(c.strip() for c in fila):
            continue
        try:
            nombre, gramaje, unidad = (c.strip() for c in fila[:3])
            gramaje = gramaje.replace(",", ".")
            if not nombre or not 0 < float(gramaje) < 100_000:
                raise ValueError
            productos.append({"n": nombre, "g": gramaje.replace(".", ","), "m": UNIDADES[unidad.lower()]})
        except (ValueError, KeyError):
            sys.exit(f"Fila {n} mal escrita: {fila}. Formato: nombre;gramaje;g/m2 (o g/cm2)")
    if not productos:
        sys.exit("productos.csv no tiene productos.")
    return productos


def cifrar(productos, clave):
    sal, iv = os.urandom(16), os.urandom(12)
    llave = PBKDF2HMAC(SHA256(), 32, sal, VUELTAS).derive(normalize("NFC", clave).encode())
    datos = AESGCM(llave).encrypt(iv, json.dumps(productos, ensure_ascii=False).encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return json.dumps({"vueltas": VUELTAS, "sal": b(sal), "iv": b(iv), "datos": b(datos)})


def main():
    productos = leer(AQUI / "productos.csv")
    for p in productos:
        print(f"  {p['n']}: {p['g']} g/{p['m'].replace('2', '²')}")
    clave = getpass.getpass("\nContraseña (no se ve al escribir): ")
    if len(clave) < 12:
        sys.exit("Usa al menos 12 caracteres: el archivo cifrado es público y una clave corta se puede adivinar.")
    if clave != getpass.getpass("Repítela: "):
        sys.exit("No coinciden. No se publicó nada.")
    (AQUI / "docs/datos.json").write_text(cifrar(productos, clave), encoding="utf-8")
    for cmd in (["add", "docs/datos.json"], ["commit", "-m", "Actualizar productos cifrados", "--", "docs/datos.json"], ["push"]):
        subprocess.run(["git", *cmd], cwd=AQUI, check=True)
    print("\nPublicado. En un par de minutos queda en la web.")


if __name__ == "__main__":
    main()
