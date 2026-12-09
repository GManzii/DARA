from django.utils import timezone
from .models import DadosFinanceirosEmpresa, HistoricoRentabilidadeAnual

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


def calcular_rentabilidade_esg(empresa):
    ano_atual = timezone.now().year
    anos = [ano_atual - i for i in range(5, -1, -1)]
    labels_anos = [str(a) for a in anos]

    if not empresa:
        return {
            'tem_dados_reais': False,
            'labels_anos': labels_anos,
            'valores_sem_esg': [0] * 6,
            'valores_com_esg': [0] * 6,
            'faturamento_anual_base': 0.0,
            'ganho_anual_esg': 0.0,
            'economia_mensal_total': 0.0,
            'detalhamento_ganhos': [],
            'linhas_historico': [],
        }

    dados, _ = DadosFinanceirosEmpresa.objects.get_or_create(empresa=empresa)

    bases_mensais = {
        'faturamento': float(dados.faturamento_mensal or 0),
        'insumos': float(dados.custo_mensal_insumos or 0),
        'energia': float(dados.custo_mensal_energia or 0),
        'agua': float(dados.custo_mensal_agua or 0),
        'embalagens': float(dados.custo_mensal_embalagens or 0),
    }
    receita_extra_mensal = float(dados.receita_extra_esg_mensal or 0)
    taxa_crescimento = float(dados.taxa_crescimento_anual or 0) / 100.0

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

    economia_mensal_total = economia_mensal_metas + receita_extra_mensal
    faturamento_anual_base = bases_mensais['faturamento'] * 12
    ganho_anual_esg = economia_mensal_total * 12

    historicos_db = {
        h.ano: h
        for h in HistoricoRentabilidadeAnual.objects.filter(empresa=empresa, ano__in=anos)
    }

    tem_dados_reais = (faturamento_anual_base > 0) or bool(historicos_db)

    base_referencia = faturamento_anual_base if faturamento_anual_base > 0 else 62000.0
    ganho_referencia = ganho_anual_esg if faturamento_anual_base > 0 else (base_referencia * 0.15)

    valores_sem_esg = []
    valores_com_esg = []
    linhas_historico = []

    for idx, ano in enumerate(anos):
        reg = historicos_db.get(ano)
        if reg and (reg.faturamento_sem_esg > 0 or reg.faturamento_com_esg > 0):
            sem_esg_reais = float(reg.faturamento_sem_esg)
            com_esg_reais = float(reg.faturamento_com_esg)
            origem = 'Informado'
        else:
            fator_ano = (1 + taxa_crescimento) ** idx
            sem_esg_reais = base_referencia * fator_ano
            progresso_esg = (idx + 1) / len(anos)
            com_esg_reais = sem_esg_reais + (ganho_referencia * progresso_esg * fator_ano)
            origem = 'Calculado'

        valores_sem_esg.append(round(sem_esg_reais / 1000, 1))
        valores_com_esg.append(round(com_esg_reais / 1000, 1))

        linhas_historico.append({
            'ano': ano,
            'sem_esg': f"{reg.faturamento_sem_esg:.2f}" if reg else '',
            'com_esg': f"{reg.faturamento_com_esg:.2f}" if reg else '',
            'origem': origem,
        })

    return {
        'dados_obj': dados,
        'tem_dados_reais': tem_dados_reais,
        'labels_anos': labels_anos,
        'valores_sem_esg': valores_sem_esg,
        'valores_com_esg': valores_com_esg,
        'faturamento_anual_base': round(faturamento_anual_base, 2),
        'ganho_anual_esg': round(ganho_anual_esg, 2),
        'economia_mensal_total': round(economia_mensal_total, 2),
        'detalhamento_ganhos': detalhamento_ganhos,
        'linhas_historico': linhas_historico,
    }