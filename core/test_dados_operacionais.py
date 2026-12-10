from django.contrib.auth.models import User
from django.test import TestCase

from core.models import DadosFinanceirosEmpresa, Empresa


class DadosOperacionaisTests(TestCase):

    def setUp(self):
        self.usuario = User.objects.create_user(username="dono", password="senha_teste_123")
        self.empresa = Empresa.objects.create(nome_empresa="Empresa Teste", cidade_estado="Recife - PE")
        self.empresa.donos.add(self.usuario)
        self.client.force_login(self.usuario)

    def _pagina(self):
        return self.client.get("/perfil/?aba=financeiro").content.decode()

    def test_sem_acoes_custos_ficam_recolhidos(self):
        pagina = self._pagina()
        self.assertIn("Faturamento médio por mês", pagina)
        self.assertNotIn("Reduzido por:", pagina)
        self.assertIn("Ainda não entra no cálculo", pagina)
        # Campos do novo custo começam escondidos atrás do botão
        self.assertIn('id="custo-extra-novo" hidden', pagina)

    def test_custo_aparece_quando_acao_ligada_esta_marcada(self):
        self.empresa.esg_07_aeradores_torneiras = True
        self.empresa.save()
        pagina = self._pagina()
        self.assertIn("Reduzido por: Aeradores nas Torneiras", pagina)

    def test_salvar_mantem_todos_os_campos(self):
        self.client.post("/perfil/?aba=financeiro", {
            "salvar_dados_financeiros": "1",
            "faturamento_mensal": "25000",
            "custo_mensal_insumos": "8000",
            "custo_mensal_energia": "1400",
            "custo_mensal_agua": "450",
            "custo_mensal_embalagens": "900",
        })
        dados = DadosFinanceirosEmpresa.objects.get(empresa=self.empresa)
        self.assertEqual(dados.faturamento_mensal, 25000)
        self.assertEqual(dados.custo_mensal_agua, 450)

    def test_ajustes_avancados_sairam_da_tela(self):
        pagina = self._pagina()
        self.assertNotIn("Ajustes avançados", pagina)
        self.assertNotIn("receita_extra_esg_mensal", pagina)
        self.assertIn("calculados automaticamente", pagina)

    def test_custo_extra_entra_na_categoria_escolhida(self):
        from core.rentabilidade import calcular_rentabilidade_esg
        self.empresa.esg_11_apagando_luz = True  # reduz 6% da energia
        self.empresa.save()
        DadosFinanceirosEmpresa.objects.update_or_create(
            empresa=self.empresa, defaults={"faturamento_mensal": 20000, "custo_mensal_energia": 1000})

        resposta = self.client.post("/perfil/?aba=financeiro", {
            "adicionar_custo_extra": "1",
            "extra-nome": "Ar-condicionado do salão",
            "extra-categoria": "energia",
            "extra-valor_mensal": "500",
        })
        self.assertEqual(resposta.status_code, 302)
        dados = DadosFinanceirosEmpresa.objects.get(empresa=self.empresa)
        self.assertEqual(dados.custos_extras.count(), 1)

        # (1000 + 500) x 6% = 90 por mês
        self.assertEqual(calcular_rentabilidade_esg(self.empresa)["economia_mensal_total"], 90.0)
        self.assertIn("Ar-condicionado do salão", self._pagina())

        custo = dados.custos_extras.get()
        self.client.post("/perfil/?aba=financeiro", {"remover_custo_extra": custo.pk})
        self.assertEqual(dados.custos_extras.count(), 0)

    def test_custo_extra_invalido_mostra_erro(self):
        resposta = self.client.post("/perfil/?aba=financeiro", {
            "adicionar_custo_extra": "1",
            "extra-nome": "Gás",
            "extra-categoria": "energia",
            "extra-valor_mensal": "0",
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Informe um valor maior que zero.")
        # Com erro, os campos já vêm abertos
        self.assertContains(resposta, 'id="custo-extra-novo">')

    def test_ganho_extra_manual_antigo_nao_entra_mais(self):
        from core.rentabilidade import calcular_rentabilidade_esg
        DadosFinanceirosEmpresa.objects.update_or_create(
            empresa=self.empresa, defaults={"faturamento_mensal": 20000, "receita_extra_esg_mensal": 999})
        self.assertEqual(calcular_rentabilidade_esg(self.empresa)["economia_mensal_total"], 0.0)

    def test_crescimento_pelo_historico(self):
        from core.models import HistoricoRentabilidadeAnual
        from core.rentabilidade import calcular_rentabilidade_esg
        self.assertEqual(calcular_rentabilidade_esg(self.empresa)["taxa_crescimento"], 3.0)
        HistoricoRentabilidadeAnual.objects.create(empresa=self.empresa, ano=2022, faturamento_sem_esg=100000)
        HistoricoRentabilidadeAnual.objects.create(empresa=self.empresa, ano=2024, faturamento_sem_esg=121000)
        resultado = calcular_rentabilidade_esg(self.empresa)
        # 100 mil -> 121 mil em 2 anos = 10% ao ano
        self.assertEqual(resultado["taxa_crescimento"], 10.0)
        self.assertTrue(resultado["crescimento_do_historico"])



class GraficoPeriodoTests(TestCase):

    def setUp(self):
        from django.utils import timezone
        self.ano = timezone.now().year
        self.usuario = User.objects.create_user(username="dono3", password="senha_teste_123")
        self.empresa = Empresa.objects.create(nome_empresa="Empresa Graf", cidade_estado="Recife - PE")
        self.empresa.donos.add(self.usuario)
        self.client.force_login(self.usuario)

    def _serie(self):
        from core.rentabilidade import calcular_rentabilidade_esg
        return calcular_rentabilidade_esg(self.empresa)["serie"]

    def test_serie_tem_10_anos_passados_e_6_de_projecao(self):
        serie = self._serie()
        self.assertEqual(len(serie["anos"]), 16)
        self.assertEqual(serie["anos"][serie["indice_atual"]], str(self.ano))
        self.assertEqual(serie["anos"][-1], str(self.ano + 6))
        self.assertEqual(serie["origem"][-1], "Projeção")

    def test_projecao_cresce_na_taxa_do_historico(self):
        from core.models import HistoricoRentabilidadeAnual
        HistoricoRentabilidadeAnual.objects.create(
            empresa=self.empresa, ano=self.ano - 2, faturamento_sem_esg=100000, faturamento_com_esg=100000)
        HistoricoRentabilidadeAnual.objects.create(
            empresa=self.empresa, ano=self.ano, faturamento_sem_esg=121000, faturamento_com_esg=130000)
        serie = self._serie()
        i = serie["indice_atual"]
        # 10% ao ano a partir do ano atual: 121 mil -> 133,1 mil
        self.assertEqual(serie["sem_esg"][i], 121.0)
        self.assertEqual(serie["sem_esg"][i + 1], 133.1)
        # O ganho com ESG (9 mil) cresce junto: 9,9 mil a mais
        self.assertEqual(serie["com_esg"][i + 1], 143.0)

    def test_historico_salva_ano_de_9_anos_atras(self):
        antigo = self.ano - 9
        self.client.post("/perfil/?aba=financeiro", {
            "salvar_historico_anual": "1",
            f"sem_esg_{antigo}": "50000",
            f"com_esg_{antigo}": "52000",
        })
        serie = self._serie()
        self.assertEqual(serie["origem"][0], "Informado")
        self.assertEqual(serie["sem_esg"][0], 50.0)

    def test_pagina_tem_controles_de_periodo(self):
        pagina = self.client.get("/perfil/").content.decode()
        self.assertIn('data-periodo="10"', pagina)
        self.assertIn("Projeção dos próximos 6 anos", pagina)

    def test_ano_atual_vale_o_faturamento_real(self):
        DadosFinanceirosEmpresa.objects.update_or_create(
            empresa=self.empresa, defaults={"faturamento_mensal": 25000})
        serie = self._serie()
        i = serie["indice_atual"]
        self.assertEqual(serie["sem_esg"][i], 300.0)          # 25 mil x 12
        self.assertEqual(serie["sem_esg"][i - 1], 291.3)      # 300 / 1,03

    def test_sem_dados_marca_exemplo(self):
        from core.rentabilidade import calcular_rentabilidade_esg
        self.assertTrue(calcular_rentabilidade_esg(self.empresa)["exemplo"])
        self.assertContains(self.client.get("/perfil/"), "Exemplo ilustrativo.")

    def test_so_historico_usa_historico_como_base(self):
        from core.models import HistoricoRentabilidadeAnual
        from core.rentabilidade import calcular_rentabilidade_esg
        HistoricoRentabilidadeAnual.objects.create(
            empresa=self.empresa, ano=self.ano - 1, faturamento_sem_esg=200000, faturamento_com_esg=210000)
        r = calcular_rentabilidade_esg(self.empresa)
        self.assertFalse(r["exemplo"])
        i = r["serie"]["indice_atual"]
        self.assertEqual(r["serie"]["sem_esg"][i], 206.0)     # 200 mil + 3%
        self.assertNotContains(self.client.get("/perfil/"), "Exemplo ilustrativo.")

    def test_historico_aceita_valor_com_separador_de_milhar(self):
        self.client.post("/perfil/?aba=financeiro", {
            "salvar_historico_anual": "1",
            f"sem_esg_{self.ano - 1}": "250.000,00",
            f"com_esg_{self.ano - 1}": "255.500,50",
        })
        from core.models import HistoricoRentabilidadeAnual
        h = HistoricoRentabilidadeAnual.objects.get(empresa=self.empresa, ano=self.ano - 1)
        self.assertEqual(h.faturamento_sem_esg, 250000)
        self.assertEqual(str(h.faturamento_com_esg), "255500.50")
        # E volta para a tela já com o separador
        self.assertContains(self.client.get("/perfil/?aba=financeiro"), 'value="250.000,00"')
