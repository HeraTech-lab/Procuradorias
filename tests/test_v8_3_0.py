"""
Testes de regressão da v8.3.0 do Agente 1 (feedback PGMS 10/12/2026).

Todos os textos são FICTÍCIOS (LGPD): nomes, números de processo, CDAs e
valores inventados, só reproduzindo o LAYOUT dos documentos reais (AR dos
Correios, certidão automática e recibo do SISBAJUD, extrato do PAD/PPI).

Rodar:  python -m pytest tests/test_v8_3_0.py -q
   ou:  python tests/test_v8_3_0.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import agente1 as a  # noqa: E402

PROC = "0000001-00.2020.8.05.0001"

# ── Páginas fictícias reutilizadas ───────────────────────────────────────────
PG_DECISAO_CITADA = (
    "PODER JUDICIÁRIO\nProcesso: EXECUÇÃO FISCAL n. " + PROC + "\nDECISÃO\n"
    "Regularmente citada, a executada não pagou nem garantiu a execução.\n"
)
# AR digitalizado, texto vindo do OCR (ruidoso, sem quebras de linha)
PG_AR_OCR = (
    "| ASSINATURA DO RECEBEDOR DATA | NOME LEGÍVEL DO RECEBEDOR Digital DESTINATÁRIO "
    "EMPRESA EXEMPLO LTDA TENTATIVAS DE ENTREGA CARIMBO UNIDADE DE ENTREGA RUA FICTÍCIA, 1 "
    "SALVADOR, BA 40000-000 AR000000000JX MOTIVOS DE DEVOLUÇÃO Mudou-se Recusado"
)
PG_CERTIDAO_POSTAGEM = (
    "CERTIDÃO\nCertifico, para os devidos fins, que os CORREIOS notificou a postagem da carta "
    "com Aviso de Recebimento expedida no dia 01/01/2025, tendo como destinatário: EMPRESA EXEMPLO LTDA\n"
)
PG_CARTA_INTIMACAO_PENHORA = (
    "CARTA DE INTIMAÇÃO - PENHORA SISBAJUD PARCIAL/TOTAL\nPROCESSO: " + PROC + "\n"
    "a parte executada fica INTIMADA da penhora realizada online via SISBAJUD no valor de R$ 100,00\n"
)
PG_RECIBO_SISBAJUD = (
    "PODER JUDICIÁRIO\nTribunal de Justiça do Estado da Bahia\n10VARA DA FAZENDA PÚBLICA - SALVADOR\n"
    "RECIBO DE PROTOCOLAMENTO DE DESDOBRAMENTO DE BLOQUEIO DE VALORES\nDados do Bloqueio\n"
    "Situação da solicitação: Ordem judicial ainda não disponibilizada para as instituições financeiras\n"
    "As ordens judiciais protocoladas até as 19h00min dos dias úteis serão consolidadas.\n"
    "Número do protocolo: 00000000000000\nNúmero do processo: " + PROC + "\n"
)
PG_RESPOSTAS_POSITIVA = (
    "Respostas\nBANCO EXEMPLO S.A.\nData/hora Saldo bloqueado Data/hora\nprotocolo Tipo de ordem "
    "Valor Resultado remanescente resultado\n01 JAN. 2025 Bloqueio de Valores JUIZ FICTICIO "
    "R$ 100,00 (01) Cumprida R$ 100,00 02 JAN. 2025\n"
)
PG_TITULO_SO = "RECIBO DE PROTOCOLAMENTO DE DESDOBRAMENTO DE BLOQUEIO DE VALORES"
PG_DECISAO_POSITIVA = (
    "PODER JUDICIÁRIO\nProcesso: EXECUÇÃO FISCAL n. " + PROC + "\nDECISÃO\n"
    "Com o resultado positivo do SISBAJUD, proceda-se na forma do art. 12 da Lei nº. 6830/80.\n"
)
# Certidão automática com acentos corrompidos, como o pdfplumber devolve
PG_CERTIDAO_AUTOMATICA_NEG = (
    "TRIBUNAL DE JUSTI?A DA BAHIA\nCERTID?O AUTOM?TICA\nAutos de n?mero: " + PROC + "\n"
    "Protocolo Sisbajud: 00000000000000\nA tentativa de bloqueio eletr?nico de valores para o(s) "
    "executado(s) EMPRESA EXEMPLO LTDA (00000000000000) R$ 100.0 restou INFRUT?FERA. N?o h? saldo\n"
    "dispon?vel.\nDocumento assinado de forma autom?tica com certificado institucional.\n"
)
PG_DECISAO_INFRUTIFERA = (
    "PROCESSO: " + PROC + "\nDECISÃO\nA tentativa de bloqueio eletrônico de valores da parte "
    "executada restou INFRUTÍFERA, não havendo saldo disponível.\n"
)
PG_PETICAO_PEDIDO = (
    "MUNICÍPIO DO SALVADOR, por seu Procurador, vem expor e requerer o seguinte:\n"
    "2. Considerando a citação espontânea, convém REQUERER A PENHORA ON LINE através do CPF "
    "da parte executada de nº XXX.XXX.XXX-XX, para fazer face ao débito atualizado.\n"
)
PG_INICIAL = (
    "requerendo a Vossa Excelência que mande citá-lo(a) para, no prazo de cinco dias, pagar o "
    "seu débito, com inclusão dos acréscimos legais, ou garantir a execução, sob pena de penhora.\n"
)


def _evid(paginas, citacao, penhora, pedido=None):
    meta = {"paginas_ocr": [], "confianza_ocr": {}}
    return a.construir_evidencias(paginas, citacao, penhora, {}, meta, None,
                                  status_pedido_penhora=pedido)


# ── 23. SISBAJUD infrutífero / frutífero ──────────────────────────────────────
def test_sisbajud_infrutifero_com_acento_corrompido_e_negativo():
    texto = PG_CERTIDAO_AUTOMATICA_NEG + PG_DECISAO_INFRUTIFERA
    assert a.extract_penhora(texto) == "tentativa de penhora bacenjud (negativa)"


def test_sisbajud_frutifero_corrompido_e_positivo_e_infrutifero_nao_vira_positivo():
    pos = PG_CERTIDAO_AUTOMATICA_NEG.replace("INFRUT?FERA", "FRUT?FERA")
    assert a.extract_penhora(pos) == "penhora bacenjud/sisbajud"
    assert not a._PAT_SISBAJUD_FRUTIFERO.search(a.normalizar(PG_CERTIDAO_AUTOMATICA_NEG))


# ── 22. Página do documento probatório ───────────────────────────────────────
def test_citacao_aponta_pagina_do_ar_e_nao_a_decisao():
    paginas = [PG_CERTIDAO_POSTAGEM, PG_AR_OCR, PG_DECISAO_CITADA]
    ev = _evid(paginas, "HOUVE CITAÇÃO", None)["citacao"]
    assert ev["paginas"] == [2], ev
    assert ev["documento"] == "AR"
    assert ev["paginas_mencao"] == [3]           # onde a regra do veredito dispara


def test_certidao_de_postagem_nao_e_ar():
    assert a._paginas_ar(a._norm_paginas([PG_CERTIDAO_POSTAGEM]), "HOUVE CITAÇÃO") == []


def test_ar_digital_coerente_com_status():
    entregue = "Certidão de AR Digital\nReferência" + PROC + "\nDocumento Entregue\nDestinatário: EMPRESA EXEMPLO LTDA"
    devolvido = "Certidão de AR Digital\nAR Devolvido sem cumprimento. Motivo da devolução:\n21 - AUSENTE"
    pn = a._norm_paginas([entregue, devolvido])
    assert a._paginas_ar(pn, "HOUVE CITAÇÃO") == [1]
    assert a._paginas_ar(pn, "NÃO HOUVE ou TENTATIVA FALHA") == [2]


def test_penhora_aponta_recibo_respostas_e_decisao_seguinte():
    paginas = [PG_DECISAO_CITADA, PG_TITULO_SO, PG_RECIBO_SISBAJUD, PG_RESPOSTAS_POSITIVA,
               PG_DECISAO_POSITIVA, PG_CARTA_INTIMACAO_PENHORA]
    ev = _evid(paginas, None, "penhora bacenjud/sisbajud")["penhora"]
    # pág. 2 (só o título) e pág. 6 (carta de intimação) ficam fora
    assert ev["paginas"] == [3, 4, 5], ev
    assert ev["documento"] == "SISBAJUD"


def test_penhora_negativa_aponta_certidao_automatica_e_decisao():
    paginas = [PG_DECISAO_CITADA, PG_CERTIDAO_AUTOMATICA_NEG, PG_DECISAO_INFRUTIFERA]
    status = a.extract_penhora(" ".join(paginas))
    ev = _evid(paginas, None, status)["penhora"]
    assert ev["paginas"] == [2, 3], ev


def test_sem_documento_probatorio_volta_ao_criterio_antigo():
    paginas = [PG_DECISAO_CITADA]
    ev = _evid(paginas, "HOUVE CITAÇÃO", None)["citacao"]
    assert ev["paginas"] == [1] and ev["documento"] is None


# ── 24. Pedido de penhora ────────────────────────────────────────────────────
def test_pedido_de_penhora_na_peticao():
    assert a.extract_pedido_penhora(PG_PETICAO_PEDIDO, "Penhora não encontrado") == a.PEDIDO_PENHORA_LOCALIZADO
    ev = _evid([PG_PETICAO_PEDIDO, PG_DECISAO_CITADA], "HOUVE CITAÇÃO", "Penhora não encontrado",
               a.PEDIDO_PENHORA_LOCALIZADO)
    assert ev["pedido_penhora"]["paginas"] == [1]


def test_formula_da_inicial_e_recibo_nao_sao_pedido():
    assert a.extract_pedido_penhora_explicito(PG_INICIAL) is None
    assert a.extract_pedido_penhora_explicito(PG_RECIBO_SISBAJUD + "Juiz solicitante do bloqueio: JUIZ FICTICIO") is None
    assert a.extract_pedido_penhora(PG_INICIAL, "Penhora não encontrado") == a.PEDIDO_PENHORA_NAO_ENCONTRADO


def test_pedido_implicito_quando_ha_tentativa():
    assert a.extract_pedido_penhora(PG_INICIAL, "penhora bacenjud/sisbajud") == a.PEDIDO_PENHORA_IMPLICITO


# ── 25. CDAs mensais (ISS) não são colapsadas ─────────────────────────────────
def _cda(numero, ori, tot):
    return (f"Certidão de Débito n. {numero}\nData de Inscrição: 25/05/2018\n"
            f"Valor Originário R$ {ori}\nTotal R$ {tot}\n")


def test_cdas_do_mesmo_exercicio_e_tributo_somam_todas():
    texto = (_cda("63.2017.000001.00001", "100,00", "150,00")
             + _cda("63.2017.000001.00002", "200,00", "300,00")
             + _cda("63.2017.000001.00003", "300,00", "450,00"))
    assert a._extrair_valor(texto) == ("R$ 600,00", "R$ 900,00")


def test_reemissao_da_mesma_cda_continua_deduplicada():
    texto = (_cda("63.2017.000001.00001", "100,00", "150,00")
             + _cda("63.2017.000001.00001", "100,00", "150,00"))
    assert a._extrair_valor(texto) == ("R$ 100,00", "R$ 150,00")


# ── 26. Parcelamento ─────────────────────────────────────────────────────────
EXTRATO_HOMOLOGADO = (
    "PAD - Parcelamento Administrativo de Débitos\nExtrato Detalhado\n"
    "Número do Parcelamento: 0000001-0/2020 Situação do Parcelamento: Homologado\n"
    "Saldo do parcelamento em 01/02/2021(1): 1.000,00\n"
)
EXTRATO_ROMPIDO = (
    "PAD - Parcelamento Administrativo de Débitos\nExtrato Detalhado\n"
    "Número do Parcelamento: 0000001-0/2020 Situação do Parcelamento: Rompido\n"
    "Motivo: Pagamento em Atraso\nData de Rompimento: 04/11/2022\n"
)
PETICAO_SUSPENSAO = (
    "vem requerer a suspensão do feito, nos termos do art. 151, inc. VI, do Código Tributário "
    "Nacional, eis que o executado pleiteou administrativamente o parcelamento do crédito tributário.\n"
)


def test_suspensao_generica_sem_parcelamento_nao_e_parcelamento():
    texto = ("Tema 1.184: a extinção de execuções fiscais de baixo valor não impede os entes "
             "federados de pedirem a suspensão do processo para a adoção das medidas previstas.")
    assert a.extract_parcelamento(texto) is None


def test_parcelamento_homologado_continua_detectado():
    assert a.extract_parcelamento(PETICAO_SUSPENSAO + EXTRATO_HOMOLOGADO) == \
        "processo suspenso por parcelamento (PAD)"
    assert a.extract_parcelamento_rompido(PETICAO_SUSPENSAO + EXTRATO_HOMOLOGADO) is None


def test_parcelamento_rompido_mais_recente_vence_o_homologado_antigo():
    texto = PETICAO_SUSPENSAO + EXTRATO_HOMOLOGADO + EXTRATO_ROMPIDO
    assert a.extract_parcelamento(texto) is None
    assert a.extract_parcelamento_rompido(texto) == \
        "parcelamento nº 0000001-0/2020 rompido em 04/11/2022 (extrato)"


def test_peticao_de_descumprimento_sem_extrato():
    texto = PETICAO_SUSPENSAO + (
        "1. Em que pese o PPI - Programa de Parcelamento Incentivado nº 0000000/2020 a que aderiu "
        "a Executada, que interrompeu o prazo prescricional, retornando sua contagem a partir da "
        "última cota paga, convém requerer o prosseguimento do feito.")
    assert a.extract_parcelamento(texto) is None
    assert "descumprimento" in a.extract_parcelamento_rompido(texto)


# ── 27. Exercício não pode vir do número do processo ─────────────────────────
def test_exercicio_ignora_numero_do_processo_em_tabela():
    texto = ("Processo Executado Sistema Inscrição/Débito Tributo/Exercício\n"
             "000000100.2020.805.0001 EMPRESA EXEMPLO LTDA\n"
             "...taxa de coleta de resíduos sólidos domiciliares e encargos legais, "
             "do(s) exercício(s) de 2018/2019/2020, corrigidos até esta data.\n")
    assert a._extrair_exercicio(texto) == "2018/2020"


def test_exercicio_de_tabela_cda_continua_funcionando():
    assert a._extrair_exercicio("Espécie Tributo IPTU Exercício 2016 Meses 12") == "2016"


# ── 28. Merge: versão nova do extrator substitui o valor antigo ──────────────
def _estado_com(valor, versao=None):
    prov = {"extraido_em": "2026-11-01T00:00:00", "origem_lote": "x.pdf", "origem_hash": "H1"}
    if versao:
        prov["versao_agente1"] = versao
    return {PROC: {"chave": PROC, "tipo_chave": "numero_processo", "arquivo": "x.pdf",
                   "numero_processo": PROC, "dados": {"resultado_penhora": valor},
                   "prov": {"resultado_penhora": prov}, "conflitos": []}}


def _rodar_merge(estado):
    pr = {"arquivo": "x.pdf", "numero_processo": PROC,
          "resultado_penhora": "tentativa de penhora bacenjud (negativa)"}
    return a._merge_estado(pr, estado, PROC, "numero_processo", "H1", {"penhora"}, "x.pdf")


def test_merge_versao_anterior_mesmo_pdf_valor_novo_vence():
    estado = _estado_com("sisbajud/bacenjud solicitado (resultado desconhecido)")   # v8.2.5: sem versão
    pr = _rodar_merge(estado)
    assert pr["resultado_penhora"] == "tentativa de penhora bacenjud (negativa)"
    assert not pr.get("conflitos")
    prov = estado[PROC]["prov"]["resultado_penhora"]
    assert prov["motivo"] == "versao_agente1_alterada" and prov["versao_agente1"] == a.VERSAO_AGENTE1


def test_merge_mesma_versao_mesmo_pdf_continua_conflito():
    estado = _estado_com("sisbajud/bacenjud solicitado (resultado desconhecido)", a.VERSAO_AGENTE1)
    pr = _rodar_merge(estado)
    assert pr["resultado_penhora"] == "sisbajud/bacenjud solicitado (resultado desconhecido)"
    assert pr["conflitos"][0]["motivo"] == "mesmo_pdf"


if __name__ == "__main__":
    testes = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    falhas = 0
    for nome, f in testes:
        try:
            f()
            print(f"PASSOU  {nome}")
        except AssertionError as e:
            falhas += 1
            print(f"FALHOU  {nome}: {e}")
    print(f"\n{len(testes) - falhas}/{len(testes)} testes passaram")
    sys.exit(1 if falhas else 0)
