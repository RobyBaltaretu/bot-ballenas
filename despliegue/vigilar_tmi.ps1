# Vigilante de THE MATHEMATICAL INDICATOR simulado (17/12/2026, simplificacion: proceso propio, aparte de la agresiva).
# El lanzador (iniciar_windows.ps1) lo arranca oculto. Mantiene en marcha "python -m agresiva.tmi.motor": si el proceso se
# cae, lo vuelve a arrancar al minuto. Termina cuando el motor sale con 0 (parada a mano) o cuando el lanzador lo para.
# Si ya hay otro motor en marcha (tmi.lock), el nuevo sale con 1 y el vigilante solo espera y vuelve a mirar.
# Solo arranca procesos locales: nada de ordenes, el indicador es dinero ficticio y lee la API publica.
param([Parameter(Mandatory = $true)][string]$Raiz, [Parameter(Mandatory = $true)][string]$Python)
while ($true) {
    $p = Start-Process -FilePath $Python -ArgumentList "-m agresiva.tmi.motor" -WorkingDirectory $Raiz -PassThru `
        -WindowStyle Hidden -Wait
    if ($p.ExitCode -eq 0) { break }
    Start-Sleep -Seconds 60
}
