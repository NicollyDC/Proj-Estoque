ESTILO_RELATORIO_HTML = r"""
@page { size: A4 landscape; margin: 14mm; @bottom-right { content: "Página " counter(page) " de " counter(pages); font: 10pt Arial, sans-serif; color: #334155; } }
* { box-sizing: border-box; }
body { margin: 0; padding: 0; font-family: Arial, Helvetica, sans-serif; color: #172033; font-size: 12pt; line-height: 1.4; background: white; }
.cabecalho { border-bottom: 2px solid #1f4e79; padding-bottom: 12px; margin-bottom: 16px; }
.titulo { font-size: 22pt; font-weight: bold; color: #17365d; margin-bottom: 4px; }
.subtitulo { font-size: 13pt; color: #475569; }
.informacoes, .resumo { display: table; width: 100%; margin-bottom: 18px; }
.info-card { display: table-cell; width: 25%; padding: 10pt 12pt; border: 1px solid #94a3b8; background: #f1f5f9; }
.info-label { display: block; font-size: 11pt; color: #334155; font-weight: bold; margin-bottom: 4pt; }
.info-valor { font-size: 12pt; font-weight: bold; }
.resumo-card { display: table-cell; width: 33.33%; padding: 12pt 14pt; border: 1px solid #94a3b8; }
.resumo-card + .resumo-card { border-left: none; }
.resumo-titulo { font-size: 12pt; color: #334155; font-weight: bold; }
.resumo-valor { margin-top: 5pt; font-size: 20pt; font-weight: bold; }
.secao { font-size: 15pt; font-weight: bold; color: #17365d; margin: 18pt 0 8pt; break-after: avoid; }
table { width: 100%; border-collapse: collapse; page-break-inside: auto; }
thead { display: table-header-group; }
tr { page-break-inside: avoid; page-break-after: auto; }
th { background: #17365d; color: white; padding: 9pt; text-align: left; font-size: 12pt; }
td { border-bottom: 1px solid #94a3b8; padding: 8pt 9pt; vertical-align: middle; font-size: 12pt; }
td.numero { text-align: right; white-space: nowrap; }
tr:nth-child(even) { background: #f1f5f9; }
tr.sem-movimentacao { color: #334155; }
tr.alerta { background: #fee2e2; color: #7f1d1d; }
tr.positivo { background: #dcfce7; color: #14532d; }
.total { background: #dbeafe !important; font-weight: bold; border-top: 2px solid #17365d; }
.total td { padding: 10pt; }
.rodape { margin-top: 20pt; padding-top: 9pt; border-top: 1px solid #94a3b8; font-size: 11pt; color: #334155; }
.detalhes { page-break-before: always; }
@media print { tr { break-inside: avoid; } thead { display: table-header-group; } }
@media screen { body { max-width: 1200px; margin: 24px auto; padding: 24px; box-shadow: 0 0 15px rgba(0,0,0,.12); } }
"""
