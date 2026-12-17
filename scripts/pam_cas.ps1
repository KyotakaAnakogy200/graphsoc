# Diagramme de cas d'utilisation du projet GraphSOC dans PowerAMC (PowerShell 32 bits)
$ErrorActionPreference = 'Stop'
$dir = Join-Path (Split-Path $PSScriptRoot -Parent) 'modeles'
New-Item -ItemType Directory -Force $dir | Out-Null
$app = New-Object -ComObject PowerAMC.Application
$app.InteractiveMode = 0
$OOM = 403775584
$m = $app.CreateModel($OOM, "|Language=Analyse|Diagram=UseCaseDiagram")
$m.Name = "GraphSOC - Cas d'utilisation"; $m.Code = "GRAPHSOC_UC"
$d = $m.DefaultDiagram
$d.Name = "Cas d'utilisation GraphSOC"
function SetP($o, $n, $v) { [void]$o.GetType().InvokeMember($n, [Reflection.BindingFlags]::SetProperty, $null, $o, @($v)) }
function GetP($o, $n) { $o.GetType().InvokeMember($n, [Reflection.BindingFlags]::GetProperty, $null, $o, $null) }
function Place($obj, $x, $y) { $s = $d.AttachObject($obj); SetP $s 'Position' ($app.NewPoint($x, $y)); $s }
function Acteur($nom, $x, $y) { $a = $m.Actors.CreateNew(); $a.Name = $nom; $a.Code = ($nom -replace '\W', '_'); [void](Place $a $x $y); $a }
function Cas($nom, $x, $y) { $u = $m.UseCases.CreateNew(); $u.Name = $nom; $u.Code = ($nom -replace '\W', '_'); [void](Place $u $x $y); $u }
function Centre($obj) { $s = $d.FindSymbol($obj); GetP $s 'Position' }
function Lien($a, $u) {
    $l = $m.UseCaseAssociations.CreateNew(); $l.Object1 = $a; $l.Object2 = $u
    $ls = $d.AttachLinkObject($l)
    $pa = Centre $a; $pu = Centre $u
    $pl = $app.NewPtList()
    [void]$pl.AddPoint($pa.x, $pa.y); [void]$pl.AddPoint($pu.x, $pu.y)
    try { [void]$ls.SetAttribute('ListOfPoints', $pl) } catch { }
}

$analyste = Acteur 'Analyste SOC' -38000 19000
$rssi = Acteur 'RSSI' -38000 -9750
$admin = Acteur 'Administrateur' 40000 22500
$rej = Acteur 'Rejoueur de trafic' 40000 4000
$cti = Acteur 'Plateforme CTI' 40000 -9750

$c1 = Cas 'Consulter les alertes en temps réel' -12000 34000
$c2 = Cas 'Investiguer une alerte dans le graphe' -12000 26500
$c3 = Cas 'Rechercher l''historique d''une IP' -12000 19000
$c4 = Cas 'Qualifier un incident' -12000 11500
$c5 = Cas 'Bloquer une adresse IP' -12000 4000
$c6 = Cas 'Consulter les indicateurs du SOC' -12000 -6000
$c7 = Cas 'Consulter la couverture MITRE ATT&CK' -12000 -13500
$c8 = Cas 'Déployer la plateforme' 16000 30000
$c9 = Cas 'Entraîner et évaluer les modèles' 16000 22500
$c10 = Cas 'Surveiller les bases' 16000 15000
$c11 = Cas 'Envoyer le trafic réseau' 16000 4000
$c12 = Cas 'Fournir la réputation des IP' 16000 -9750

foreach ($u in @($c1, $c2, $c3, $c4, $c5)) { Lien $analyste $u }
foreach ($u in @($c6, $c7)) { Lien $rssi $u }
foreach ($u in @($c8, $c9, $c10)) { Lien $admin $u }
Lien $rej $c11
Lien $cti $c12

$m.Save((Join-Path $dir 'GraphSOC_CasUtilisation.moo'))
$d.ExportImage((Join-Path $dir 'GraphSOC_CasUtilisation.png'))
$d.ExportImage((Join-Path $dir 'GraphSOC_CasUtilisation.emf'))
"symboles: " + $d.Symbols.Count
$m.Close(0)
