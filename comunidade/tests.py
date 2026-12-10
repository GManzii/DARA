import base64
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from core.models import Empresa, Funcionario, PerfilUsuario

from .models import Comentario, PerfilComunidade, Publicacao

# PNG de 1x1 pixel
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg=="
)


class ComunidadeBase(TestCase):
    """Dono (Empresa Verde) e colaborador com acesso à comunidade (Empresa Azul)."""

    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()

        self.dono = User.objects.create_user("dono@teste.com", password="senha12345", first_name="Dora")
        self.empresa_dono = Empresa.objects.create(nome_empresa="Empresa Verde", cidade_estado="Recife - PE")
        self.empresa_dono.donos.add(self.dono)

        dono_azul = User.objects.create_user("azul@teste.com", password="senha12345")
        self.empresa_func = Empresa.objects.create(nome_empresa="Empresa Azul", cidade_estado="Olinda - PE")
        self.empresa_func.donos.add(dono_azul)

        self.colab = User.objects.create_user("colab@teste.com", password="senha12345", first_name="Caio")
        Funcionario.objects.create(usuario=self.colab, empresa=self.empresa_func, acesso_comunidade=True)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def foto(self, nome="foto.png"):
        return SimpleUploadedFile(nome, PNG_1X1, content_type="image/png")

    def feed(self, usuario, **params):
        self.client.force_login(usuario)
        return self.client.get(reverse("comunidade_feed"), params)


class FotoENomeDaEmpresaNosComentariosTests(ComunidadeBase):

    def setUp(self):
        super().setUp()
        self.post = Publicacao.objects.create(autor=self.dono, conteudo="Primeiro post")

    def test_comentario_mostra_foto_enviada_no_perfil(self):
        """A foto vem de perfil_usuario (a que o usuário envia na tela de Perfil)."""
        perfil = PerfilUsuario.objects.create(usuario=self.colab, foto=self.foto())
        Comentario.objects.create(usuario=self.colab, publicacao=self.post, conteudo="Boa!")

        resposta = self.feed(self.dono)

        self.assertContains(resposta, f'<img src="{perfil.foto.url}" alt="" class="post-avatar-img">', html=True)

    def test_comentario_usa_foto_da_comunidade_como_reserva(self):
        perfil = PerfilComunidade.objects.create(usuario=self.colab, foto=self.foto())
        Comentario.objects.create(usuario=self.colab, publicacao=self.post, conteudo="Boa!")

        resposta = self.feed(self.dono)

        self.assertContains(resposta, perfil.foto.url)

    def test_comentario_sem_foto_mostra_inicial(self):
        Comentario.objects.create(usuario=self.colab, publicacao=self.post, conteudo="Boa!")

        resposta = self.feed(self.dono)

        self.assertContains(resposta, '<div class="comentario-avatar">')
        self.assertNotContains(resposta, "/media/perfis/")

    def test_comentario_mostra_empresa_do_colaborador(self):
        Comentario.objects.create(usuario=self.colab, publicacao=self.post, conteudo="Boa!")

        resposta = self.feed(self.dono)

        self.assertContains(resposta, '<span class="autor-empresa">· Empresa Azul</span>', html=True)

    def test_post_mostra_empresa_do_dono(self):
        resposta = self.feed(self.colab)

        self.assertContains(resposta, '<span class="autor-empresa">· Empresa Verde</span>', html=True)

    def test_usuario_sem_empresa_nao_mostra_rotulo(self):
        solto = User.objects.create_user("solto@teste.com", password="senha12345")
        Publicacao.objects.all().delete()
        Publicacao.objects.create(autor=solto, conteudo="Post de quem não tem empresa")

        # Parcial: só a lista de posts. A página inteira traz o modelo JS do comentário novo,
        # que também contém essa classe.
        resposta = self.feed(self.dono, atualizar="1")

        self.assertContains(resposta, "Post de quem não tem empresa")
        self.assertNotContains(resposta, "autor-empresa")

    def test_parcial_de_atualizacao_tambem_mostra_foto_e_empresa(self):
        perfil = PerfilUsuario.objects.create(usuario=self.colab, foto=self.foto())
        Comentario.objects.create(usuario=self.colab, publicacao=self.post, conteudo="Boa!")

        resposta = self.feed(self.dono, atualizar="1")

        self.assertContains(resposta, perfil.foto.url)
        self.assertContains(resposta, "· Empresa Azul")

    def test_consultas_nao_crescem_com_o_numero_de_comentarios(self):
        """Foto e empresa de cada autor vêm pré-carregadas: sem N+1."""
        self.client.force_login(self.dono)

        def consultas_do_feed():
            with CaptureQueriesContext(connection) as ctx:
                self.client.get(reverse("comunidade_feed"))
            return len(ctx)

        Comentario.objects.create(usuario=self.colab, publicacao=self.post, conteudo="Um")
        antes = consultas_do_feed()

        for i in range(5):
            outro = User.objects.create_user(f"x{i}@teste.com", password="senha12345")
            Funcionario.objects.create(usuario=outro, empresa=self.empresa_func)
            PerfilUsuario.objects.create(usuario=outro, foto=self.foto(f"f{i}.png"))
            Comentario.objects.create(usuario=outro, publicacao=self.post, conteudo=str(i))
        depois = consultas_do_feed()

        self.assertEqual(antes, depois)


class ComentarioNovoViaAjaxTests(ComunidadeBase):

    def setUp(self):
        super().setUp()
        self.post = Publicacao.objects.create(autor=self.dono, conteudo="Post")

    def comentar(self, usuario, texto="Olá"):
        self.client.force_login(usuario)
        return self.client.post(reverse("comunidade_comentar", args=[self.post.id]), {"conteudo": texto})

    def test_json_traz_foto_do_perfil_e_empresa(self):
        perfil = PerfilUsuario.objects.create(usuario=self.colab, foto=self.foto())

        dados = self.comentar(self.colab).json()

        self.assertEqual(dados["foto_url"], perfil.foto.url)
        self.assertEqual(dados["empresa"], "Empresa Azul")

    def test_json_sem_foto_vem_vazio(self):
        dados = self.comentar(self.dono).json()

        self.assertEqual(dados["foto_url"], "")
        self.assertEqual(dados["empresa"], "Empresa Verde")
