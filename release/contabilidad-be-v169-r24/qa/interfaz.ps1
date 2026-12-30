# Prueba de escritorio únicamente en una máquina efímera de GitHub.
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_OS -ne 'Windows') { throw "Usar solo en Windows de prueba." }
Add-Type -TypeDefinition @'
using System;
using System.Text;
using System.Runtime.InteropServices;
public static class DialogoPrueba {
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern IntPtr FindWindow(string cls, string title);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr handle, StringBuilder text, int count);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint msg, IntPtr option, IntPtr control);
    [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr h, int id);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumCallback callback, IntPtr l);
    public delegate bool EnumCallback(IntPtr h, IntPtr l);
    public static string Labels(IntPtr h){
        StringBuilder builder = new StringBuilder();
        EnumChildWindows(h,(child,p)=>{
            var text=new StringBuilder(180);
            if (IsWindowVisible(child) && GetWindowText(child,text,180)>0) builder.Append(text).Append(" | ");
            return true;
        }, IntPtr.Zero);
        return builder.ToString();
    }
}
'@
function Test-ProgressWindow {
    $form=[DialogoPrueba]::FindWindow($null,'Instalando sistema   ·   Contabilidad Be')
    if ($form -eq [IntPtr]::Zero -or ![DialogoPrueba]::IsWindowVisible($form)) {return}
    $labels=[DialogoPrueba]::Labels($form)
    if ($labels.Contains('Contabilidad Be') -and $labels.Contains('v169 R24') -and $labels.Contains('%')) {
        Write-Host "Ventana de progreso detectada. $labels"
        $script:sawForm=$true
    }
}
function Confirm-TestRemoval([string]$folder,[int]$button) {
    $target=Join-Path $folder 'Desinstalar_Contabilidad_Be_Web.exe'
    if ($folder -ne (Join-Path $env:LOCALAPPDATA 'BeHost\ContabilidadBeWeb') -or $button -notin 6,7 -or (Get-FileHash $target).Hash -ne $env:EXPECTED_SHA) { throw "No es el desinstalador de la prueba." }
    $proc=Start-Process -FilePath $target -ArgumentList @('--uninstall') -PassThru
    for ($i=0;$i -lt 100;$i++) {
        Start-Sleep -Milliseconds 200
        $dlg=[DialogoPrueba]::FindWindow('#32770','Desinstalar Contabilidad Be')
        if ($dlg -eq [IntPtr]::Zero) {continue}
        [uint32]$owner=0
        $null=[DialogoPrueba]::GetWindowThreadProcessId($dlg,[ref]$owner)
        if ($owner -ne $proc.Id) {throw 'El cuadro no corresponde a la instancia de prueba.'}
        $labels=[DialogoPrueba]::Labels($dlg)
        if (!$labels.Contains('¿Quitar Contabilidad Be') -or !$labels.Contains('registro de la demo')) {continue}
        $ctl=[DialogoPrueba]::GetDlgItem($dlg,$button)
        if ($ctl -eq [IntPtr]::Zero) {throw 'Falta el botón de decisión.'}
        if (![DialogoPrueba]::PostMessage($dlg,273,[IntPtr]$button,$ctl)) {throw 'No se pudo confirmar.'}
        if (!$proc.WaitForExit(90000) -or $proc.ExitCode -ne 0) {throw 'No se cerró el asistente.'}
        Write-Host "Confirmación del desinstalador ID $button correcta."
        return
    }
    throw 'Falta el mensaje de confirmación del desinstalador.'
}
