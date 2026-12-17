# Version realisee (v2). Diagrammes Visio du projet GraphSOC : architecture technique et modele du graphe d'attaque Neo4j
$ErrorActionPreference = 'Stop'
$dir = Join-Path (Split-Path $PSScriptRoot -Parent) 'modeles'
New-Item -ItemType Directory -Force $dir | Out-Null
$v = New-Object -ComObject Visio.InvisibleApp
trap { 'ERREUR: ' + $_; $_.InvocationInfo.PositionMessage; $v.Quit(); exit 1 }
$v.AlertResponse = 7
function St($n) { $v.Documents.OpenEx($n, 4 + 64) }
$srv = St 'SERVER_M.VSSX'; $per = St 'PERIPH_M.VSSX'; $bas = St 'BASIC_M.VSSX'; $ent = St 'ENTAPP_M.VSSX'; $dtl = St 'DTLNET_M.VSSX'; $comp = St 'COMPS_M.VSSX'
$conn = $srv.Masters.ItemU('Dynamic connector')

function Txt($s, $t, $taille = '9 pt') {
    $s.Text = $t
    $s.CellsU('Char.Size').FormulaU = $taille
    $s.CellsU('Char.Font').FormulaU = 'FONT("Calibri")'
}
function Master($sten, $nom, $repli) { try { $sten.Masters.ItemU($nom) } catch { $sten.Masters.ItemU($repli) } }
function Pose($page, $sten, $nomM, $x, $y, $t, $taille = '9 pt', $repli = 'Server') {
    $mm = Master $sten $nomM $repli; $s = $page.Drop($mm, $x, $y); Txt $s $t $taille; $s
}
function Relie($pg, $a, $b, $t = '', $fleche = $true, $couleur = '') {
    $c = $pg.Drop($conn, 0, 0)
    $c.CellsU('BeginX').GlueTo($a.CellsU('PinX'))
    $c.CellsU('EndX').GlueTo($b.CellsU('PinX'))
    $c.CellsU('EndArrow').FormulaU = $(if ($fleche) { '13' } else { '0' })
    $c.CellsU('LineWeight').FormulaU = '1 pt'
    if ($couleur) { $c.CellsU('LineColor').FormulaU = $couleur }
    if ($t) { Txt $c $t '8 pt'; $c.CellsU('TxtWidth').FormulaU = '1.3 in'; $c.CellsU('TextBkgnd').FormulaU = '2' }
    $c
}
function Exporte($doc, $pg, $nom) {
    $pg.ResizeToFitContents()
    $doc.SaveAs((Join-Path $dir "$nom.vsdx"))
    $pg.Export((Join-Path $dir "$nom.emf"))
    $pg.Export((Join-Path $dir "$nom.png"))
}

# ------------------------------------------------------------------ architecture
$doc = $v.Documents.Add('')
$pg = $doc.Pages.Item(1)
$pg.Name = 'Architecture'
$pg.PageSheet.CellsU('PageWidth').FormulaU = '11.5 in'; $pg.PageSheet.CellsU('PageHeight').FormulaU = '11 in'

$front = Pose $pg $ent 'Boundary' 5.6 3.85 ' ' '9 pt'
$front.CellsU('Width').FormulaU = '10.8 in'; $front.CellsU('Height').FormulaU = '7.3 in'
$front.CellsU('VerticalAlign').FormulaU = '0'; $front.CellsU('Para.HorzAlign').FormulaU = '2'

$tt = $pg.Drop($bas.Masters.ItemU('Rectangle'), 9.3, 7.3); $tt.CellsU('Width').FormulaU = '3.2 in'; $tt.CellsU('Height').FormulaU = '0.25 in'; $tt.CellsU('LinePattern').FormulaU = '0'; $tt.CellsU('FillPattern').FormulaU = '0'; Txt $tt 'Hôte Docker (réseau privé, ports sur 127.0.0.1)' '9 pt'

# sources (hors de l'hote)
$csv = Pose $pg $dtl 'Data' 1.4 8.7 'Jeux CIC-IDS2017 et UNSW-NB15 (fichiers CSV)'
$rej = Pose $pg $srv 'Server' 4.2 8.7 'Rejoueur de trafic (Python)'
$api = Pose $pg $srv 'Web server' 8.6 8.7 'API CTI externes abuse.ch, AbuseIPDB, OTX'

# ingestion, stockage brut, traitement
$minio = Pose $pg $srv 'File server' 1.4 6.3 'HDFS 3.4  :8020  Bronze, Silver, Gold'
$kafka = Pose $pg $srv 'Application server' 4.2 6.3 'Apache Kafka 4.1  :9092  flux.bruts, cti.ioc'
$spark = Pose $pg $srv 'Application server' 7.4 6.3 'Apache Spark 4.0  Structured Streaming, modèle'

# bases NoSQL
$cass = Pose $pg $srv 'Database server' 0.9 3.6 'Cassandra 5.0  :9042  Flux et journaux'
$mongo = Pose $pg $srv 'Database server' 3.7 3.6 'MongoDB 8.2  :27017  Alertes, incidents, IOC'
$red = Pose $pg $srv 'Database server' 6.5 3.6 'Redis 7.4  :6379  Liste noire, compteurs'
$neo = Pose $pg $srv 'Database server' 9.4 3.6 'Neo4j 5.26  :7687 Graphe, GDS'

# restitution
$web = Pose $pg $srv 'Web server' 5.6 1.15 'Tableau de bord Streamlit  :8501'
$pc = Pose $pg $comp 'Laptop computer' 5.6 -1.1 'Poste de l''analyste'
$u1 = Pose $pg $per 'User' 3.6 -1.1 'Analyste SOC'
$u2 = Pose $pg $per 'User' 7.6 -1.1 'RSSI'
foreach ($s in @($minio, $kafka, $rej, $api, $csv)) { $s.CellsU('TxtWidth').FormulaU = '1.6 in' }
foreach ($s in @($spark, $cass, $mongo, $red, $neo)) { $s.CellsU('TxtWidth').FormulaU = '1.45 in'; $s.CellsU('TxtPinX').FormulaU = 'Width*1+TxtWidth*0.5+0.05 in'; $s.CellsU('TxtPinY').FormulaU = 'Height*0.5'; $s.CellsU('Para.HorzAlign').FormulaU = '0' }
$neo.CellsU('TxtWidth').FormulaU = '1.15 in'
$web.CellsU('TxtWidth').FormulaU = '2.2 in'; $web.CellsU('TxtPinX').FormulaU = 'Width*1+TxtWidth*0.5+0.05 in'; $web.CellsU('TxtPinY').FormulaU = 'Height*0.5'; $web.CellsU('Para.HorzAlign').FormulaU = '0'

$or = 'RGB(214,140,0)'; $bl = 'RGB(46,84,150)'
[void](Relie $pg $csv $minio 'chargement (ELT)' $true $or)
[void](Relie $pg $minio $rej 'lecture Silver' $true $or)
[void](Relie $pg $rej $kafka 'flux réseau' $true $or)
[void](Relie $pg $api $kafka 'IOC, réputation' $true $or)
[void](Relie $pg $kafka $minio 'archivage brut' $true $or)
[void](Relie $pg $kafka $spark 'Structured Streaming' $true $or)
foreach ($db in @($cass, $mongo, $red, $neo)) { [void](Relie $pg $spark $db '' $true $bl) }
foreach ($db in @($cass, $mongo, $red, $neo)) { $c = Relie $pg $web $db '' $true ''; $c.CellsU('LinePattern').FormulaU = '2' }
foreach ($u in @($u1, $u2)) { [void](Relie $pg $u $pc '' $false) }
[void](Relie $pg $pc $web 'HTTP local')
foreach ($sh in $pg.Shapes) { if ($sh.OneD) { $sh.CellsU('ShapeRouteStyle').FormulaU = '2' } }
Exporte $doc $pg 'GraphSOC_Architecture_v2'
$doc.Close()

# ------------------------------------------------------------------ graphe d'attaque Neo4j
$doc = $v.Documents.Add('')
$pg = $doc.Pages.Item(1)
$pg.Name = 'Graphe Neo4j'
function Noeud($x, $y, $lab, $props, $rgb) {
    $c = $pg.Drop($bas.Masters.ItemU('Circle'), $x, $y)
    $c.CellsU('Width').FormulaU = '1.6 in'; $c.CellsU('Height').FormulaU = '1.6 in'
    $c.CellsU('FillForegnd').FormulaU = $rgb; $c.CellsU('FillPattern').FormulaU = '1'
    $c.CellsU('LineColor').FormulaU = 'RGB(80,80,80)'
    $c.CellsU('TxtWidth').FormulaU = '1.35 in'
    $t = ':' + $lab + [char]10 + $props
    Txt $c $t '12 pt'
    $c.CellsU('Char.Color').FormulaU = 'RGB(255,255,255)'
    $c.CellsU('Char.Style').FormulaU = '1'
    $ch = $c.Characters; $ch.Begin = $lab.Length + 2; $ch.End = $t.Length
    foreach ($cp in @(@(7, 8), @(2, 0))) { [void]$ch.GetType().InvokeMember('CharProps', [Reflection.BindingFlags]::SetProperty, $null, $ch, @($cp[0], $cp[1])) }
    $c
}
function Rel($a, $b, $t, $xa, $ya, $xb, $yb) {
    $c = $pg.Drop($conn, 0, 0)
    $c.CellsU('BeginX').GlueToPos($a, $xa, $ya)
    $c.CellsU('EndX').GlueToPos($b, $xb, $yb)
    $c.CellsU('EndArrow').FormulaU = '13'; $c.CellsU('LineWeight').FormulaU = '1.25 pt'
    $c.CellsU('ShapeRouteStyle').FormulaU = '2'
    Txt $c $t '8.5 pt'; $c.CellsU('TxtWidth').FormulaU = '2 in'
    $c.CellsU('TextBkgnd').FormulaU = '2'
    $c
}
$ale = Noeud 2.0 6.0 'Alerte' 'id, famille, gravite, ts' 'RGB(200,110,150)'
$hot = Noeud 7.0 6.0 'Hote' 'ip, nom, interne, criticite' 'RGB(76,142,218)'
$tec = Noeud 2.0 2.2 'Technique' 'id ATT&CK, nom, tactique' 'RGB(120,100,190)'
$svc = Noeud 7.0 2.2 'Service' 'id, port' 'RGB(57,163,199)'
[void](Rel $ale $hot 'SOURCE' 0.85 0.85 0.15 0.85)
[void](Rel $ale $hot 'CIBLE' 0.85 0.15 0.15 0.15)
[void](Rel $ale $tec 'UTILISE' 0.5 0 0.5 1)
[void](Rel $hot $svc 'EXPOSE' 0.5 0 0.5 1)
$arc = $pg.DrawArcByThreePoints(6.45, 6.58, 7.55, 6.58, 7.0, 7.45)
$arc.CellsU('EndArrow').FormulaU = '13'; $arc.CellsU('LineWeight').FormulaU = '1.25 pt'
$lb = $pg.Drop($bas.Masters.ItemU('Rectangle'), 7.0, 7.65); $lb.CellsU('Width').FormulaU = '4.6 in'; $lb.CellsU('Height').FormulaU = '0.3 in'; $lb.CellsU('LinePattern').FormulaU = '0'; $lb.CellsU('FillPattern').FormulaU = '0'; Txt $lb 'CONNECTE {premiere, derniere, flux, octets, suspects}' '8.5 pt'
Exporte $doc $pg 'GraphSOC_GrapheNeo4j_v2'
$doc.Close()
$v.Quit()
'ok'
