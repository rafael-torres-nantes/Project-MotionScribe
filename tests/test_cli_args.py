"""Testes de utils/cli_args.py - cobre explicitamente o caso "flag ausente"
exigido por RNF-01 (bug do Flick: args[args.indexOf(flag) + 1] sem checar).
"""

from utils.cli_args import has_flag, value_after


def test_value_after_flag_ausente_retorna_none():
    assert value_after(["build", "--transcript", "t.json"], "--approve") is None


def test_value_after_flag_ultimo_elemento_retorna_none():
    assert value_after(["build", "--approve"], "--approve") is None


def test_value_after_flag_presente_retorna_valor():
    assert value_after(["build", "--plan", "scene-plan.md"], "--plan") == "scene-plan.md"


def test_value_after_nunca_captura_args_zero_por_engano():
    # Reproduz literalmente o bug do Flick: sem a flag, args[-1 + 1] == args[0]
    args = ["primeiro-argumento-nao-deveria-ser-capturado", "--transcript", "t.json"]
    assert value_after(args, "--flag-inexistente") is None


def test_has_flag_ausente_retorna_false():
    assert has_flag(["build", "--force"], "--approve") is False


def test_has_flag_presente_retorna_true():
    assert has_flag(["build", "--approve"], "--approve") is True
