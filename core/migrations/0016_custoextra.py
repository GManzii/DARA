from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0015_dadosfinanceirosempresa_historicorentabilidadeanual'),
    ]

    operations = [
        migrations.CreateModel(
            name='CustoExtra',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome', models.CharField(max_length=80, verbose_name='Nome do custo')),
                ('categoria', models.CharField(choices=[('insumos', 'Insumos e estoque'), ('energia', 'Energia elétrica'), ('agua', 'Água'), ('embalagens', 'Embalagens, descartáveis e papel')], max_length=12, verbose_name='Tipo')),
                ('valor_mensal', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Valor mensal (R$)')),
                ('dados', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='custos_extras', to='core.dadosfinanceirosempresa')),
            ],
            options={
                'verbose_name': 'Custo extra',
                'verbose_name_plural': 'Custos extras',
                'ordering': ['id'],
            },
        ),
    ]
