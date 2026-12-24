"""Os instaladores precisam abrir no computador de quem baixa, e não só no de quem escreveu."""

import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
LER = ("$erros = $null; [void][System.Management.Automation.Language.Parser]::ParseFile($env:ARQUIVO, [ref]$null, [ref]$erros);"
       "$erros | ForEach-Object { 'linha ' + $_.Extent.StartLineNumber + ': ' + $_.Message }")


class InstalacaoTests(unittest.TestCase):
    def test_setup_do_windows_abre_no_powershell_que_vem_no_windows(self):
        """Sem o BOM, ele lê UTF-8 como se fosse a tabela antiga do Windows, e um travessão vira aspas no meio da frase."""
        setup = RAIZ / "setup.ps1"
        self.assertEqual(setup.read_bytes()[:3], b"\xef\xbb\xbf")
        powershell = shutil.which("powershell")
        if not powershell:
            self.skipTest("o PowerShell 5.1 só existe no Windows")
        leitura = subprocess.run([powershell, "-NoProfile", "-Command", LER], capture_output=True, text=True, errors="replace",
                                 env={**os.environ, "ARQUIVO": str(setup)})
        self.assertEqual((leitura.returncode, leitura.stdout.strip()), (0, ""), leitura.stderr)

    def test_setup_do_mac_e_do_linux_nao_tem_quebra_de_linha_do_windows(self):
        self.assertNotIn(b"\r", (RAIZ / "setup.sh").read_bytes())
        if os.name != "nt":  # no Windows, bash pode ser um atalho para um Linux que não está instalado
            leitura = subprocess.run(["bash", "-n", "setup.sh"], cwd=RAIZ, capture_output=True, text=True, errors="replace")
            self.assertEqual((leitura.returncode, leitura.stderr), (0, ""))

    def test_guias_nao_mandam_usar_o_que_o_powershell_recusa(self):
        """O PowerShell não tem o operador <, então claude < PROMPT.md só mostra um erro."""
        guias = [*RAIZ.glob("*.md"), RAIZ / "setup.ps1", RAIZ / "setup.sh"]
        achados = [f"{guia.name}:{numero}" for guia in guias if guia.name != "CHANGELOG.md"
                   for numero, linha in enumerate(guia.read_text(encoding="utf-8-sig").splitlines(), 1)
                   if re.search(r"claude\s*<", linha)]
        self.assertEqual(achados, [])


if __name__ == "__main__":
    unittest.main()
