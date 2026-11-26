from django.db import migrations, models


def rellenar_usuarios(apps, schema_editor):
    User = apps.get_model('cuentas', 'User')
    for user in User.objects.all():
        local = (user.email or '').split('@')[0].lower()
        base = ''.join(ch for ch in local if ch.isalnum() or ch in '._-')
        if not base or not base[0].isalpha():
            base = f'p{user.id}'
        candidate = base[:40]
        n = 2
        while User.objects.filter(username=candidate).exclude(pk=user.pk).exists():
            suffix = str(n)
            candidate = f'{base[:40 - len(suffix)]}{suffix}'
            n += 1
        user.username = candidate
        if user.role == 'gerencia':
            user.role = 'miembro'
        user.save(update_fields=['username', 'role'])


class Migration(migrations.Migration):

    dependencies = [
        ('cuentas', '0001_initial'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='user',
            name='marca_unica',
        ),
        migrations.RemoveField(
            model_name='user',
            name='marca',
        ),
        migrations.AddField(
            model_name='user',
            name='username',
            field=models.CharField(max_length=40, null=True, unique=True, verbose_name='usuario'),
        ),
        migrations.RunPython(rellenar_usuarios, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='user',
            name='username',
            field=models.CharField(max_length=40, unique=True, verbose_name='usuario'),
        ),
        migrations.AlterField(
            model_name='user',
            name='role',
            field=models.CharField(
                choices=[('admin', 'Administrador'), ('miembro', 'Miembro')],
                default='miembro',
                max_length=20,
                verbose_name='rol',
            ),
        ),
    ]
