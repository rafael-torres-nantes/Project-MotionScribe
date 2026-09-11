"""Utilitario de parsing de flags de CLI.

CONSTRAINT DE SEGURANCA (ver docs/planning/requirements.md RNF-01):
todo parser de flag desta base de codigo DEVE checar explicitamente
se a flag existe antes de indexar o argumento seguinte - nunca repita
o bug do Flick (`args[args.indexOf(flag) + 1]` sem checar -1).

Placeholder - implementacao real do backend_engineer.
"""

from typing import List, Optional


def has_flag(args: List[str], flag: str) -> bool:
    """Indica se uma flag booleana esta presente na lista de argumentos.

    Args:
        args: Lista de argumentos de linha de comando (ex: sys.argv).
        flag: Nome da flag a procurar (ex: "--approve").

    Returns:
        True se a flag existir em args, False caso contrario.
    """
    return flag in args


def value_after(args: List[str], flag: str) -> Optional[str]:
    """Retorna o valor apos uma flag, ou None se a flag nao existir.

    Args:
        args: Lista de argumentos de linha de comando (ex: sys.argv).
        flag: Nome da flag a procurar (ex: "--approve").

    Returns:
        O valor seguinte a flag, ou None se a flag nao estiver presente
        ou for o ultimo elemento da lista.
    """
    if flag not in args:
        return None

    index = args.index(flag)
    if index + 1 >= len(args):
        return None

    return args[index + 1]
