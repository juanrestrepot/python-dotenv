"""Cobertura de `rewrite` y `resolve_variables`, los dos motores de `dotenv.main`.

Los ejercitaban `set_key`/`unset_key`/`load_dotenv` de refilon, pero nadie los llamaba directo, asi
que sus propiedades —la atomicidad de uno, la precedencia del otro— no estaban afirmadas en ningun
lado. Son justo las que rompen en silencio: un rewrite que no es atomico corrompe el `.env` del
usuario recien cuando falla, y una precedencia invertida cambia que valor gana sin que nada falle.
"""

from __future__ import annotations

import os

import pytest

from dotenv.main import resolve_variables, rewrite


def test_resolve_variables():
    """Interpola `${VAR}` usando los valores ya resueltos de la misma tanda."""
    resuelto = resolve_variables([("A", "1"), ("B", "${A}2")], override=False)
    assert resuelto == {"A": "1", "B": "12"}


def test_resolve_variables_un_valor_None_se_propaga_sin_interpolar():
    """`None` significa "clave sin valor" (`FOO` a secas en el archivo), y no es lo mismo que "".
    Si se interpolara, una clave declarada-sin-valor pasaria a existir como cadena vacia."""
    assert resolve_variables([("A", None)], override=False) == {"A": None}


def test_resolve_variables_sin_override_gana_el_ENTORNO(monkeypatch):
    """La precedencia por default: lo que ya esta en el proceso manda sobre el archivo.

    Es el contrato de `load_dotenv()` — no pisar lo que el operador exporto a mano.
    """
    monkeypatch.setenv("YA_EXISTE", "del-entorno")
    resuelto = resolve_variables([("X", "${YA_EXISTE}")], override=False)
    assert resuelto == {"X": "del-entorno"}


def test_resolve_variables_con_override_gana_el_ARCHIVO(monkeypatch):
    """La direccion contraria, que es la razon de ser del flag. Sin este caso, un bug que ignorara
    `override` dejaria el test de arriba verde y nadie notaria que el flag no hace nada."""
    monkeypatch.setenv("YA_EXISTE", "del-entorno")
    resuelto = resolve_variables(
        [("YA_EXISTE", "del-archivo"), ("X", "${YA_EXISTE}")], override=True
    )
    assert resuelto["X"] == "del-archivo"


def test_resolve_variables_una_variable_INEXISTENTE_resuelve_a_vacio():
    """El borde silencioso: `${NO_EXISTE}` no rompe ni deja el literal, colapsa a "". Afirmarlo
    importa porque es la diferencia entre un `.env` roto y uno con una clave vacia."""
    assert resolve_variables([("X", "a${NO_EXISTE_EN_NINGUN_LADO}b")], override=False) == {
        "X": "ab"
    }


def test_rewrite(tmp_path):
    """Cede `(origen, destino)` y al salir el destino REEMPLAZA al origen."""
    ruta = tmp_path / ".env"
    ruta.write_text("A=1\n", encoding="utf-8")

    with rewrite(ruta, encoding="utf-8") as (origen, destino):
        assert origen.read() == "A=1\n"
        destino.write("A=2\n")

    assert ruta.read_text(encoding="utf-8") == "A=2\n"


def test_rewrite_es_ATOMICO_si_el_bloque_falla(tmp_path):
    """La propiedad que de verdad importa: si el cuerpo revienta, el archivo del usuario queda
    INTACTO. Sin esto, un `set_key` interrumpido dejaria un `.env` a medio escribir — y el usuario
    perderia su configuracion por un error que no era suyo."""
    ruta = tmp_path / ".env"
    ruta.write_text("ORIGINAL=si\n", encoding="utf-8")

    with pytest.raises(RuntimeError):
        with rewrite(ruta, encoding="utf-8") as (_origen, destino):
            destino.write("BASURA=a-medias\n")
            raise RuntimeError("algo falla a mitad de la escritura")

    assert ruta.read_text(encoding="utf-8") == "ORIGINAL=si\n"


def test_rewrite_no_deja_temporales_tirados(tmp_path):
    """Un temporal huerfano por cada fallo llena el directorio del usuario de basura invisible."""
    ruta = tmp_path / ".env"
    ruta.write_text("A=1\n", encoding="utf-8")

    with pytest.raises(RuntimeError):
        with rewrite(ruta, encoding="utf-8") as (_o, destino):
            destino.write("x")
            raise RuntimeError("boom")

    assert [p.name for p in tmp_path.iterdir()] == [".env"], (
        f"quedaron temporales: {sorted(p.name for p in tmp_path.iterdir())}"
    )


def test_rewrite_crea_el_archivo_si_no_existia(tmp_path):
    """`set_key` sobre un `.env` inexistente tiene que funcionar: es el primer uso de todos."""
    ruta = tmp_path / "nuevo.env"

    with rewrite(ruta, encoding="utf-8") as (origen, destino):
        assert origen.read() == ""
        destino.write("PRIMERA=clave\n")

    assert ruta.read_text(encoding="utf-8") == "PRIMERA=clave\n"
    assert os.path.exists(ruta)
