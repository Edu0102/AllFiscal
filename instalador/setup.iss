#ifndef Versao
  #define Versao "0.1.0"
#endif

[Setup]
AppId={{FDBEBA74-9512-4894-BC64-B00FF6E84294}
AppName=Toolbox Fiscal
ArchitecturesInstallIn64BitMode=x64compatible
AppVersion={#Versao}
DefaultDirName={autopf}\ToolboxFiscal
DefaultGroupName=Toolbox Fiscal
AppMutex=ToolboxFiscal
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\Output
OutputBaseFilename=ToolboxFiscal-Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\ToolboxFiscal.exe

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\ToolboxFiscal\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
#if DirExists("tesseract")
Source: "tesseract\*"; DestDir: "{app}\tesseract"; Flags: recursesubdirs ignoreversion
#endif

[Icons]
Name: "{group}\Toolbox Fiscal"; Filename: "{app}\ToolboxFiscal.exe"
Name: "{autodesktop}\Toolbox Fiscal"; Filename: "{app}\ToolboxFiscal.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ToolboxFiscal.exe"; Description: "Abrir a Toolbox Fiscal"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\ToolboxFiscal\temp"
