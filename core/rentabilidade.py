from django.utils import timezone
from .models import DadosFinanceirosEmpresa, HistoricoRentabilidadeAnual

# Crescimento anual sem ESG usado quando não há histórico suficiente
CRESCIMENTO_PADRAO = 0.03

# Mapeamento do impacto financeiro real de cada meta ESG sobre a operação
IMPACTO_METAS_ESG = [
    # Insumos / Estoque
    ('esg_04_combate_desperdicio', 'Combate ao Desperdício Visível', 'insumos', 0.035),
    ('esg_08_organizacao_pvps', 'Organização PVPS no Estoque', 'insumos', 0.040),
    ('esg_16_compra_produtor_local', 'Compra na Feira / Produtor Local', 'insumos', 0.030),
    ('esg_17_planilha_perdas', 'Planilha de Perdas na Produção', 'insumos', 0.045),
    ('esg_18_compostagem_basica', 'Compostagem Básica', 'insumos', 0.010),

    # Energia Elétrica
    ('esg_11_apagando_luz', 'Rotina Apagando Luz', 'energia', 0.060),
    ('esg_22_equipamentos_inverter', 'Equipamentos Inverter / Eficientes', 'energia', 0.180),
    ('esg_25_energia_solar', 'Energia Solar', 'energia', 0.350),

    # Água
    ('esg_07_aeradores_torneiras', 'Aeradores nas Torneiras', 'agua', 0.220),

    # Embalagens e Papel
    ('esg_06_recibos_digitais', 'Comandas e Recibos Digitais', 'embalagens', 0.120),
    ('esg_12_uso_consciente_embalagens', 'Uso Consciente de Embalagens', 'embalagens', 0.150),
    ('esg_14_troca_descartaveis', 'Troca Gradual de Descartáveis', 'embalagens', 0.050),

    # Receita Comercial / Retenção / Marca
    ('esg_01_higiene_manipulacao', 'Higiene e Manipulação Segura', 'faturamento', 0.008),
    ('esg_05_cardapio_transparente', 'Cardápio Transparente', 'faturamento', 0.012),
    ('esg_15_apoio_anti_lesao', 'Compressas e Apoio Anti-Lesão', 'faturamento', 0.007),
    ('esg_19_folga_aniversario_bem_estar', 'Folga de Aniversário ou Benefício', 'faturamento', 0.008),
    ('esg_20_treinamento_diversidade', 'Treinamento Sobre Diversidade', 'faturamento', 0.008),
    ('esg_21_ovos_cage_free_compra_etica', 'Ovos Cage-Free e Compra Ética', 'faturamento', 0.010),
    ('esg_23_opcoes_plant_based', 'Opções Plant-Based no Cardápio', 'faturamento', 0.025),
    ('esg_24_selo_certificacao_local', 'Selo ou Certificação Local', 'faturamento', 0.022),

    # Receitas / Incentivos Diretos
    ('esg_02_separacao_lixo', 'Separação Simples de Lixo', 'direto', 120.0),
    ('esg_03_coleta_oleo', 'Coleta de Óleo Usado', 'direto', 180.0),
    ('esg_09_descarte_lampadas_baterias', 'Descarte de Lâmpadas e Baterias', 'direto', 50.0),
    ('esg_10_caixa_sugestoes', 'Caixa de Sugestões / Denúncias', 'direto', 60.0),
    ('esg_13_doacao_excedente', 'Doação do Excedente Limpo', 'direto', 150.0),
]


# Campo de custo do formulário financeiro para cada frente de impacto
CAMPOS_CUSTO = [
    ('custo_mensal_insumos', 'insumos'),
    ('custo_mensal_energia', 'energia'),
    ('custo_mensal_agua', 'agua'),
    ('custo_mensal_embalagens', 'embalagens'),
]


def custos_por_relevancia(empresa):
    """Separa os campos de custo entre os que já afetam o cálculo
    (há ação marcada daquela frente) e os que ainda não afetam."""
    usados, outros = [], []
    for campo, frente in CAMPOS_CUSTO:
        acoes = [
            titulo for meta, titulo, f, _ in IMPACTO_METAS_ESG
            if f == frente and empresa is not None and getattr(empresa, meta, False)
        ]
        (usados if acoes else outros).append({'campo': campo, 'acoes': acoes})
    return usados, outros


def crescimento_pelo_historico(historicos):
    """Crescimento médio anual sem ESG a partir dos anos informados.

    Usa o primeiro e o último ano com faturamento sem ESG preenchido.
    Sem pelo menos dois anos, usa CRESCIMENTO_PADRAO. Limitado entre -20% e 30%.
    """
    anos = sorted(
        (h.ano, float(h.faturamento_sem_esg))
        for h in historicos if h.faturamento_sem_esg and h.faturamento_sem_esg > 0
    )
    if len(anos) < 2:
        return CRESCIMENTO_PADRAO
    (ano_ini, valor_ini), (ano_fim, valor_fim) = anos[0], anos[-1]
    taxa = (valor_fim / valor_ini) ** (1 / (ano_fim - ano_ini)) - 1
    return max(-0.20, min(0.30, taxa))


# Anos que o gráfico pode mostrar: até 10 anos para trás e 6 de projeção
ANOS_PASSADOS = 10
ANOS_PROJECAO = 6


def calcular_rentabilidade_esg(empresa):
    ano_atual = timezone.now().year
    anos = [ano_atual - i for i in range(5, -1, -1)]  # janela padrão de 6 anos
    anos_historico = [ano_atual - i for i in range(ANOS_PASSADOS - 1, -1, -1)]
    labels_anos = [str(a) for a in anos]

    if not empresa:
        return {
            'tem_dados_reais': False,
            'exemplo': True,
            'labels_anos': labels_anos,
            'valores_sem_esg': [0] * 6,
            'valores_com_esg': [0] * 6,
            'faturamento_anual_base': 0.0,
            'ganho_anual_esg': 0.0,
            'economia_mensal_total': 0.0,
            'detalhamento_ganhos': [],
            'linhas_historico': [],
            'serie': None,
        }

    dados, _ = DadosFinanceirosEmpresa.objects.get_or_create(empresa=empresa)

    bases_mensais = {
        'faturamento': float(dados.faturamento_mensal or 0),
        'insumos': float(dados.custo_mensal_insumos or 0),
        'energia': float(dados.custo_mensal_energia or 0),
        'agua': float(dados.custo_mensal_agua or 0),
        'embalagens': float(dados.custo_mensal_embalagens or 0),
    }
    # Custos extras somam na base da categoria escolhida pela empresa
    for extra in dados.custos_extras.all():
        bases_mensais[extra.categoria] += float(extra.valor_mensal or 0)

    economia_mensal_metas = 0.0
    detalhamento_ganhos = []

    for campo, titulo, categoria, fator in IMPACTO_METAS_ESG:
        if getattr(empresa, campo, False):
            if categoria == 'direto':
                valor_mensal = fator if bases_mensais['faturamento'] > 0 else 0.0
            else:
                valor_mensal = bases_mensais[categoria] * fator

            if valor_mensal > 0:
                economia_mensal_metas += valor_mensal
                detalhamento_ganhos.append({
                    'titulo': titulo,
                    'categoria': categoria.capitalize(),
                    'valor_mensal': round(valor_mensal, 2),
                    'valor_anual': round(valor_mensal * 12, 2),
                })

    economia_mensal_total = economia_mensal_metas
    faturamento_anual_base = bases_mensais['faturamento'] * 12
    ganho_anual_esg = economia_mensal_total * 12

    historicos_db = {
        h.ano: h
        for h in HistoricoRentabilidadeAnual.objects.filter(empresa=empresa, ano__in=anos_historico)
    }

    tem_dados_reais = (faturamento_anual_base > 0) or bool(historicos_db)
    taxa_crescimento = crescimento_pelo_historico(historicos_db.values())

    # Base do ano atual (sem ESG) e ganho anual com ESG usados nos anos calculados:
    # 1) faturamento informado; 2) senão, o ano mais recente do histórico,
    #    levado até o ano atual pela taxa de crescimento; 3) senão, valores de exemplo.
    exemplo = False
    informados = sorted(
        (ano, h) for ano, h in historicos_db.items()
        if h.faturamento_sem_esg > 0 or h.faturamento_com_esg > 0
    )
    if faturamento_anual_base > 0:
        base_referencia = faturamento_anual_base
        ganho_referencia = ganho_anual_esg
    elif informados:
        ano_ref, reg_ref = informados[-1]
        sem_ref = float(reg_ref.faturamento_sem_esg or reg_ref.faturamento_com_esg)
        com_ref = float(reg_ref.faturamento_com_esg or reg_ref.faturamento_sem_esg)
        fator_ref = (1 + taxa_crescimento) ** (ano_atual - ano_ref)
        base_referencia = sem_ref * fator_ref
        ganho_referencia = max(com_ref - sem_ref, 0.0) * fator_ref
    else:
        exemplo = True
        base_referencia = 62000.0
        ganho_referencia = base_referencia * 0.15

    # Série completa: 10 anos passados (informados ou calculados) + 6 de projeção.
    # O "idx" conta a partir do início da janela padrão de 6 anos, como antes.
    serie_anos, serie_sem, serie_com, serie_origem = [], [], [], []
    linhas_historico = []

    for ano in anos_historico:
        idx = ano - anos[0]
        reg = historicos_db.get(ano)
        if reg and (reg.faturamento_sem_esg > 0 or reg.faturamento_com_esg > 0):
            sem_esg_reais = float(reg.faturamento_sem_esg)
            com_esg_reais = float(reg.faturamento_com_esg)
            origem = 'Informado'
        else:
            # O ano atual (idx 5) vale a base; os anteriores descontam o crescimento
            fator_ano = (1 + taxa_crescimento) ** (idx - (len(anos) - 1))
            sem_esg_reais = base_referencia * fator_ano
            progresso_esg = min(max((idx + 1) / len(anos), 0.0), 1.0)
            com_esg_reais = sem_esg_reais + (ganho_referencia * progresso_esg * fator_ano)
            origem = 'Calculado'

        serie_anos.append(ano)
        serie_sem.append(sem_esg_reais)
        serie_com.append(com_esg_reais)
        serie_origem.append(origem)
        linhas_historico.append({
            'ano': ano,
            'sem_esg': f"{reg.faturamento_sem_esg:.2f}" if reg else '',
            'com_esg': f"{reg.faturamento_com_esg:.2f}" if reg else '',
            'origem': origem,
        })

    # Projeção: parte do ano atual e cresce na taxa anual; o ganho com ESG
    # cresce junto, mantendo as ações ESG que a empresa já tem.
    sem_atual, com_atual = serie_sem[-1], serie_com[-1]
    for passo in range(1, ANOS_PROJECAO + 1):
        fator = (1 + taxa_crescimento) ** passo
        serie_anos.append(ano_atual + passo)
        serie_sem.append(sem_atual * fator)
        serie_com.append(sem_atual * fator + (com_atual - sem_atual) * fator)
        serie_origem.append('Projeção')

    serie = {
        'anos': [str(a) for a in serie_anos],
        'sem_esg': [round(v / 1000, 1) for v in serie_sem],
        'com_esg': [round(v / 1000, 1) for v in serie_com],
        'origem': serie_origem,
        'indice_atual': ANOS_PASSADOS - 1,
    }

    # Valores padrão (últimos 6 anos), usados por quem ainda pede só a janela fixa
    inicio = ANOS_PASSADOS - len(anos)
    valores_sem_esg = serie['sem_esg'][inicio:ANOS_PASSADOS]
    valores_com_esg = serie['com_esg'][inicio:ANOS_PASSADOS]

    return {
        'dados_obj': dados,
        'tem_dados_reais': tem_dados_reais,
        'exemplo': exemplo,
        'labels_anos': labels_anos,
        'valores_sem_esg': valores_sem_esg,
        'valores_com_esg': valores_com_esg,
        'faturamento_anual_base': round(faturamento_anual_base, 2),
        'ganho_anual_esg': round(ganho_anual_esg, 2),
        'economia_mensal_total': round(economia_mensal_total, 2),
        'detalhamento_ganhos': detalhamento_ganhos,
        'linhas_historico': linhas_historico,
        'serie': serie,
        'taxa_crescimento': round(taxa_crescimento * 100, 1),
        'crescimento_do_historico': taxa_crescimento != CRESCIMENTO_PADRAO,
    }