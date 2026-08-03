"""Cobertura de los helpers de `dotenv.cli` que la suite ejercitaba sólo de refilón.

`tests/test_cli.py` invoca los COMANDOS (`get`, `set`, `list`, `unset`) a través del runner de
click, así que estos tres helpers corrían pero nadie afirmaba nada sobre ellos: sus ramas de error
—que son las interesantes— nunca se ejercían.
"""

from __future__ import annotations

import os
import pytest

from dotenv.cli import enumerate_env, run_command, stream_file


def test_enumerate_env(tmp_path, monkeypatch):
    """Devuelve `<cwd>/.env`, exista o no el archivo: es una ruta candidata, no una comprobación."""
    monkeypatch.chdir(tmp_path)
    assert enumerate_env() == os.path.join(str(tmp_path), ".env")


def test_enumerate_env_devuelve_None_si_el_cwd_ya_no_existe(monkeypatch):
    """La rama que el docstring promete y nadie ejercía: un cwd borrado bajo los pies.

    Pasa de verdad — un proceso largo cuyo directorio se elimina—, y sin este caso el `except`
    podría desaparecer sin que ningún test se entere.
    """

    def _explota():
        raise FileNotFoundError("cwd borrado")

    monkeypatch.setattr(os, "getcwd", _explota)
    assert enumerate_env() is None


def test_stream_file(tmp_path):
    """Abre el archivo y cede el stream decodificado."""
    ruta = tmp_path / ".env"
    ruta.write_text("A=1\n", encoding="utf-8")
    with stream_file(ruta) as stream:
        assert stream.read() == "A=1\n"


def test_stream_file_sale_con_codigo_2_si_no_puede_abrir(tmp_path, capsys):
    """El contrato explícito del docstring: código de salida **2**, no una traza.

    Es lo que hace que `dotenv --file inexistente list` falle de forma legible en un script.
    """
    with pytest.raises(SystemExit) as salida:
        with stream_file(tmp_path / "no-existe.env"):
            pass  # pragma: no cover — no se llega
    assert salida.value.code == 2
    assert "Error opening env file" in capsys.readouterr().err


def _interceptar_exec(monkeypatch, visto):
    """Intercepta el reemplazo de proceso en las dos plataformas, sin ejecutar nada.

    `run_command` llama con KEYWORDS (`args=`, `env=`), así que el falso los acepta como tales:
    un doble que no respeta la firma real mide el doble, no el código.
    """

    def _falso(programa, args=None, env=None, **_kw):
        visto.update(programa=programa, argv=list(args or []), entorno=dict(env or {}))
        raise SystemExit(0)

    monkeypatch.setattr(os, "execvpe", _falso, raising=False)
    monkeypatch.setattr(
        os, "spawnvpe", lambda _modo, p, args=None, env=None: _falso(p, args, env), raising=False
    )


def test_run_command(monkeypatch):
    """Reemplaza el proceso con el comando, sumando `env` al entorno heredado.

    No se ejecuta nada real: se intercepta el reemplazo y se afirma sobre lo que recibiria. Lo que
    importa es que el entorno del padre se PRESERVA y las claves nuevas se agregan encima — si
    `run_command` pasara solo `env`, el comando perderia el `PATH` y fallaria de forma opaca.
    """
    visto: dict = {}
    monkeypatch.setenv("HEREDADA", "del-padre")
    _interceptar_exec(monkeypatch, visto)

    with pytest.raises(SystemExit):
        run_command(["echo", "hola"], {"NUEVA": "del-env"})

    assert visto["programa"] == "echo"
    assert visto["argv"] == ["echo", "hola"]
    assert visto["entorno"]["NUEVA"] == "del-env"
    assert visto["entorno"]["HEREDADA"] == "del-padre", (
        "run_command piso el entorno del padre: el comando perderia PATH y fallaria opaco"
    )


def test_run_command_la_variable_nueva_GANA_sobre_la_heredada(monkeypatch):
    """El orden del merge importa: el `.env` tiene que poder sobrescribir el entorno del shell,
    que es la razon entera de `dotenv run`."""
    visto: dict = {}
    monkeypatch.setenv("COMPARTIDA", "vieja")
    _interceptar_exec(monkeypatch, visto)

    with pytest.raises(SystemExit):
        run_command(["true"], {"COMPARTIDA": "nueva"})

    assert visto["entorno"]["COMPARTIDA"] == "nueva"
