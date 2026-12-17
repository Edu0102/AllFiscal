# Instalador da Toolbox Fiscal

Tudo parte da raiz do repositório, com o venv `.venv` (extras `dev`) e o Inno Setup 6 instalado
(`%LOCALAPPDATA%\Programs\Inno Setup 6` ou `C:\Program Files (x86)\Inno Setup 6`).

```powershell
.\instalador\build.ps1
```

Roda `pytest`, `PyInstaller` (`instalador\toolbox.spec`, onedir, sem console) e `ISCC.exe`
(`instalador\setup.iss`), parando no primeiro erro. Resultado: `Output\ToolboxFiscal-Setup.exe`.
O instalador é por usuário, não baixa nada e a desinstalação apaga `%LOCALAPPDATA%\ToolboxFiscal\temp`.

## Tesseract (OCR) — passo manual, uma vez

Sem ele o instalador é gerado **sem OCR** (o `build.ps1` avisa). Para incluir:

1. Baixe o instalador do Tesseract para Windows, build **UB Mannheim** (licença Apache-2.0).
2. Instale em uma pasta temporária marcando o idioma **Portuguese**.
3. Copie o conteúdo da pasta instalada para `instalador\tesseract\`. Deve conter
   `tesseract.exe` e `tessdata\por.traineddata`.
4. Anote aqui a versão usada: _(preencher)_.
5. Rode `.\instalador\build.ps1` de novo. O `setup.iss` copia a pasta para `{app}\tesseract`.

`instalador\tesseract\` não vai para o git. Conferência após instalar:
`{app}\tesseract\tesseract.exe --list-langs` deve listar `por`.
