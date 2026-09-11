"""Testes automatizados de RNF-02 (isolamento de venv) e RNF-03 (zero
auto-propaganda). Rodam contra os arquivos reais do repositorio, nao
contra uma copia/mock - se o repositorio mudar, o teste flutua com ele.
"""

import os
import re

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Termos proibidos em qualquer saida do pipeline (RNF-03). "flick"/"creatorberry"
# sao aceitos SOMENTE como referencia historica de bug corrigido, nunca em
# texto voltado ao usuario (CLI/log/frontmatter) - por isso o teste varre so
# os arquivos .py e permite as duas linhas de comentario ja conhecidas.
FORBIDDEN_TERMS = [
    r"creatorberry",
    r"utm_",
    r"affiliate",
    r"buy now",
    r"upgrade to",
    r"premium version",
]

# Linhas com "flick" toleradas por serem comentario/docstring citando o bug
# historico que motivou RNF-01 - nunca texto voltado ao usuario.
ALLOWED_FLICK_REFERENCES = {
    os.path.join("utils", "cli_args.py"),
    os.path.join("tests", "test_cli_args.py"),
}

SOURCE_DIRS = ["cli.py", "config", "controllers", "models", "services", "utils"]


def _iter_project_py_files():
    for entry in SOURCE_DIRS:
        full_path = os.path.join(REPO_ROOT, entry)
        if os.path.isfile(full_path):
            yield full_path
            continue
        for root, _dirs, files in os.walk(full_path):
            if "__pycache__" in root:
                continue
            for name in files:
                if name.endswith(".py"):
                    yield os.path.join(root, name)


def test_rnf03_zero_autopropaganda_em_codigo_fonte():
    """RNF-03: nenhum termo de auto-propaganda fora de referencia historica."""
    violations = []
    for file_path in _iter_project_py_files():
        with open(file_path, "r", encoding="utf-8") as file:
            content = file.read()

        for term in FORBIDDEN_TERMS:
            if re.search(term, content, re.IGNORECASE):
                violations.append((file_path, term))

        relative = os.path.relpath(file_path, REPO_ROOT)
        if re.search(r"flick", content, re.IGNORECASE) and relative not in ALLOWED_FLICK_REFERENCES:
            violations.append((file_path, "flick (fora da lista de referencia permitida)"))

    assert not violations, f"termos de auto-propaganda encontrados: {violations}"


def test_rnf02_requirements_nao_lista_bibliotecas_proibidas():
    """RNF-02/design.md: Pillow+ffmpeg, nunca MoviePy/manim/OpenCV."""
    requirements_path = os.path.join(REPO_ROOT, "requirements.txt")
    with open(requirements_path, "r", encoding="utf-8") as file:
        content = file.read().lower()

    for forbidden in ["moviepy", "manim", "opencv", "opencv-python"]:
        assert forbidden not in content, f"{forbidden} nao deveria estar em requirements.txt"


def test_rnf02_venv_dedicado_existe_no_repo():
    """RNF-02: venv dedicado deve existir dentro do repo (nao instalacao global)."""
    venv_path = os.path.join(REPO_ROOT, ".venv-motionscribe")
    assert os.path.isdir(venv_path), ".venv-motionscribe nao encontrado no repositorio"


def test_rnf02_setup_venv_nunca_instala_fora_do_venv():
    """setup_venv.ps1 so pode chamar pip pelo python.exe do proprio venv -
    nunca 'pip install' solto (que resolveria para o pip global do PATH)
    nem 'pip install --user'."""
    setup_path = os.path.join(REPO_ROOT, "setup_venv.ps1")
    with open(setup_path, "r", encoding="utf-8") as file:
        lines = file.readlines()

    assert "--user" not in "".join(lines), "setup_venv.ps1 nao pode usar pip install --user"

    for line in lines:
        stripped = line.strip()
        if not re.search(r"\bpip\b.*\binstall\b", stripped, re.IGNORECASE):
            continue
        # Toda linha que chama "pip ... install" deve estar qualificada pelo
        # python.exe do venv (padrao usado no arquivo: & "$venvName\Scripts\python.exe" -m pip install ...)
        assert re.search(r"python\.exe.*-m\s+pip\s+install", stripped, re.IGNORECASE), (
            f"chamada de pip install fora do padrao '<venv>\\Scripts\\python.exe -m pip install': {stripped!r}"
        )

