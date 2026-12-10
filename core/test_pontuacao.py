from django.contrib.auth.models import User
from django.test import LiveServerTestCase
from playwright.sync_api import sync_playwright, expect

from core.models import Empresa


class PontuacaoE2ETest(LiveServerTestCase):

    def setUp(self):
        # Create a manager in the temporary test database
        self.usuario = User.objects.create_user(
            username="gestor_teste",
            password="senha_teste_123"
        )

        # Create a company
        self.empresa = Empresa.objects.create(
            nome_empresa="Empresa Teste",
            cidade_estado="Recife - PE"
        )

        # Associate the manager with the company
        self.empresa.donos.add(self.usuario)

    def test_pontuacao_inicial(self):
        # No ESG actions have been completed
        self.assertEqual(self.empresa.pontuacao_total, 0)

    def test_pontuacao_apos_acao(self):
        # Complete one low-priority action
        self.empresa.esg_01_higiene_manipulacao = True
        self.empresa.save()

        # Verify the calculated score
        self.assertEqual(self.empresa.pontuacao_total, 13)
    def test_pontos_por_nivel(self):
        # Básica = 13, Média = 7, Alta = 6
        self.empresa.esg_02_separacao_lixo = True        # básica
        self.empresa.esg_13_doacao_excedente = True      # média
        self.empresa.esg_25_energia_solar = True         # alta
        self.empresa.save()
        self.assertEqual(self.empresa.pontuacao_total, 13 + 7 + 6)

    def test_pontuacao_maxima(self):
        # 12 básicas x 13 + 8 médias x 7 + 5 altas x 6
        self.assertEqual(self.empresa.pontuacao_maxima, 242)

    def test_acao_de_dois_pilares_aparece_nas_duas_abas_e_pontua_uma_vez(self):
        self.client.force_login(self.usuario)
        resposta = self.client.post(
            "/pilares/",
            {"pilar": "governanca", "esg_10_caixa_sugestoes": "on"},
        )
        self.assertEqual(resposta.status_code, 302)
        self.empresa.refresh_from_db()
        self.assertTrue(self.empresa.esg_10_caixa_sugestoes)
        self.assertEqual(self.empresa.pontuacao_total, 13)

        pagina = self.client.get("/pilares/").content.decode()
        social = pagina.split('id="form-social"')[1].split("</form>")[0]
        governanca = pagina.split('id="form-governanca"')[1].split("</form>")[0]
        self.assertIn('name="esg_10_caixa_sugestoes"', social)
        self.assertIn('name="esg_10_caixa_sugestoes"', governanca)

    def _marcar(self, campos):
        for campo in campos:
            setattr(self.empresa, campo, True)
        self.empresa.save()

    def test_nivel_inicial_abaixo_de_50_pontos(self):
        self._marcar(["esg_01_higiene_manipulacao", "esg_02_separacao_lixo", "esg_03_coleta_oleo"])
        nivel = self.empresa.nivel_maturidade  # 39 pontos
        self.assertEqual(nivel["numero"], 0)
        self.assertEqual(nivel["faltam"], 11)

    def test_nivel_bronze_a_partir_de_50_pontos(self):
        self._marcar(["esg_01_higiene_manipulacao", "esg_02_separacao_lixo",
                      "esg_03_coleta_oleo", "esg_04_combate_desperdicio"])
        nivel = self.empresa.nivel_maturidade  # 52 pontos
        self.assertEqual(nivel["numero"], 1)
        self.assertEqual(nivel["proximo"]["numero"], 2)
        self.assertEqual(nivel["faltam"], 39)

    def test_nivel_prata_acima_de_90_pontos(self):
        campos = [f.name for f in Empresa._meta.fields if f.name[:6] in
                  [f"esg_{i:02d}" for i in range(1, 8)]]
        self._marcar(campos)  # 7 x 13 = 91 pontos
        self.assertEqual(self.empresa.nivel_maturidade["numero"], 2)

    def test_nivel_ouro_acima_de_130_pontos(self):
        campos = [f.name for f in Empresa._meta.fields if f.name.startswith("esg_")]
        self._marcar(campos)
        nivel = self.empresa.nivel_maturidade
        self.assertEqual(nivel["numero"], 3)
        self.assertEqual(nivel["pontos"], 242)
        self.assertIsNone(nivel["proximo"])
        self.assertEqual(nivel["faltam"], 0)

    def test_pilares_mostra_quanto_falta(self):
        self._marcar(["esg_01_higiene_manipulacao", "esg_02_separacao_lixo",
                      "esg_03_coleta_oleo", "esg_04_combate_desperdicio"])
        self.client.force_login(self.usuario)
        pagina = self.client.get("/pilares/").content.decode()
        self.assertIn("39 pontos", pagina)
        self.assertIn("Gestão Sustentável (Prata)", pagina)

    def test_card_da_empresa_mostra_nivel_e_pontos(self):
        self._marcar(["esg_01_higiene_manipulacao", "esg_02_separacao_lixo",
                      "esg_03_coleta_oleo", "esg_04_combate_desperdicio"])
        self.client.force_login(self.usuario)
        pagina = self.client.get("/perfil/").content.decode()
        self.assertIn("Nível 1", pagina)
        self.assertIn("52 pontos", pagina)
        self.assertIn("Cozinha Consciente (Bronze)", pagina)

    def test_perfil_mostra_equilibrio_entre_pilares(self):
        # Separação de lixo (E) e Caixa de sugestões (G/S)
        self._marcar(["esg_02_separacao_lixo", "esg_10_caixa_sugestoes"])
        from core import esg
        resumo = {p["sigla"]: p for p in esg.resumo_por_pilar(self.empresa)}
        self.assertEqual((resumo["E"]["concluidas"], resumo["E"]["total"]), (1, 16))
        self.assertEqual((resumo["S"]["concluidas"], resumo["S"]["total"]), (1, 10))
        self.assertEqual((resumo["G"]["concluidas"], resumo["G"]["total"]), (1, 7))
        self.client.force_login(self.usuario)
        pagina = self.client.get("/perfil/").content.decode()
        self.assertIn("Equilíbrio entre os pilares", pagina)
        self.assertIn("Seu pilar mais forte é <strong>Governança</strong>", pagina)
