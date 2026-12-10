from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import Publicacao, Curtida, Comentario, Notificacao


def usuario_tem_acesso_comunidade(usuario):
    if usuario.empresas.exists():
        return True
    funcionario = getattr(usuario, "perfil_funcionario", None)
    if funcionario and funcionario.acesso_comunidade:
        return True
    return False


def _foto_url(usuario):
    """URL da foto de perfil, ou '' se não houver.

    A foto enviada na tela de Perfil fica em perfil_usuario;
    perfil_comunidade é o legado, usado só como reserva.
    """
    for relacao in ('perfil_usuario', 'perfil_comunidade'):
        perfil = getattr(usuario, relacao, None)
        if perfil is not None and perfil.foto:
            return perfil.foto.url
    return ''


def _nome_empresa(usuario):
    """Nome da empresa do usuário (funcionário ou dono), ou '' se não tiver.

    Usa .all() em vez de .first() para aproveitar o prefetch do feed.
    """
    funcionario = getattr(usuario, "perfil_funcionario", None)
    if funcionario is not None:
        return funcionario.empresa.nome_empresa
    for empresa in usuario.empresas.all():
        return empresa.nome_empresa
    return ''


def comunidade_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not usuario_tem_acesso_comunidade(request.user):
            raise PermissionDenied("Você não tem autorização para acessar a Comunidade DARA.")
        return view_func(request, *args, **kwargs)
    return wrapper


@comunidade_required
def feed(request):
    if request.method == 'POST':
        conteudo = request.POST.get('texto', '').strip()
        categoria = request.POST.get('categoria', 'ideia')
        if conteudo:
            Publicacao.objects.create(
                autor=request.user,
                conteudo=conteudo,
                categoria=categoria
            )
            return redirect('comunidade_feed')

    # Autor do post e autor de cada comentário precisam de foto e empresa.
    postagens = list(
        Publicacao.objects.select_related(
            'autor',
            'autor__perfil_comunidade',
            'autor__perfil_usuario',
            'autor__perfil_funcionario__empresa',
        )
        .prefetch_related(
            'curtidas',
            'autor__empresas',
            'comentarios__usuario',
            'comentarios__usuario__perfil_comunidade',
            'comentarios__usuario__perfil_usuario',
            'comentarios__usuario__perfil_funcionario__empresa',
            'comentarios__usuario__empresas',
        )
        .all()
    )

    curtidas_ids = set(
        Curtida.objects.filter(usuario=request.user, publicacao__in=postagens)
        .values_list('publicacao_id', flat=True)
    )
    for post in postagens:
        post.curtido_por_mim = post.id in curtidas_ids
        post.autor_foto = _foto_url(post.autor)
        post.autor_empresa = _nome_empresa(post.autor)
        for comentario in post.comentarios.all():
            comentario.autor_foto = _foto_url(comentario.usuario)
            comentario.autor_empresa = _nome_empresa(comentario.usuario)

    if request.GET.get('atualizar') == '1':
        return render(request, 'comunidade/feed.html#publicacoes_feed', {'postagens': postagens})

    empresa = request.user.empresas.first()
    if empresa:
        cargo_usuario = "Gestor(a) de sustentabilidade"
        empresa_nome = (
            getattr(empresa, "nome_fantasia", None)
            or getattr(empresa, "razao_social", None)
            or str(empresa)
        )
    else:
        func = getattr(request.user, "perfil_funcionario", None)
        cargo_usuario = getattr(func, "cargo", "Colaborador(a)")
        emp_func = getattr(func, "empresa", None)
        empresa_nome = (
            (
                getattr(emp_func, "nome_fantasia", None)
                or getattr(emp_func, "razao_social", None)
                or str(emp_func)
            )
            if emp_func
            else "DARA ESG"
        )

    context = {
        'postagens': postagens,
        'cargo_usuario': cargo_usuario,
        'empresa_nome': empresa_nome,
        'total_publicacoes': len(postagens),
    }
    return render(request, "comunidade/feed.html", context)


@comunidade_required
@require_POST
def curtir_publicacao(request, publicacao_id):
    publicacao = get_object_or_404(Publicacao, id=publicacao_id)
    curtida, criada = Curtida.objects.get_or_create(
        usuario=request.user,
        publicacao=publicacao
    )

    if not criada:
        curtida.delete()
        curtido = False
    else:
        curtido = True
        if publicacao.autor != request.user:
            Notificacao.objects.create(
                destinatario=publicacao.autor,
                remetente=request.user,
                tipo="curtida",
                publicacao=publicacao
            )

    return JsonResponse({
        'curtido': curtido,
        'total_curtidas': publicacao.curtidas.count()
    })


@comunidade_required
@require_POST
def comentar_publicacao(request, publicacao_id):
    publicacao = get_object_or_404(Publicacao, id=publicacao_id)
    conteudo = request.POST.get('conteudo', '').strip()

    if not conteudo:
        return JsonResponse({'erro': 'O comentário não pode ficar vazio.'}, status=400)

    comentario = Comentario.objects.create(
        usuario=request.user,
        publicacao=publicacao,
        conteudo=conteudo
    )

    if publicacao.autor != request.user:
        Notificacao.objects.create(
            destinatario=publicacao.autor,
            remetente=request.user,
            tipo="comentario",
            publicacao=publicacao
        )

    nome_autor = request.user.get_full_name() or request.user.username

    return JsonResponse({
        'id': comentario.id,
        'autor': nome_autor,
        'empresa': _nome_empresa(request.user),
        'inicial': nome_autor[:1].upper(),
        'foto_url': _foto_url(request.user),
        'conteudo': comentario.conteudo,
        'data': comentario.data_comentario.strftime('%d/%m/%Y %H:%M'),
        'pode_excluir': True,
        'total_comentarios': publicacao.comentarios.count(),
    })


@comunidade_required
@require_POST
def excluir_comentario(request, comentario_id):
    comentario = get_object_or_404(Comentario, id=comentario_id)
    if comentario.usuario != request.user and not request.user.is_superuser:
        raise PermissionDenied("Você não tem permissão para excluir este comentário.")
    publicacao = comentario.publicacao
    comentario.delete()
    return JsonResponse({
        'ok': True,
        'total_comentarios': publicacao.comentarios.count()
    })


@comunidade_required
@require_POST
def excluir_publicacao(request, publicacao_id):
    publicacao = get_object_or_404(Publicacao, id=publicacao_id)
    if publicacao.autor != request.user and not request.user.is_superuser:
        raise PermissionDenied("Você não tem permissão para excluir esta publicação.")
    publicacao.delete()
    return redirect('comunidade_feed')
