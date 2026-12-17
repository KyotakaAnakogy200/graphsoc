# MCD Merise du projet GraphSOC dans PowerAMC (a lancer avec PowerShell 32 bits)
$ErrorActionPreference = 'Stop'
$dir = Join-Path (Split-Path $PSScriptRoot -Parent) 'modeles'
New-Item -ItemType Directory -Force $dir | Out-Null
$app = New-Object -ComObject PowerAMC.Application
$app.InteractiveMode = 0
$CDM = 509178224
$m = $app.CreateModel($CDM, "|Diagram=ConceptualDiagram")
$m.Name = "GraphSOC - MCD"; $m.Code = "GRAPHSOC_MCD"
$o = $m.GetModelOptions()
try { $o.Notation = 1 } catch { "pas de propriete Notation : $_" }

$script:liens = @()
function Ent($nom, $attrs) {
    $e = $m.Entities.CreateNew(); $e.Name = $nom; $e.Code = $nom
    $first = $true
    foreach ($a in $attrs) {
        $p = $a.Split(':')
        $at = $e.Attributes.CreateNew()
        $at.Name = $p[0]; $at.Code = $p[0]; $at.DataType = $p[1]
        if ($first) { $at.PrimaryIdentifier = $true; $at.Mandatory = $true; $first = $false }
    }
    return $e
}
function Assoc($nom, $liens, $attrs) {
    $as = $m.Associations.CreateNew(); $as.Name = $nom; $as.Code = $nom.ToUpper()
    foreach ($a in $attrs) {
        $p = $a.Split(':'); $at = $as.Attributes.CreateNew(); $at.Name = $p[0]; $at.Code = $p[0]; $at.DataType = $p[1]
    }
    foreach ($l in $liens) {
        $lk = $m.CreateObject(2552530)
        $lk.Object1 = $l[0]; $lk.Object2 = $as; $lk.Cardinality = $l[1]; $script:liens += $lk
    }
    return $as
}

$analyste  = Ent 'ANALYSTE'   @('id_analyste:I', 'nom:VA60', 'role:VA30')
$incident  = Ent 'INCIDENT'   @('id_incident:I', 'titre:VA100', 'statut:VA20', 'date_ouverture:DT', 'date_cloture:DT')
$alerte    = Ent 'ALERTE'     @('id_alerte:VA36', 'date_alerte:DT', 'gravite:VA10', 'score:F', 'source_detection:VA20', 'verdict:VA20')
$technique = Ent 'TECHNIQUE'  @('id_technique:VA10', 'nom:VA100', 'tactique:VA40')
$flux      = Ent 'FLUX'       @('id_flux:VA36', 'debut:DT', 'duree_ms:I', 'protocole:VA10', 'port_dst:I', 'octets:I', 'paquets:I', 'etiquette:VA30')
$ip        = Ent 'ADRESSE_IP' @('ip:VA45', 'type_ip:VA10', 'pays:A2', 'score_reputation:SI')
$hote      = Ent 'HOTE'       @('id_hote:I', 'nom_hote:VA60', 'systeme:VA40', 'criticite:VA10')
$ioc       = Ent 'IOC'        @('id_ioc:VA36', 'type_ioc:VA20', 'valeur:VA255', 'source:VA40', 'date_vue:DT')

$a1 = Assoc 'Traiter'      @(@($analyste, '0,n'), @($incident, '1,1')) @()
$a2 = Assoc 'Regrouper'    @(@($incident, '1,n'), @($alerte, '0,1')) @()
$a3 = Assoc 'Correspondre' @(@($alerte, '0,n'), @($technique, '0,n')) @()
$a4 = Assoc 'Declencher'   @(@($alerte, '1,n'), @($flux, '0,n')) @()
$a5 = Assoc 'Emettre'      @(@($flux, '1,1'), @($ip, '0,n')) @()
$a6 = Assoc 'Recevoir'     @(@($flux, '1,1'), @($ip, '0,n')) @()
$a7 = Assoc 'Attribuer'    @(@($hote, '1,n'), @($ip, '0,1')) @('date_debut:DT')
$a8 = Assoc 'Signaler'     @(@($ioc, '0,1'), @($ip, '0,n')) @()

$d = $m.DefaultDiagram
$d.Name = "MCD GraphSOC"
$pos = @(
    @($analyste, -34000, 10000), @($a1, -18000, 10000), @($incident, -2000, 10000),
    @($a2, -2000, -2000),
    @($technique, -38000, -14000), @($a3, -21000, -14000), @($alerte, -2000, -14000), @($a4, 15500, -14000), @($flux, 31000, -14000),
    @($a5, 25000, -28000), @($a6, 37000, -28000),
    @($ioc, -10000, -40000), @($a8, 10000, -40000), @($ip, 31000, -40000),
    @($a7, 31000, -51000), @($hote, 31000, -62000)
)
function SetP($o, $n, $v) { [void]$o.GetType().InvokeMember($n, [Reflection.BindingFlags]::SetProperty, $null, $o, @($v)) }
foreach ($p in $pos) { $s = $d.AttachObject($p[0]); SetP $s 'Position' ($app.NewPoint($p[1], $p[2])) }
$syms = @(); foreach ($lk in $script:liens) { $syms += $d.AttachLinkObject($lk) }
function Droit($ls, $x, $y1, $y2) { $pl = $app.NewPtList(); [void]$pl.AddPoint($x, $y1); [void]$pl.AddPoint($x, $y2); try { [void]$ls.SetAttribute('ListOfPoints', $pl) } catch { 'ListOfPoints: ' + $_ } }
Droit $syms[8] 25000 -14000 -28000; Droit $syms[9] 25000 -28000 -40000
Droit $syms[10] 37000 -14000 -28000; Droit $syms[11] 37000 -28000 -40000
function GetP($o, $n) { $o.GetType().InvokeMember($n, [Reflection.BindingFlags]::GetProperty, $null, $o, $null) }
foreach ($k in @(@(8, -2400, 0), @(9, -2400, 1800), @(10, 3000, 0), @(11, 3000, 1800))) { SetP $syms[$k[0]] 'SourceTextOffset' ($app.NewPoint($k[1], $k[2])) }
$m.Save((Join-Path $dir 'GraphSOC_MCD.mcd'))
$d.ExportImage((Join-Path $dir 'GraphSOC_MCD.png'))
$d.ExportImage((Join-Path $dir 'GraphSOC_MCD.emf'))
"liens: " + $script:liens.Count + " symboles: " + $d.Symbols.Count
$m.Close(0)
