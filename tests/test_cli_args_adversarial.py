"""Testes adversariais adicionais de utils/cli_args.py (RNF-01).

Cobre os casos que test_cli_args.py ainda nao cobria explicitamente:
flag duplicada e lista de argumentos vazia. Nenhum caso pode lancar
excecao nem retornar args[0] por engano (bug historico do Flick).
"""

from utils.cli_args import has_flag, value_after


def test_has_flag_lista_vazia_retorna_false():
    assert has_flag([], "--approve") is False


def test_value_after_lista_vazia_retorna_none():
    assert value_after([], "--plan") is None


def test_has_flag_flag_duplicada_retorna_true():
    assert has_flag(["build", "--approve", "--approve"], "--approve") is True


def test_value_after_flag_duplicada_retorna_valor_da_primeira_ocorrencia():
    # Duas ocorrencias de --plan com valores diferentes: nao deve lancar
    # excecao, e deve devolver um valor determinstico (o da primeira
    # ocorrencia), nunca args[0] do array inteiro.
    args = ["build", "--plan", "a.md", "--plan", "b.md"]
    result = value_after(args, "--plan")
    assert result == "a.md"


def test_value_after_flag_duplicada_como_ultimo_par_sem_valor():
    # Segunda ocorrencia de --approve e o ultimo elemento, sem valor depois.
    # A primeira ocorrencia (indice 1) tem valor "x" - value_after usa a
    # primeira ocorrencia, entao deve retornar "x", sem lancar excecao.
    args = ["build", "--approve", "x", "--approve"]
    result = value_after(args, "--approve")
    assert result == "x"


def test_value_after_nao_lanca_excecao_para_nenhum_caso_de_borda():
    casos = [
        ([], "--flag"),
        (["--flag"], "--flag"),
        (["a", "b", "c"], "--ausente"),
        (["--flag", "--flag"], "--flag"),
    ]
    for args, flag in casos:
        # Nao deve lancar IndexError/ValueError em nenhum destes casos.
        value_after(args, flag)


def test_has_flag_nao_lanca_excecao_para_nenhum_caso_de_borda():
    casos = [
        ([], "--flag"),
        (["--flag"], "--flag"),
        (["a", "b", "c"], "--ausente"),
    ]
    for args, flag in casos:
        has_flag(args, flag)
