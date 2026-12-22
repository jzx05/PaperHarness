; Figo's Windows installer (Inno Setup 6), compiled by packaging/windows/build.py:
;   ISCC /DVersion=<ver> /DPayload=<folder> /O<out> figo.iss
;
; Per-user install under %LOCALAPPDATA%\Programs\Figo: no admin rights. It
; installs the built bundle as it is, adds Start Menu shortcuts (and an
; optional desktop one), and can put Figo's bin folder on the user's PATH.
; Uninstalling keeps data\ (packs, config) and pi-agent\ (keys).

#ifndef Version
  #define Version "0.0.0"
#endif
#ifndef Payload
  #define Payload "..\..\dist\windows\figo-" + Version + "-windows-x64"
#endif

[Setup]
AppName=Figo
AppVersion={#Version}
AppVerName=Figo {#Version}
AppPublisher=Figo Contributors
DefaultDirName={localappdata}\Programs\Figo
DefaultGroupName=Figo
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=Figo-Setup-{#Version}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
UninstallDisplayName=Figo
UninstallDisplayIcon={app}\bin\pi.cmd

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "addpath"; Description: "Add Figo's bin folder to PATH (for pi, figo in new terminals)"; GroupDescription: "Options:"; Flags: unchecked

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Start Figo"; Filename: "{app}\Start Figo.cmd"; WorkingDir: "{app}"
Name: "{group}\Figo Web"; Filename: "{app}\Figo Web.cmd"; WorkingDir: "{app}"
Name: "{group}\Figo Doctor"; Filename: "{app}\Figo Doctor.cmd"; WorkingDir: "{app}"
Name: "{group}\README"; Filename: "{app}\README-Windows.txt"
Name: "{group}\Uninstall Figo"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Figo"; Filename: "{app}\Start Figo.cmd"; WorkingDir: "{app}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}\bin"; Check: NeedsAddPath(ExpandConstant('{app}\bin')); Tasks: addpath

[Run]
Filename: "{app}\Start Figo.cmd"; Description: "Start Figo"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Inno removes only what it installed; the user's data\ and pi-agent\ stay.

[Code]
function NeedsAddPath(Param: string): boolean;
var
  OrigPath: string;
begin
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', OrigPath) then begin
    Result := True;
    exit;
  end;
  Result := Pos(';' + Uppercase(Param) + ';', ';' + Uppercase(OrigPath) + ';') = 0;
end;
