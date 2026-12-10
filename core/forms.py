from django import forms
from .models import Empresa, MensagemContato
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from .models import Empresa, Funcionario, Documento,  MensagemContato, PerfilUsuario 
from .models import DadosFinanceirosEmpresa, CustoExtra


def validar_email_cadastro(email):
    email = User.normalize_username(email).lower()
    if not email:
        raise forms.ValidationError(forms.Field.default_error_messages['required'], code='required')
    if len(email) > User._meta.get_field('username').max_length:
        raise forms.ValidationError("O e-mail deve ter no máximo 150 caracteres.")
    if User.objects.filter(username__iexact=email).exists():
        raise forms.ValidationError("Este e-mail já está cadastrado no sistema.")
    return email


#Fale conosco
class ContatoForm(forms.ModelForm):
    class Meta:
        model = MensagemContato
        fields = ['nome', 'email', 'tipo', 'mensagem']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Seu nome'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Seu e-mail'}),
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'mensagem': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Escreva sua mensagem...'}),
        }

# Questionário do cadastro da empresa (dono)
class EmpresaForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = [
            'nome_empresa',
            'segmento',
            'porte',
            'numero_funcionarios',
            'cidade_estado'
        ]

# Form do Questionário ESG 
class QuestionarioESGForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = [
            'esg_01_higiene_manipulacao',
            'esg_02_separacao_lixo',
            'esg_03_coleta_oleo',
            'esg_04_combate_desperdicio',
            'esg_05_cardapio_transparente',
            'esg_06_recibos_digitais',
            'esg_07_aeradores_torneiras',
            'esg_08_organizacao_pvps',
            'esg_09_descarte_lampadas_baterias',
            'esg_10_caixa_sugestoes',
            'esg_11_apagando_luz',
            'esg_12_uso_consciente_embalagens',
            'esg_13_doacao_excedente',
            'esg_14_troca_descartaveis',
            'esg_15_apoio_anti_lesao',
            'esg_16_compra_produtor_local',
            'esg_17_planilha_perdas',
            'esg_18_compostagem_basica',
            'esg_19_folga_aniversario_bem_estar',
            'esg_20_treinamento_diversidade',
            'esg_21_ovos_cage_free_compra_etica',
            'esg_22_equipamentos_inverter',
            'esg_23_opcoes_plant_based',
            'esg_24_selo_certificacao_local',
            'esg_25_energia_solar',
        ]

# form do dono
class UsuarioDonoForm(forms.ModelForm):
    nome_completo = forms.CharField(
        max_length=150,
        label="Nome Completo",
        widget=forms.TextInput(attrs={'placeholder': 'Seu nome completo'})
    )
    telefone = forms.CharField(
        max_length=20,
        label="Telefone",
        widget=forms.TextInput(attrs={'placeholder': '(xx) xxxxx-xxxx'})
    )
    senha = forms.CharField(
        label="Definir Senha",
        widget=forms.PasswordInput(attrs={'placeholder': 'Sua senha'})
    )
    confirmar_senha = forms.CharField(
        label="Confirmar Senha",
        widget=forms.PasswordInput(attrs={'placeholder': 'Repita sua senha'})
    )

    class Meta:
        model = User
        fields = ['email']
        widgets = {
            'email': forms.EmailInput(attrs={'placeholder': 'seuemail@exemplo.com'}),
        }

    # Validação para impedir e-mails duplicados
    def clean_email(self):
        return validar_email_cadastro(self.cleaned_data['email'])

    # Validação das senhas
    def clean(self):
        cleaned_data = super().clean()
        senha = cleaned_data.get("senha")
        confirmar_senha = cleaned_data.get("confirmar_senha")

        if senha and confirmar_senha and senha != confirmar_senha:
            raise forms.ValidationError("As senhas não coincidem.")
        return cleaned_data

# form do funcionario
class UsuarioFuncionarioForm(forms.ModelForm):
    nome_completo = forms.CharField(
        max_length=150,
        label="Nome Completo",
        widget=forms.TextInput(
            attrs={'placeholder': 'Seu nome completo'}
        )
    )

    senha = forms.CharField(
        label="Definir Senha",
        widget=forms.PasswordInput(
            attrs={'placeholder': 'Sua senha'}
        )
    )

    confirmar_senha = forms.CharField(
        label="Confirmar Senha",
        widget=forms.PasswordInput(
            attrs={'placeholder': 'Repita sua senha'}
        )
    )

    codigo_convite = forms.CharField(
        max_length=12,
        label="Código da Empresa",
        widget=forms.TextInput(
            attrs={'placeholder': 'Digite o código fornecido pela empresa'}
        )
    )

    class Meta:
        model = User
        fields = ['email']
        widgets = {
            'email': forms.EmailInput(
                attrs={'placeholder': 'seuemail@exemplo.com'}
            ),
        }

    def clean_email(self):
        return validar_email_cadastro(self.cleaned_data['email'])

    def clean_codigo_convite(self):
        codigo = self.cleaned_data.get('codigo_convite').strip().upper()

        if not Empresa.objects.filter(codigo_convite=codigo).exists():
            raise forms.ValidationError(
                "Código de empresa inválido. Confira com seu gestor."
            )

        return codigo

    def clean(self):
        cleaned_data = super().clean()

        senha = cleaned_data.get("senha")
        confirmar_senha = cleaned_data.get("confirmar_senha")

        if senha and confirmar_senha and senha != confirmar_senha:
            raise forms.ValidationError("As senhas não coincidem.")

        return cleaned_data

# Login com conta existente (o username é o e-mail)
class EntrarForm(AuthenticationForm):
    username = forms.EmailField(
        label="E-mail",
        widget=forms.EmailInput(attrs={'placeholder': 'seuemail@exemplo.com', 'autofocus': True})
    )
    password = forms.CharField(
        label="Senha",
        strip=False,
        widget=forms.PasswordInput(attrs={'placeholder': 'Sua senha'})
    )

    def clean_username(self):
        username = User.normalize_username(self.cleaned_data['username'])
        candidatos = list(
            User.objects.filter(username__iexact=username)
            .values_list('username', flat=True)[:2]
        )
        if len(candidatos) == 1:
            return candidatos[0]
        return username

# Criação de chat em grupo (feita pelo gerente)
class NovaConversaForm(forms.Form):
    nome = forms.CharField(
        label="Nome do chat",
        max_length=100,
        widget=forms.TextInput(attrs={'placeholder': 'Ex.: Rede ESG na prática'}),
    )
    integrantes = forms.ModelMultipleChoiceField(
        label="Integrantes",
        queryset=User.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        error_messages={
            'required': 'Escolha pelo menos um integrante.',
            'invalid_choice': 'Escolha integrantes da sua empresa.',
        },
    )

    def __init__(self, *args, empresa, criador, **kwargs):
        super().__init__(*args, **kwargs)
        # Só quem é da empresa pode ser escolhido (menos o próprio criador, que entra sempre)
        ids = set(empresa.donos.values_list('id', flat=True))
        ids |= set(empresa.funcionarios.values_list('usuario_id', flat=True))
        ids.discard(criador.id)
        campo = self.fields['integrantes']
        campo.queryset = User.objects.filter(id__in=ids).order_by('first_name', 'username')
        campo.label_from_instance = lambda u: u.get_full_name() or u.username

class DocumentoForm(forms.ModelForm):
    class Meta:
        model = Documento
        fields = [
            'codigo_referencia',
            'titulo',
            'tipo',
            'pilar',
            'status',
            'data_validade',
            'observacoes',
            'arquivo',
        ]
        widgets = {
            'codigo_referencia': forms.TextInput(attrs={'placeholder': 'Ex: CTR-2026-01'}),
            'titulo': forms.TextInput(attrs={'placeholder': 'Ex: Política de Gestão de Resíduos Sólidos'}),
            'data_validade': forms.DateInput(attrs={'type': 'date'}),
            'observacoes': forms.Textarea(attrs={
                'rows': 2,
                'placeholder': 'Descreva brevemente o objetivo, fornecedor ou meta ESG vinculada...'
            }),
        }

class CadastroFuncionarioGestorForm(forms.Form):
    nome_completo = forms.CharField(
        max_length=150,
        label="Nome Completo",
        widget=forms.TextInput(attrs={'placeholder': 'Ex: Mariana Costa'})
    )
    email = forms.EmailField(
        label="E-mail Corporativo / Login",
        widget=forms.EmailInput(attrs={'placeholder': 'mariana@empresa.com'})
    )
    senha = forms.CharField(
        label="Senha Provisória",
        min_length=6,
        widget=forms.PasswordInput(attrs={'placeholder': 'Mínimo de 6 caracteres'})
    )

    def clean_email(self):
        return validar_email_cadastro(self.cleaned_data['email'])

class FotoPerfilForm(forms.ModelForm):
    class Meta:
        model = PerfilUsuario
        fields = ['foto']

    def clean_foto(self):
        foto = self.cleaned_data.get('foto')
        if foto and foto.size > 5 * 1024 * 1024:
            raise forms.ValidationError('A foto deve ter no máximo 5 MB.')
        return foto


class FotoEmpresaForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['logo']

    def clean_logo(self):
        logo = self.cleaned_data.get('logo')
        if logo and logo.size > 5 * 1024 * 1024:
            raise forms.ValidationError('A foto da empresa deve ter no máximo 5 MB.')
        return logo

class DadosFinanceirosForm(forms.ModelForm):
    class Meta:
        model = DadosFinanceirosEmpresa
        fields = [
            'faturamento_mensal',
            'custo_mensal_insumos',
            'custo_mensal_energia',
            'custo_mensal_agua',
            'custo_mensal_embalagens',
        ]
        labels = {
            'faturamento_mensal': 'Faturamento médio por mês',
            'custo_mensal_insumos': 'Insumos e estoque',
            'custo_mensal_energia': 'Energia elétrica',
            'custo_mensal_agua': 'Água',
            'custo_mensal_embalagens': 'Embalagens, descartáveis e papel',
        }
        widgets = {
            'faturamento_mensal': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': '25000,00', 'inputmode': 'decimal'}),
            'custo_mensal_insumos': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': '8500,00', 'inputmode': 'decimal'}),
            'custo_mensal_energia': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': '1400,00', 'inputmode': 'decimal'}),
            'custo_mensal_agua': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': '450,00', 'inputmode': 'decimal'}),
            'custo_mensal_embalagens': forms.NumberInput(attrs={'step': '0.01', 'min': '0', 'placeholder': '900,00', 'inputmode': 'decimal'}),
        }


class CustoExtraForm(forms.ModelForm):
    class Meta:
        model = CustoExtra
        fields = ['nome', 'categoria', 'valor_mensal']
        labels = {'nome': 'Nome', 'categoria': 'Tipo', 'valor_mensal': 'Valor por mês'}
        widgets = {
            'nome': forms.TextInput(attrs={'placeholder': 'Ex.: Gás de cozinha', 'maxlength': 80}),
            'valor_mensal': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01', 'placeholder': '800,00', 'inputmode': 'decimal'}),
        }

    def clean_valor_mensal(self):
        valor = self.cleaned_data['valor_mensal']
        if valor is None or valor <= 0:
            raise forms.ValidationError('Informe um valor maior que zero.')
        return valor
