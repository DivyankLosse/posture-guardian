; Installs for the current person only, so Windows does not ask for an administrator.
; ID is the app's first name and never changes: folder, registry key and task keep it, so a renamed app replaces the old one. APP is the name people see.
Unicode true
SetCompressor /SOLID lzma
!include MUI2.nsh
!include x64.nsh
!include WinVer.nsh
Name "${APP}"
OutFile "${OUT}"
InstallDir "$LOCALAPPDATA\Programs\${ID}"
RequestExecutionLevel user
BrandingText " "
VIProductVersion "${VERSION}.0"
VIAddVersionKey ProductName "${APP}"
VIAddVersionKey FileDescription "${APP} setup"
VIAddVersionKey FileVersion "${VERSION}"
VIAddVersionKey LegalCopyright ""
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${ID}-local"
!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP}.exe"
!define MUI_FINISHPAGE_SHOWREADME ""
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Put ${APP} on the desktop"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION desktopIcon
!if "${ID}" == "${APP}"
  !define OLD ""
!else
  !define OLD " (it may still be called ${ID})"
!endif
!if "${ID}" == "Sunfold"
  !define KEPT "profile and history stay"
!else
  !define KEPT "history stays"
!endif
!define MUI_UNCONFIRMPAGE_TEXT_TOP "${APP} will be removed. Your ${KEPT} on this computer."
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE English

Function .onInit
  ${IfNot} ${RunningX64}
  ${OrIfNot} ${AtLeastWin10}
    MessageBox MB_ICONSTOP "${APP} needs 64-bit Windows 10 or 11."
    Quit
  ${EndIf}
FunctionEnd

Function desktopIcon
  CreateShortcut "$DESKTOP\${APP}.lnk" "$INSTDIR\${APP}.exe" "" "$INSTDIR\${APP}.ico"
FunctionEnd

; A running program locks its own files, so this waits until it has been closed.
!macro waitUntilClosed
  again:
  IfFileExists "$INSTDIR\runtime\bin\server\jvm.dll" 0 closed
  ClearErrors
  FileOpen $0 "$INSTDIR\runtime\bin\server\jvm.dll" a
  IfErrors 0 free
    MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "${APP} is still open${OLD}. Quit it, including the icon by the clock, then choose Retry." /SD IDCANCEL IDRETRY again
    Abort
  free:
  FileClose $0
  closed:
!macroend

Section
  !insertmacro waitUntilClosed
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\engine"
  RMDir /r "$INSTDIR\runtime"
  SetOutPath "$INSTDIR"
  File /r "${STAGE}/*"
  File "/oname=${APP}.ico" "${ICON}"
  ; What an earlier version left under the old name. app\ is already replaced, and the person's data is elsewhere.
  !if "${ID}" != "${APP}"
    Delete "$INSTDIR\${ID}.exe"
    Delete "$INSTDIR\${ID}.ico"
    Delete "$SMPROGRAMS\${ID}.lnk"
    IfFileExists "$DESKTOP\${ID}.lnk" 0 +3
      Delete "$DESKTOP\${ID}.lnk"
      Call desktopIcon
  !endif
  CreateShortcut "$SMPROGRAMS\${APP}.lnk" "$INSTDIR\${APP}.exe" "" "$INSTDIR\${APP}.ico"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "${KEY}" DisplayName "${APP}"
  WriteRegStr HKCU "${KEY}" DisplayVersion "${VERSION}"
  WriteRegStr HKCU "${KEY}" DisplayIcon "$INSTDIR\${APP}.ico"
  WriteRegStr HKCU "${KEY}" UninstallString '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${KEY}" NoModify 1
  WriteRegDWORD HKCU "${KEY}" NoRepair 1
SectionEnd

; The person's history lives outside this folder and is left alone, as the confirmation page says.
Section Uninstall
  !insertmacro waitUntilClosed
  nsExec::Exec 'schtasks.exe /Delete /F /TN "${ID} reminder"'
  Pop $0
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\engine"
  RMDir /r "$INSTDIR\runtime"
  Delete "$INSTDIR\${APP}.exe"
  Delete "$INSTDIR\${APP}.ico"
  Delete "$INSTDIR\Uninstall.exe"
  SetOutPath "$TEMP"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${APP}.lnk"
  Delete "$DESKTOP\${APP}.lnk"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
