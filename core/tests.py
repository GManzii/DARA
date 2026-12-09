import base64
import json
import os
import shutil
import tempfile
from unittest import mock

from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from . import pedro
from .models import Conversa, Empresa, Funcionario, PerfilUsuario


def resposta_gemini(texto):
    """Simula a resposta HTTP da API do Gemini."""
    corpo = json.dumps({"candidates": [{"content": {"parts": [{"text": texto}]}}]})
    resposta = mock.MagicMock()
    resposta.read.return_value = corpo.encode("utf-8")
    resposta.__enter__.return_value = resposta
    return resposta


@override_settings(GEMINI_API_KEY="chave-de-teste", GEMINI_MODEL="modelo-teste")
class PedroTests(TestCase):

    def setUp(self):
        cache.clear()
        self.dono = User.objects.create_user("dono@teste.com", password="senha12345", first_name="Ana")
        self.empresa = Empresa.objects.create(
            nome_empresa="Padaria Sol", cidade_estado="Recife - PE",
            segmento="padaria", esg_02_separacao_lixo=True,
        )
        self.empresa.donos.add(self.dono)

    def perguntar(self, mensagem):
        return self.client.post(
            reverse("pedro_perguntar"),
            data=json.dumps({"mensagem": mensagem}),
            content_type="application/json",
        )

    def test_chat_exige_login(self):
        resposta = self.client.get(reverse("pedro_chat"))
        self.assertRedirects(resposta, reverse("entrar") + "?next=" + reverse("pedro_chat"),
                             fetch_redirect_response=False)

    def test_perguntar_sem_login_retorna_401(self):
        self.assertEqual(self.perguntar("Oi").status_code, 401)

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_pergunta_e_resposta_ficam_no_historico(self, urlopen):
        urlopen.return_value = resposta_gemini("Comece pelos **Pilares ESG**!")
        self.client.force_login(self.dono)

        resposta = self.perguntar("Por onde começo?")

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["resposta"], "Comece pelos **Pilares ESG**!")

        # O contexto da empresa vai junto para o Gemini, e a chave vai no cabeçalho
        requisicao = urlopen.call_args[0][0]
        corpo = json.loads(requisicao.data)
        instrucoes = corpo["systemInstruction"]["parts"][0]["text"]
        self.assertIn("Padaria Sol", instrucoes)
        self.assertIn("realizadas: Separação Simples de Lixo", instrucoes)
        self.assertEqual(requisicao.get_header("X-goog-api-key"), "chave-de-teste")
        self.assertNotIn("chave-de-teste", requisicao.full_url)

        conversa = self.dono.conversas.get(tipo=Conversa.TIPO_PEDRO)
        self.assertEqual(list(conversa.mensagens.values_list("autor_id", flat=True)), [self.dono.pk, None])
        self.assertContains(
            self.client.get(reverse("conversa_detalhe", args=[conversa.pk])),
            "Por onde começo?",
        )

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_colaborador_tambem_conversa(self, urlopen):
        urlopen.return_value = resposta_gemini("Olá!")
        colaborador = User.objects.create_user("colab@teste.com", password="senha12345")
        Funcionario.objects.create(usuario=colaborador, empresa=self.empresa)
        self.client.force_login(colaborador)

        self.assertEqual(self.perguntar("Oi").status_code, 200)
        instrucoes = json.loads(urlopen.call_args[0][0].data)["systemInstruction"]["parts"][0]["text"]
        self.assertIn("colaborador(a)", instrucoes)

        pagina = self.client.get(reverse("area_funcionario"), follow=True)
        self.assertRedirects(pagina, reverse("perfil"))
        self.assertContains(pagina, "Como posso ajudar hoje?")

    def test_pergunta_vazia_ou_longa(self):
        self.client.force_login(self.dono)
        self.assertEqual(self.perguntar("   ").status_code, 400)
        self.assertEqual(self.perguntar("a" * 1001).status_code, 400)

    @override_settings(GEMINI_API_KEY="")
    def test_sem_chave_mostra_mensagem_amigavel(self):
        self.client.force_login(self.dono)
        resposta = self.perguntar("Oi")
        self.assertEqual(resposta.status_code, 503)
        self.assertIn("GEMINI_API_KEY", resposta.json()["erro"])

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_limite_de_perguntas(self, urlopen):
        urlopen.return_value = resposta_gemini("Ok")
        self.client.force_login(self.dono)
        with mock.patch("core.views.PEDRO_LIMITE_PERGUNTAS", 2):
            self.assertEqual(self.perguntar("1").status_code, 200)
            self.assertEqual(self.perguntar("2").status_code, 200)
            self.assertEqual(self.perguntar("3").status_code, 429)

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_timeout_vira_mensagem_amigavel(self, urlopen):
        import socket
        urlopen.side_effect = socket.timeout("The read operation timed out")
        self.client.force_login(self.dono)
        resposta = self.perguntar("Oi")
        self.assertEqual(resposta.status_code, 503)
        self.assertIn("sem conexão", resposta.json()["erro"])

    def test_limpar_conversa(self):
        self.client.force_login(self.dono)
        conversa = Conversa.objects.create(nome="Pedro", tipo=Conversa.TIPO_PEDRO)
        conversa.participantes.add(self.dono)
        conversa.mensagens.create(autor=self.dono, texto="Pergunta salva")
        sessao = self.client.session
        sessao["pedro_historico"] = [{"autor": "usuario", "texto": "Oi", "hora": ""}]
        sessao.save()
        self.client.post(reverse("pedro_limpar"))
        self.assertNotIn("pedro_historico", self.client.session)
        self.assertFalse(conversa.mensagens.exists())

    def test_card_no_inicio_e_login_volta_para_o_chat(self):
        self.assertContains(self.client.get(reverse("landing")), reverse("pedro_chat"))
        resposta = self.client.post(
            reverse("entrar") + "?next=" + reverse("pedro_chat"),
            {"username": "dono@teste.com", "password": "senha12345", "next": reverse("pedro_chat")},
        )
        self.assertRedirects(resposta, reverse("pedro_chat"), fetch_redirect_response=False)
        self.client.force_login(self.dono)
        self.assertContains(self.client.get(reverse("home")), "Como posso ajudar hoje?")


@override_settings(GEMINI_API_KEY="chave-de-teste", GEMINI_MODEL="modelo-teste")
class ConversaPedroTests(TestCase):
    """O chat do Pedro dentro da aba "Conversas" (mensagens ficam no banco)."""

    def setUp(self):
        cache.clear()
        self.dono = User.objects.create_user(
            "dono2@teste.com", password="senha12345", first_name="Bia"
        )
        empresa = Empresa.objects.create(
            nome_empresa="Bar do Zé", cidade_estado="Olinda - PE", segmento="bar",
        )
        empresa.donos.add(self.dono)
        self.conversa = Conversa.objects.create(tipo=Conversa.TIPO_PEDRO, nome="Pedro")
        self.conversa.participantes.add(self.dono)
        self.client.force_login(self.dono)
        self.url = reverse("conversa_detalhe", args=[self.conversa.pk])

    def test_pagina_mostra_campo_de_envio(self):
        self.assertContains(self.client.get(self.url), 'id="form-chat-pedro"')

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_pergunta_recebe_resposta_e_fica_no_historico(self, urlopen):
        urlopen.return_value = resposta_gemini("Comece pelos **Pilares ESG**!")

        resposta = self.client.post(self.url, {"texto": "Por onde começo?"})

        self.assertRedirects(resposta, self.url)
        mensagens = list(self.conversa.mensagens.all())
        self.assertEqual([m.autor for m in mensagens], [self.dono, None])
        self.assertEqual(mensagens[0].texto, "Por onde começo?")
        self.assertEqual(mensagens[1].texto, "Comece pelos **Pilares ESG**!")
        # A resposta aparece formatada (negrito), não com os asteriscos
        self.assertContains(self.client.get(self.url), "<strong>Pilares ESG</strong>")

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_resposta_usa_o_historico_da_conversa(self, urlopen):
        urlopen.return_value = resposta_gemini("Ok")
        self.client.post(self.url, {"texto": "Primeira"})
        self.client.post(self.url, {"texto": "Segunda"})

        corpo = json.loads(urlopen.call_args[0][0].data)
        enviado = [(c["role"], c["parts"][0]["text"]) for c in corpo["contents"]]
        self.assertEqual(enviado, [
            ("user", "Primeira"),
            ("model", "Ok"),
            ("user", "Segunda"),
        ])

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_erro_do_pedro_aparece_e_nao_cria_resposta_falsa(self, urlopen):
        import socket
        urlopen.side_effect = socket.timeout("demorou")

        resposta = self.client.post(self.url, {"texto": "Oi"}, follow=True)

        self.assertContains(resposta, "sem conexão")
        self.assertEqual(self.conversa.mensagens.count(), 1)  # só a pergunta

    @mock.patch("core.pedro.urllib.request.urlopen")
    def test_limite_de_perguntas(self, urlopen):
        urlopen.return_value = resposta_gemini("Ok")
        with mock.patch("core.views.PEDRO_LIMITE_PERGUNTAS", 1):
            self.client.post(self.url, {"texto": "1"})
            resposta = self.client.post(self.url, {"texto": "2"}, follow=True)

        self.assertContains(resposta, "muitas perguntas")
        # pergunta + resposta da primeira; a segunda não foi enviada
        self.assertEqual(self.conversa.mensagens.count(), 2)

    def test_nao_deixa_ver_conversa_de_outro_usuario(self):
        outro = User.objects.create_user("outro@teste.com", password="senha12345")
        self.client.force_login(outro)
        self.assertEqual(self.client.post(self.url, {"texto": "Oi"}).status_code, 404)


class FormatarRespostaTests(SimpleTestCase):
    """Formatação da resposta do Pedro, usada na aba Conversas."""

    def test_negrito_listas_e_escaping(self):
        html = pedro.formatar_resposta(
            "**Oi**\n- item 1\n- item 2\n<script>alert(1)</script>"
        )
        self.assertIn("<strong>Oi</strong>", html)
        self.assertIn("• item 1<br>• item 2", html)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)


# PNG 1x1 válido, para o Pillow aceitar como imagem
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


class FotosTests(TestCase):
    """Foto de perfil (qualquer usuário) e foto da empresa (só o dono)."""

    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()

        self.dono = User.objects.create_user("dono.foto@teste.com", password="senha12345")
        self.empresa = Empresa.objects.create(
            nome_empresa="Empresa Foto", cidade_estado="Recife - PE"
        )
        self.empresa.donos.add(self.dono)

        self.colaborador = User.objects.create_user("colab.foto@teste.com", password="senha12345")
        Funcionario.objects.create(usuario=self.colaborador, empresa=self.empresa)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def foto(self, nome="foto.png"):
        return SimpleUploadedFile(nome, PNG_1X1, content_type="image/png")

    def test_dono_envia_logo_da_empresa(self):
        self.client.force_login(self.dono)
        resposta = self.client.post(reverse("perfil"), {"logo": self.foto()})
        self.assertEqual(resposta.status_code, 302)
        self.empresa.refresh_from_db()
        self.assertTrue(self.empresa.logo)
        self.assertTrue(os.path.exists(self.empresa.logo.path))

    def test_colaborador_nao_altera_logo_da_empresa(self):
        self.client.force_login(self.colaborador)
        resposta = self.client.post(reverse("perfil"), {"logo": self.foto()})
        self.assertEqual(resposta.status_code, 302)
        self.empresa.refresh_from_db()
        self.assertFalse(self.empresa.logo)

    def test_dono_remove_logo_da_empresa(self):
        self.empresa.logo = self.foto()
        self.empresa.save()
        caminho = self.empresa.logo.path

        self.client.force_login(self.dono)
        resposta = self.client.post(reverse("perfil"), {"remover_logo": "1"})
        self.assertEqual(resposta.status_code, 302)

        self.empresa.refresh_from_db()
        self.assertFalse(self.empresa.logo)
        self.assertFalse(os.path.exists(caminho))

    def test_usuario_remove_foto_de_perfil(self):
        perfil = PerfilUsuario.objects.create(usuario=self.colaborador, foto=self.foto())
        caminho = perfil.foto.path

        self.client.force_login(self.colaborador)
        resposta = self.client.post(reverse("perfil"), {"remover_foto_perfil": "1"})
        self.assertEqual(resposta.status_code, 302)

        perfil.refresh_from_db()
        self.assertFalse(perfil.foto)
        self.assertFalse(os.path.exists(caminho))

    def test_colaborador_ve_logo_sem_poder_alterar(self):
        self.empresa.logo = self.foto()
        self.empresa.save()

        self.client.force_login(self.colaborador)
        resposta = self.client.get(reverse("perfil"))

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "empresa-foto")
        self.assertContains(resposta, self.empresa.logo.url)
        self.assertNotContains(resposta, "logo-empresa")

    def test_trocar_foto_apaga_arquivo_antigo(self):
        self.client.force_login(self.dono)
        self.client.post(reverse("perfil"), {"foto": self.foto("a.png")})

        perfil = PerfilUsuario.objects.get(usuario=self.dono)
        antigo = perfil.foto.path

        self.client.post(reverse("perfil"), {"foto": self.foto("b.png")})

        perfil.refresh_from_db()
        self.assertNotEqual(perfil.foto.path, antigo)
        self.assertFalse(os.path.exists(antigo))

