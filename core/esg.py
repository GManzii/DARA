"""Catálogo único das ações ESG do checklist (aba Pilares).

Cada ação tem um nível (que define os pontos) e um ou mais pilares.
Uma ação com mais de um pilar aparece em todas as abas desses pilares,
mas é um único campo na empresa e só pontua uma vez.
"""

NIVEIS = {
    'baixa': {'nome': 'Básica', 'pontos': 13},
    'media': {'nome': 'Média', 'pontos': 7},
    'alta': {'nome': 'Alta', 'pontos': 6},
}

PILARES = {
    'E': {'chave': 'ambiental', 'nome': 'Ambiental'},
    'S': {'chave': 'social', 'nome': 'Social'},
    'G': {'chave': 'governanca', 'nome': 'Governança'},
}

ACOES = [
    # 🟢 Ações Baixas / Básicas — custo zero ou baixíssimo, foco em rotina
    ('esg_01_higiene_manipulacao', 'baixa', 'SG', 'Higiene e Manipulação Segura',
     'Garantir que 100% da equipe siga as normas de higiene e controle de temperatura dos alimentos.'),
    ('esg_02_separacao_lixo', 'baixa', 'E', 'Separação Simples de Lixo',
     'Ter lixeiras separadas para recicláveis e orgânicos na cozinha e no atendimento.'),
    ('esg_03_coleta_oleo', 'baixa', 'E', 'Coleta de Óleo Usado',
     'Armazenar o óleo em bombonas/pet e entregar para coletores locais habilitados.'),
    ('esg_04_combate_desperdicio', 'baixa', 'ES', 'Combate ao Desperdício Visível',
     'Usar placas ou avisos gentis no salão/buffet convidando o cliente a evitar sobras.'),
    ('esg_05_cardapio_transparente', 'baixa', 'GS', 'Cardápio Transparente',
     'Sinalizar claramente ingredientes, pratos vegetarianos/veganos e presença de alergênicos (lactose, glúten, castanhas).'),
    ('esg_06_recibos_digitais', 'baixa', 'E', 'Comandas e Recibos Digitais',
     'Priorizar comandas eletrônicas ou envio de nota por e-mail/WhatsApp para economizar papel.'),
    ('esg_07_aeradores_torneiras', 'baixa', 'E', 'Aeradores nas Torneiras',
     'Instalar adaptadores baratinhos nas pias da cozinha e banheiros para reduzir a vazão de água.'),
    ('esg_08_organizacao_pvps', 'baixa', 'G', 'Organização PVPS no Estoque',
     'Aplicar rigorosamente a regra "Primeiro que Vence, Primeiro que Sai" para evitar perda de validade.'),
    ('esg_09_descarte_lampadas_baterias', 'baixa', 'E', 'Descarte de Lâmpadas e Baterias',
     'Guardar pilhas e lâmpadas queimadas em caixa separada e levar a pontos de coleta da cidade.'),
    ('esg_10_caixa_sugestoes', 'baixa', 'GS', 'Caixa de Sugestões/Denúncias',
     'Ter um canal simples (caixinha física ou número de WhatsApp) para escutar a equipe de forma aberta.'),
    ('esg_11_apagando_luz', 'baixa', 'E', 'Apagando a Luz',
     'Rotina de desligar equipamentos e luzes de ambientes que não estão em uso (estoque, vestiário, salão fora de pico).'),
    ('esg_12_uso_consciente_embalagens', 'baixa', 'E', 'Uso Consciente de Embalagens',
     'Pergunta padrão no delivery: "Precisa de talheres descartáveis e guardanapos extras?" em vez de mandar por padrão.'),

    # 🟡 Ações Médias — processos de gestão e engajamento local
    ('esg_13_doacao_excedente', 'media', 'S', 'Doação do Excedente Limpo',
     'Doar alimentos não servidos (que mantiveram controle térmico) para ONGs ou abrigos locais.'),
    ('esg_14_troca_descartaveis', 'media', 'E', 'Troca Gradual de Descartáveis',
     'Substituir sacolas e embalagens de plástico por papel kraft ou materiais biodegradáveis.'),
    ('esg_15_apoio_anti_lesao', 'media', 'S', 'Compressas e Apoio Anti-Lesão',
     'Pausas ativas e orientação postural para cozinheiros e atendentes que passam horas em pé.'),
    ('esg_16_compra_produtor_local', 'media', 'ES', 'Compra na Feira/Produtor Local',
     'Comprar hortifrúti diretamente de feirantes ou pequenos produtores do bairro/região.'),
    ('esg_17_planilha_perdas', 'media', 'G', 'Planilha de Perdas na Produção',
     'Pesar e registrar diariamente o que vai para o lixo na pré-preparação (cascas, aparas) para readequar compras.'),
    ('esg_18_compostagem_basica', 'media', 'E', 'Compostagem Básica',
     'Separar restos vegetais/cascas não temperadas para entregar a hortas comunitárias ou composteiras locais.'),
    ('esg_19_folga_aniversario_bem_estar', 'media', 'S', 'Folga de Aniversário ou Benefício Bem-Estar',
     'Oferecer folga no aniversário ou pequenos incentivos de saúde/estudo para os funcionários.'),
    ('esg_20_treinamento_diversidade', 'media', 'S', 'Treinamento Sobre Diversidade',
     'Conversa ou treinamento básico com a equipe sobre respeito e atendimento inclusivo a todos os clientes.'),

    # 🔴 Ações Altas — investimentos e decisões de médio prazo
    ('esg_21_ovos_cage_free_compra_etica', 'alta', 'EG', 'Ovos Cage-Free e Compra Ética',
     'Priorizar a compra exclusiva de ovos de galinhas livres de gaiola e carnes de fornecedores auditados.'),
    ('esg_22_equipamentos_inverter', 'alta', 'E', 'Equipamentos Inverter/Eficientes',
     'Substituir geladeiras antigas, freezers ou ar-condicionado por modelos com selo Procel A / Inverter.'),
    ('esg_23_opcoes_plant_based', 'alta', 'ES', 'Opções Plant-Based no Cardápio',
     'Desenvolver e promover pratos saborosos 100% à base de plantas para incentivar a redução do consumo de carne.'),
    ('esg_24_selo_certificacao_local', 'alta', 'GE', 'Selo ou Certificação Local',
     'Obter um selo municipal de vigilância/sustentabilidade ou certificação de Lixo Zero para a empresa.'),
    ('esg_25_energia_solar', 'alta', 'E', 'Uso de Energia Solar (Alugada ou Própria)',
     'Aderir a cooperativas de energia solar regional para abater a conta de luz com fonte 100% limpa.'),
]


def acoes():
    """Lista de dicionários com os dados de cada ação (uma cópia nova a cada chamada)."""
    lista = []
    for campo, nivel, siglas, titulo, descricao in ACOES:
        lista.append({
            'campo': campo,
            'titulo': titulo,
            'descricao': descricao,
            'nivel': nivel,
            'nivel_nome': NIVEIS[nivel]['nome'],
            'pontos': NIVEIS[nivel]['pontos'],
            'siglas': list(siglas),
            'pilares': [PILARES[s]['chave'] for s in siglas],
            'pilares_nomes': [PILARES[s]['nome'] for s in siglas],
        })
    return lista


def acoes_por_pilar():
    """{'ambiental': [...], 'social': [...], 'governanca': [...]} na ordem do catálogo."""
    por_pilar = {p['chave']: [] for p in PILARES.values()}
    for acao in acoes():
        for chave in acao['pilares']:
            por_pilar[chave].append(dict(acao))
    return por_pilar


def pontuacao(empresa):
    return sum(
        NIVEIS[nivel]['pontos']
        for campo, nivel, *_ in ACOES
        if getattr(empresa, campo, False)
    )


PONTUACAO_MAXIMA = sum(NIVEIS[nivel]['pontos'] for _, nivel, *_ in ACOES)


# Níveis de maturidade (mesmas regras mostradas na aba Pilares).
# O nível depende só da pontuação: basta chegar à meta de pontos.
NIVEIS_MATURIDADE = [
    {'numero': 1, 'classe': 'bronze', 'nome': 'Cozinha Consciente', 'medalha': 'Bronze', 'pontos_min': 50},
    {'numero': 2, 'classe': 'prata', 'nome': 'Gestão Sustentável', 'medalha': 'Prata', 'pontos_min': 91},
    {'numero': 3, 'classe': 'ouro', 'nome': 'Referência Local', 'medalha': 'Ouro', 'pontos_min': 131},
]

NIVEL_INICIAL = {'numero': 0, 'classe': 'inicial', 'nome': 'Primeiros passos', 'medalha': '', 'pontos_min': 0}


def nivel_maturidade(empresa):
    """Nível atual da empresa, com pontos e quanto falta para o próximo."""
    pontos = pontuacao(empresa)

    atual, proximo = NIVEL_INICIAL, None
    for nivel in NIVEIS_MATURIDADE:
        if pontos >= nivel['pontos_min']:
            atual = nivel
        else:
            proximo = nivel
            break

    if proximo:
        faltam = proximo['pontos_min'] - pontos
        # Progresso dentro da faixa entre o nível atual e o próximo
        faixa = proximo['pontos_min'] - atual['pontos_min']
        percentual = int((pontos - atual['pontos_min']) * 100 / faixa)
    else:
        faltam, percentual = 0, 100

    return {
        **atual,
        'pontos': pontos,
        'proximo': proximo,
        'faltam': faltam,
        'percentual': percentual,
    }


def resumo_por_pilar(empresa):
    """Ações cumpridas em cada pilar, para comparar o equilíbrio entre E, S e G.

    Uma ação de dois pilares conta nos dois.
    """
    resumo = []
    for sigla, pilar in PILARES.items():
        acoes_pilar = [a for a in acoes() if sigla in a['siglas']]
        concluidas = sum(1 for a in acoes_pilar if getattr(empresa, a['campo'], False))
        total = len(acoes_pilar)
        resumo.append({
            'sigla': sigla,
            'chave': pilar['chave'],
            'nome': pilar['nome'],
            'concluidas': concluidas,
            'total': total,
            'percentual': int(concluidas * 100 / total) if total else 0,
        })
    return resumo


def equilibrio_pilares(resumo):
    """Pilar mais avançado e o que precisa de atenção (None se estão iguais)."""
    ordenados = sorted(resumo, key=lambda p: p['percentual'])
    if ordenados[0]['percentual'] == ordenados[-1]['percentual']:
        return None
    return {'forte': ordenados[-1], 'fraco': ordenados[0]}
