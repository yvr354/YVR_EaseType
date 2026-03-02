; ============================================================
;  YVR Easy Type — Windows Setup Installer
; ============================================================

!include "MUI2.nsh"

!define APP_NAME "YVR Easy Type"
!define APP_VERSION "1.0.0"
!define APP_EXE "YVR.exe"
!define APP_ICON "assets\icon.ico"
!define STARTUP_KEY "Software\Microsoft\Windows\CurrentVersion\Run"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\YVREasyType"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "YVR_EasyType_Setup.exe"
InstallDir "$LOCALAPPDATA\YVREasyType"
RequestExecutionLevel user
SetCompressor lzma

!define MUI_ICON "${APP_ICON}"
!define MUI_UNICON "${APP_ICON}"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Welcome to YVR Easy Type"
!define MUI_WELCOMEPAGE_TEXT "YVR Easy Type fixes your spelling and grammar in real-time, everywhere you type.$\n$\nClick Next to install."
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Launch YVR Easy Type now"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Section "YVR Easy Type"
    SectionIn RO
    SetOutPath "$INSTDIR"
    File "${APP_EXE}"
    CreateShortcut "$DESKTOP\YVR Easy Type.lnk" "$INSTDIR\${APP_EXE}"
    CreateDirectory "$SMPROGRAMS\YVR Easy Type"
    CreateShortcut "$SMPROGRAMS\YVR Easy Type\YVR Easy Type.lnk" "$INSTDIR\${APP_EXE}"
    CreateShortcut "$SMPROGRAMS\YVR Easy Type\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
    WriteRegStr HKCU "${STARTUP_KEY}" "${APP_NAME}" '"$INSTDIR\${APP_EXE}"'
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${APP_NAME}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "${APP_NAME}"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\${APP_EXE}"
    WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
SectionEnd

Section "Uninstall"
    Delete "$INSTDIR\${APP_EXE}"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
    Delete "$DESKTOP\YVR Easy Type.lnk"
    Delete "$SMPROGRAMS\YVR Easy Type\YVR Easy Type.lnk"
    Delete "$SMPROGRAMS\YVR Easy Type\Uninstall.lnk"
    RMDir "$SMPROGRAMS\YVR Easy Type"
    DeleteRegValue HKCU "${STARTUP_KEY}" "${APP_NAME}"
    DeleteRegKey HKCU "${UNINSTALL_KEY}"
SectionEnd
