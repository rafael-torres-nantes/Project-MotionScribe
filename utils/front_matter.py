"""Parsing e escrita de front-matter YAML em arquivos de gate humano.

Mecanismo compartilhado por scene-plan.md (RF-04/05/06) e render-review.md
(RF-10/11) - ver docs/planning/design.md secao (c). Front-matter ausente ou
malformado nunca derruba o pipeline: vira dicionario vazio (RF-05, tabela de
fluxos de erro em requirements.md).
"""

import logging
import re
from typing import Dict, Tuple

import yaml

logger = logging.getLogger(__name__)

DELIMITER = "---"


class _StrictBoolLoader(yaml.SafeLoader):
    """SafeLoader que so resolve bool para `true`/`false` minusculos.

    O YAML 1.1 (usado por yaml.safe_load) tambem resolve TRUE/True/yes/on/1
    (e as variantes de false) para booleano - isso permite contornar o gate
    humano do RF-05/RF-11 escrevendo `approved: TRUE` ou `approved: yes` sem
    nunca ter digitado `true` minusculo. Aqui os resolvers alternativos de
    bool sao removidos e substituidos por um unico, restrito a
    `true`/`false` exatos.
    """


_StrictBoolLoader.yaml_implicit_resolvers = {
    first_char: [
        (tag, regexp)
        for tag, regexp in resolvers
        if tag != "tag:yaml.org,2002:bool"
    ]
    for first_char, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_StrictBoolLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|false)$"),
    list("tf"),
)


def parse(text: str) -> Tuple[Dict, str]:
    """Separa front-matter YAML e corpo Markdown de um texto.

    Args:
        text: Conteudo completo do arquivo Markdown.

    Returns:
        Tupla (front_matter, body). front_matter e {} se ausente, malformado
        ou se o YAML nao representar um dicionario.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != DELIMITER:
        return {}, text

    closing_index = None
    for index in range(1, len(lines)):
        if lines[index].strip() == DELIMITER:
            closing_index = index
            break

    if closing_index is None:
        return {}, text

    raw_front_matter = "\n".join(lines[1:closing_index])
    body = "\n".join(lines[closing_index + 1 :]).lstrip("\n")

    try:
        front_matter = yaml.load(raw_front_matter, Loader=_StrictBoolLoader)
    except yaml.YAMLError:
        logger.error("Front-matter YAML malformado - tratando como approved: false")
        return {}, text

    if not isinstance(front_matter, dict):
        return {}, body

    return front_matter, body


def dump(front_matter: Dict, body: str) -> str:
    """Monta um texto Markdown com front-matter YAML seguido do corpo.

    Args:
        front_matter: Dicionario a serializar como YAML.
        body: Corpo Markdown a manter apos o front-matter.

    Returns:
        Texto completo pronto para gravar em disco.
    """
    yaml_block = yaml.safe_dump(front_matter, allow_unicode=True, sort_keys=False)
    return f"{DELIMITER}\n{yaml_block}{DELIMITER}\n\n{body}"


def is_approved(front_matter: Dict) -> bool:
    """Indica se o campo approved do front-matter e exatamente True.

    Args:
        front_matter: Dicionario de front-matter ja parseado.

    Returns:
        True somente se front_matter.get("approved") for True.
    """
    return front_matter.get("approved") is True
